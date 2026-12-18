"""FFmpeg 기반 MP4 합성 (H.264 + AAC) 및 오디오(BGM/SFX) 믹싱."""
from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import FFmpegNotFoundError, FortuneShortsError, VideoBuildError
from .metadata import VideoMetadata, build_metadata, write_metadata
from .models import FortuneDay
from .renderer import SceneRenderer
from .theme import Theme

logger = logging.getLogger(__name__)


@dataclass
class FFmpegInfo:
    ffmpeg: str
    ffprobe: str
    version: str


def check_ffmpeg() -> FFmpegInfo:
    """ffmpeg/ffprobe 설치 및 libx264/aac 인코더 지원 여부를 확인한다."""
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg:
        raise FFmpegNotFoundError(
            "ffmpeg를 찾을 수 없습니다. 영상 합성을 하려면 FFmpeg 설치가 필요합니다.\n"
            "  - Windows: `winget install Gyan.FFmpeg` 또는 `choco install ffmpeg`\n"
            "  - macOS:   `brew install ffmpeg`\n"
            "  - Linux:   `sudo apt-get install ffmpeg`\n"
            "설치 후 새 터미널에서 `ffmpeg -version`이 나오는지 확인하세요."
        )
    if not ffprobe:
        raise FFmpegNotFoundError(
            "ffprobe를 찾을 수 없습니다. FFmpeg에 함께 포함되어 있으니 FFmpeg를 정상 설치하세요 "
            "(예: Linux `sudo apt-get install ffmpeg`)."
        )
    try:
        ver = subprocess.run([ffmpeg, "-version"], capture_output=True, text=True, timeout=20)
    except Exception as exc:  # noqa: BLE001
        raise FFmpegNotFoundError(f"ffmpeg 실행에 실패했습니다 ({ffmpeg}): {exc}") from exc
    if ver.returncode != 0:
        raise FFmpegNotFoundError(f"ffmpeg -version 실행 오류: {ver.stderr.strip()[:300]}")
    version = (ver.stdout.splitlines() or ["ffmpeg"])[0]

    enc = subprocess.run([ffmpeg, "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=20)
    enc_text = enc.stdout + enc.stderr
    missing = [name for name in ("libx264", "aac") if name not in enc_text]
    if missing:
        raise FFmpegNotFoundError(
            f"이 ffmpeg 빌드에는 필요한 인코더({', '.join(missing)})가 없습니다.\n"
            "해결: libx264와 aac가 포함된 정식 빌드를 설치하세요 (예: Linux `sudo apt-get install ffmpeg`)."
        )
    return FFmpegInfo(ffmpeg=ffmpeg, ffprobe=ffprobe, version=version)


def probe_video(path: str | Path, ffprobe: str | None = None) -> dict[str, Any]:
    """ffprobe로 영상의 해상도/코덱/길이를 읽는다."""
    ffprobe = ffprobe or shutil.which("ffprobe")
    if not ffprobe:
        raise FFmpegNotFoundError("ffprobe를 찾을 수 없습니다.")
    cmd = [ffprobe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if res.returncode != 0:
        raise VideoBuildError(f"ffprobe 실패: {res.stderr.strip()[:300]}")
    data = json.loads(res.stdout)
    streams = data.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt = data.get("format", {})
    return {
        "path": str(path),
        "width": int(v.get("width", 0)) if v else 0,
        "height": int(v.get("height", 0)) if v else 0,
        "video_codec": v.get("codec_name") if v else None,
        "pix_fmt": v.get("pix_fmt") if v else None,
        "audio_codec": a.get("codec_name") if a else None,
        "audio_sample_rate": int(a.get("sample_rate", 0)) if a else 0,
        "duration": float(fmt.get("duration", 0.0) or 0.0),
        "size_bytes": int(fmt.get("size", 0) or 0),
    }


def _ffmpeg_escape(path: str) -> str:
    """필터그래프가 아닌 일반 입력 경로는 그대로 사용(인자 배열이라 셸 이스케이프 불필요)."""
    return path


def probe_audio_duration(path: str | Path, ffprobe: str | None = None) -> float:
    """ffprobe로 오디오 파일의 길이(초)를 읽는다."""
    ffprobe = ffprobe or shutil.which("ffprobe")
    if not ffprobe:
        raise FFmpegNotFoundError("ffprobe를 찾을 수 없습니다.")
    cmd = [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if res.returncode != 0:
        raise VideoBuildError(f"오디오 파일 길이를 읽지 못했습니다 ({path}): {res.stderr.strip()[:300]}")
    try:
        return float(res.stdout.strip().splitlines()[0])
    except (ValueError, IndexError) as exc:
        raise VideoBuildError(f"오디오 파일 길이 값이 올바르지 않습니다 ({path}): {res.stdout!r}") from exc


def build_audio_filter(
    duration: float,
    bgm_index: int | None,
    sfx_index: int | None,
    sfx_times: list[float],
    bgm_volume: float = 0.14,
    sfx_volume: float = 0.55,
    bgm_fade_in: float = 0.4,
    bgm_fade_out: float = 1.2,
    narration_index: int | None = None,
    narration_volume: float = 1.0,
    narration_delay_sec: float = 0.0,
    narration_delays_sec: list[float] | None = None,
) -> tuple[str | None, str]:
    """(filter_complex 문자열, 오디오 맵 라벨) 반환. 오디오가 없으면 (None, '1:a:0').

    - BGM은 낮은 볼륨 + 페이드 인/아웃, 나레이션은 원음에 가깝게(volume=1.0) + 지연 배치.
    - amix normalize=0 이라 나레이션이 BGM·효과음에 묻히지 않는다.
    - 페이드아웃은 BGM에만 적용해 나레이션 끝말이 잘리지 않게 한다.
    """
    dur = f"{duration:.3f}"
    fade_out = min(bgm_fade_out, max(0.1, duration / 3))
    if bgm_index is None and sfx_index is None and narration_index is None:
        return None, "1:a:0"

    chains: list[str] = []
    mix: list[str] = []

    if bgm_index is not None:
        fade_in = min(bgm_fade_in, duration / 4)
        chains.append(
            f"[{bgm_index}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"volume={bgm_volume:.3f},atrim=0:{dur},asetpts=N/SR/TB,"
            f"afade=t=in:st=0:d={fade_in:.3f},"
            f"afade=t=out:st={max(0.0, duration - fade_out):.3f}:d={fade_out:.3f},"
            f"apad=whole_dur={dur},atrim=0:{dur}[bgmmix]"
        )
        mix.append("[bgmmix]")

    if narration_index is not None:
        # 나레이션은 하나 이상의 시작 시각(예: 초반 1회 + 아웃트로 1회)에 asplit + adelay 로 배치한다.
        delays = list(narration_delays_sec) if narration_delays_sec else [narration_delay_sec]
        base = (
            f"[{narration_index}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"volume={narration_volume:.3f}"
        )
        if len(delays) == 1:
            ms = max(0, int(round(delays[0] * 1000)))
            chains.append(
                f"{base},adelay=delays={ms}:all=1,"
                f"apad=whole_dur={dur},atrim=0:{dur}[narmix]"
            )
            mix.append("[narmix]")
        else:
            n = len(delays)
            chains.append(base + f",asplit={n}" + "".join(f"[narsrc{i}]" for i in range(n)))
            for i, delay_sec in enumerate(delays):
                ms = max(0, int(round(delay_sec * 1000)))
                chains.append(
                    f"[narsrc{i}]adelay=delays={ms}:all=1,"
                    f"apad=whole_dur={dur},atrim=0:{dur}[narmix{i}]"
                )
                mix.append(f"[narmix{i}]")

    if sfx_index is not None and sfx_times:
        n = len(sfx_times)
        base = (
            f"[{sfx_index}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"volume={sfx_volume:.3f},asplit={n}" + "".join(f"[s{i}]" for i in range(n))
        )
        chains.append(base)
        delay_chains = []
        for i, t in enumerate(sfx_times):
            ms = max(0, int(round(t * 1000)))
            delay_chains.append(f"[s{i}]adelay=delays={ms}:all=1[a{i}]")
        chains.append(";".join(delay_chains))
        sfx_mix_inputs = "".join(f"[a{i}]" for i in range(n))
        chains.append(
            f"{sfx_mix_inputs}amix=inputs={n}:duration=longest:normalize=0,"
            f"apad=whole_dur={dur},atrim=0:{dur}[sfxmix]"
        )
        mix.append("[sfxmix]")

    if len(mix) == 1:
        chains.append(f"{mix[0]}anull[aout]")
    else:
        chains.append(
            f"{''.join(mix)}amix=inputs={len(mix)}:duration=longest:normalize=0,atrim=0:{dur}[aout]"
        )
    return ";".join(chains), "[aout]"


def build_ffmpeg_command(
    ffmpeg: str,
    width: int,
    height: int,
    fps: int,
    duration: float,
    out_path: Path,
    bgm: Path | None = None,
    sfx: Path | None = None,
    sfx_times: list[float] | None = None,
    bgm_volume: float = 0.14,
    sfx_volume: float = 0.55,
    bgm_fade_in: float = 0.4,
    bgm_fade_out: float = 1.2,
    narration: Path | None = None,
    narration_volume: float = 1.0,
    narration_delay_sec: float = 0.0,
    narration_delays_sec: list[float] | None = None,
) -> list[str]:
    cmd: list[str] = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-nostats",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
    ]
    next_index = 1
    bgm_index = sfx_index = narration_index = None
    if bgm is not None:
        cmd += ["-stream_loop", "-1", "-i", str(bgm)]
        bgm_index = next_index
        next_index += 1
    if sfx is not None:
        # SFX는 한 번 재생(필요하면 필터에서 반복 배치)
        cmd += ["-i", str(sfx)]
        sfx_index = next_index
        next_index += 1
    if narration is not None:
        cmd += ["-i", str(narration)]
        narration_index = next_index
        next_index += 1
    if bgm_index is None and sfx_index is None and narration_index is None:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]

    filter_complex, audio_map = build_audio_filter(
        duration=duration,
        bgm_index=bgm_index,
        sfx_index=sfx_index,
        sfx_times=sfx_times or [],
        bgm_volume=bgm_volume,
        sfx_volume=sfx_volume,
        bgm_fade_in=bgm_fade_in,
        bgm_fade_out=bgm_fade_out,
        narration_index=narration_index,
        narration_volume=narration_volume,
        narration_delay_sec=narration_delay_sec,
        narration_delays_sec=narration_delays_sec,
    )
    if filter_complex:
        cmd += ["-filter_complex", filter_complex]
    cmd += ["-map", "0:v:0", "-map", audio_map]
    cmd += [
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-profile:v", "high", "-level", "4.0", "-pix_fmt", "yuv420p",
        "-r", str(fps), "-g", str(fps * 2),
        "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
        "-t", f"{duration:.3f}",
        "-movflags", "+faststart",
        str(out_path),
    ]
    return cmd


@dataclass
class BuildResult:
    video_path: Path
    preview_path: Path
    metadata_path: Path
    duration: float
    width: int
    height: int
    fps: int
    audio_mode: str
    probe: dict[str, Any]
    render_seconds: float = 0.0


def build_video(
    day: FortuneDay,
    theme: Theme,
    out_dir: str | Path,
    renderer: SceneRenderer | None = None,
    bgm: str | Path | None | bool = None,
    sfx: str | Path | None = None,
    metadata: VideoMetadata | None = None,
    cli_font: str | None = None,
    cli_font_bold: str | None = None,
    template_image: str | Path | None = None,
    show_status_icon: bool | None = None,
    narration: str | Path | None | bool = None,
    narration_delay: float | str | None = None,
    logger_: logging.Logger | None = None,
) -> BuildResult:
    log = logger_ or logger
    t_start = time.time()
    ff = check_ffmpeg()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if renderer is None:
        renderer = SceneRenderer(
            day, theme, template_image=template_image, show_status_icon=show_status_icon, logger_=log
        )
    preview_path = renderer.save_preview(out_dir / "preview.png")
    log.info("미리보기 저장: %s", preview_path)

    meta = metadata or build_metadata(day, theme)
    metadata_path = write_metadata(meta, out_dir / "metadata.txt")
    log.info("메타데이터 저장: %s", metadata_path)

    # 오디오 경로 결정: CLI 인자 > 테마 audio 설정 (bgm=False 면 기본 BGM도 끔)
    audio_cfg = theme.get("audio", {}) or {}
    if bgm is False:
        bgm_path: Path | None = None
    elif bgm:
        bgm_path = Path(bgm)
    else:
        bgm_path = theme.resolve_path(str(audio_cfg.get("bgm", "") or "") if audio_cfg.get("bgm") else None)
    sfx_path: Path | None = Path(sfx) if sfx else theme.resolve_path(str(audio_cfg.get("sfx", "") or "") if audio_cfg.get("sfx") else None)
    narr_cfg = audio_cfg.get("narration_path", audio_cfg.get("narration", ""))
    if narration is False:
        narration_path: Path | None = None
    elif narration:
        narration_path = Path(narration)
    else:
        narration_path = theme.resolve_path(str(narr_cfg).strip() if narr_cfg else None)
    if bgm_path is not None and not bgm_path.exists():
        raise VideoBuildError(f"BGM 파일을 찾을 수 없습니다: {bgm_path}")
    if sfx_path is not None and not sfx_path.exists():
        raise VideoBuildError(f"효과음(SFX) 파일을 찾을 수 없습니다: {sfx_path}")
    if narration_path is not None and not narration_path.exists():
        raise VideoBuildError(f"나레이션 파일을 찾을 수 없습니다: {narration_path}")

    # 나레이션 배치:
    #  - 기본: 1회차 초반(theme.json narration_delay_sec, 기본 0.3초) + narration_repeat_outro=true면
    #           아웃트로 구간(영상 끝 narration_end_margin_sec 전에 끝남)에 2회차.
    #  - narration_delays(숫자/"auto" 배열)가 있으면 그 시각들에 배치.
    #  - CLI --narration-delay를 주면 그 한 시각에만 배치('auto'면 아웃트로 1회만).
    narration_volume = float(audio_cfg.get("narration_volume", 1.0))
    narration_dur = 0.0
    narration_delay_sec = 0.0
    narration_delays_sec: list[float] = []
    if narration_path is not None:
        narration_dur = probe_audio_duration(narration_path, ff.ffprobe)
        end_margin = float(audio_cfg.get("narration_end_margin_sec", 0.5))
        max_delay = max(0.0, renderer.total_duration - narration_dur - 0.1)

        def resolve_delay(val: float | str) -> float:
            if isinstance(val, str) and val.strip().lower() in ("", "auto", "auto_outro"):
                return max(0.0, renderer.total_duration - narration_dur - end_margin)
            return max(0.0, float(val))

        delays_cfg = audio_cfg.get("narration_delays")
        if narration_delay is not None:
            raw_delays = [narration_delay]
        elif isinstance(delays_cfg, (list, tuple)) and delays_cfg:
            raw_delays = list(delays_cfg)
        else:
            delay_cfg = audio_cfg.get("narration_delay_sec", 0.3)
            raw_delays = [delay_cfg]
            if bool(audio_cfg.get("narration_repeat_outro", False)):
                outro_delay = max(0.0, renderer.total_duration - narration_dur - end_margin)
                if all(abs(outro_delay - resolve_delay(d)) > 0.05 for d in raw_delays):
                    raw_delays.append(outro_delay)
        # 어떤 경우에도 나레이션이 영상 끝에서 잘리지 않게 안전 클램프
        narration_delays_sec = [max(0.0, min(resolve_delay(d), max_delay)) for d in raw_delays]
        narration_delay_sec = narration_delays_sec[0]

    modes = []
    if bgm_path:
        modes.append("bgm")
    if narration_path:
        modes.append("narration")
    if sfx_path:
        modes.append("sfx")
    audio_mode = "+".join(modes) if modes else "silent"

    video_path = out_dir / "shorts.mp4"
    tmp_path = out_dir / f".shorts_building_{os.getpid()}.mp4"
    if tmp_path.exists():
        tmp_path.unlink()
    cmd = build_ffmpeg_command(
        ffmpeg=ff.ffmpeg,
        width=renderer.width,
        height=renderer.height,
        fps=renderer.fps,
        duration=renderer.total_duration,
        out_path=tmp_path,
        bgm=bgm_path,
        sfx=sfx_path,
        sfx_times=renderer.sfx_times,
        bgm_volume=float(audio_cfg.get("bgm_volume", 0.14)),
        sfx_volume=float(audio_cfg.get("sfx_volume", 0.55)),
        bgm_fade_in=float(audio_cfg.get("bgm_fade_in_sec", 0.4)),
        bgm_fade_out=float(audio_cfg.get("bgm_fade_out_sec", 1.2)),
        narration=narration_path,
        narration_volume=narration_volume,
        narration_delay_sec=narration_delay_sec,
        narration_delays_sec=narration_delays_sec,
    )
    log.info(
        "영상 합성 시작: %dx%d @%dfps, %.1f초, %d프레임, 오디오=%s",
        renderer.width, renderer.height, renderer.fps, renderer.total_duration, renderer.total_frames, audio_mode,
    )
    if bgm_path:
        log.info("  BGM: %s (volume=%.2f)", bgm_path, float(audio_cfg.get("bgm_volume", 0.14)))
    if narration_path:
        slots = ", ".join(
            f"{d:.2f}초에 시작 → {min(renderer.total_duration, d + narration_dur):.2f}초에 끝"
            for d in (narration_delays_sec or [narration_delay_sec])
        )
        log.info(
            "  나레이션: %s (%.2f초, volume=%.2f, ×%d회: %s)",
            narration_path, narration_dur, narration_volume,
            len(narration_delays_sec or [1]), slots,
        )
    if sfx_path:
        log.info("  SFX: %s (×%d회, volume=%.2f)", sfx_path, len(renderer.sfx_times), float(audio_cfg.get("sfx_volume", 0.55)))

    err_file = tempfile.TemporaryFile(mode="w+b")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err_file)
    assert proc.stdin is not None
    total = renderer.total_frames
    try:
        for idx, frame in enumerate(renderer.iter_frames()):
            proc.stdin.write(frame.convert("RGB").tobytes())
            if (idx + 1) % 60 == 0 or idx + 1 == total:
                pct = (idx + 1) * 100.0 / total
                log.info("  프레임 %d/%d (%.0f%%)", idx + 1, total, pct)
        proc.stdin.close()
        rc = proc.wait()
    except BrokenPipeError:
        rc = proc.wait()
    except KeyboardInterrupt:
        proc.kill()
        raise
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()

    err_file.seek(0)
    stderr_text = err_file.read().decode("utf-8", errors="replace").strip()
    err_file.close()
    if rc != 0:
        if tmp_path.exists():
            tmp_path.unlink()
        raise VideoBuildError(
            "ffmpeg 영상 합성에 실패했습니다 (종료코드 %s).\n명령: %s\n오류: %s"
            % (rc, " ".join(cmd), stderr_text[-1500:])
        )
    if not tmp_path.exists() or tmp_path.stat().st_size == 0:
        raise VideoBuildError(f"ffmpeg가 출력 파일을 만들지 못했습니다. 오류: {stderr_text[-800:]}")
    os.replace(tmp_path, video_path)

    probe = probe_video(video_path, ff.ffprobe)
    elapsed = time.time() - t_start
    log.info(
        "영상 완성: %s (%.2f초, %dx%d, %s/%s, %.1fMB, %.1fs 소요)",
        video_path, probe["duration"], probe["width"], probe["height"],
        probe["video_codec"], probe["audio_codec"], probe["size_bytes"] / (1024 * 1024), elapsed,
    )
    return BuildResult(
        video_path=video_path,
        preview_path=preview_path,
        metadata_path=metadata_path,
        duration=probe["duration"],
        width=probe["width"],
        height=probe["height"],
        fps=renderer.fps,
        audio_mode=audio_mode,
        probe=probe,
        render_seconds=elapsed,
    )
