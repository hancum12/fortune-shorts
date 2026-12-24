#!/usr/bin/env python3
"""3초 훅 + 38초 압축형 쇼츠 테스트 버전 생성기 (2026-12-27 개선 테스트).

기존 기본 생성(`main.py generate`, 58초)은 건드리지 않고, 이 스크립트가 별도 폴더에
`shorts_38s.mp4`, 미리보기 2장, `metadata_YYYY-MM-DD.txt`를 만든다.

사용 예:
  python3 make_hook38.py --date 2026-12-27
  python3 make_hook38.py --date 2026-12-27 --out-dir outputs/2026-12-27-v2 --force-tts
  python3 make_hook38.py --date 2026-12-27 --out-dir outputs/2026-12-27-v2 --video-name shorts_slow.mp4 --force-tts

구성 (느린 나레이션에 맞춰 훅/CTA 길이 자동 맞춤 — 기본 총 39.5초, 1080×1920, 30fps, H.264/AAC):
  0.0~ 4.0초  훅  — "오늘 대박 나는 띠 TOP 4!" 배너 + 대길 띠 4개 큰 아이콘 + 훅 나레이션
  4.0~34.8초  보드 — 기존 12띠 보드(띠별 하이라이트 순회, 2.57초×12) + 하단 "두 번 톡톡" 배너
 34.8~39.5초  CTA — "무료 사주는 고정 댓글 운명당에서!" + 운명당 안내 배너 + 마무리 나레이션

나레이션 속도(2026-12-27 개선): 훅 +11%/+12%, CTA +8%/+9% (기존 +25%/+26%, +22%/+22%보다 약 12~15% 느리게).
훅·CTA 문장이 길어지면 그 길이에 맞춰 구간 길이를 자동으로 늘려 컷이 나레이션을 자르지 않게 한다.
"""
from __future__ import annotations

import argparse
import json
import logging
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.loader import create_source  # noqa: E402
from src.metadata import VideoMetadata, build_metadata, write_metadata  # noqa: E402
from src.models import parse_date_arg  # noqa: E402
from src.renderer import build_font_manager  # noqa: E402
from src.renderer_hook38 import (  # noqa: E402
    BOARD_SEC,
    HOOK_NARRATION,
    HOOK_SEC,
    OUTRO_NARRATION,
    OUTRO_SEC,
    TOTAL_SEC,
    Hook38Renderer,
)
from src.theme import (  # noqa: E402
    ELEMENT_META,
    load_theme,
    resolve_theme_for_date,
    theme_mode_of,
)
from src.tts import synthesize_edge  # noqa: E402
from src.video_builder import (  # noqa: E402
    build_ffmpeg_command,
    check_ffmpeg,
    probe_audio_duration,
    probe_video,
    resolve_default_bgm,
)

log = logging.getLogger("hook38")

VOICE = "ko-KR-SunHiNeural"

# 구간별로 따로 합성해(문장 사이 긴 침묵 제거) 이어 붙인다 — 훅/CTA 길이에 꽉 차게.
# 2026-12-27 개선: 기존 +25/+26%, +22/+22%보다 약 12~15% 느리게(말 속도 여유).
HOOK_PIECES: list[tuple[str, str]] = [
    ("오늘 대박 나는 띠 네 곳!", "+11%"),
    ("내 띠 있는지 바로 확인해 보세요!", "+12%"),
]
HOOK_GAP = 0.09
HOOK_START = 0.04  # 0.04 + 3.54(나레이션) + 0.40(여운) → 훅 4.00초

OUTRO_PIECES: list[tuple[str, str]] = [
    ("무료 사주는 고정 댓글 운명당에서!", "+8%"),
    ("내일 운세도 놓치지 마세요!", "+9%"),
]
OUTRO_GAP = 0.14
# CTA 시작점은 훅·보드 길이가 정해진 뒤 타임라인 맞춤에서 계산한다.
OUTRO_LEAD = 0.10  # 보드가 끝나고 CTA 구간이 시작되기까지 여유

# 나레이션 뒤 여운(초) — 컷/크로스페이드 전에 나레이션이 끝나도록 충분히 둔다.
HOOK_TAIL = 0.40
OUTRO_TAIL = 0.50


def _frame_ceil(sec: float, fps: int = 30) -> float:
    """프레임 경계로 올림(30fps 기준) — 나레이션이 컷 경계에 걸치지 않게."""
    return math.ceil(sec * fps - 1e-9) / fps


def fit_timeline(hook_dur: float, outro_dur: float, fps: int = 30) -> tuple[float, float, float]:
    """나레이션 길이에 맞춰 (hook_sec, board_sec, outro_sec)를 돌려준다.

    - 훅: HOOK_START + hook_dur + HOOK_TAIL 이상 (기본 HOOK_SEC보다 짧아지지 않음)
    - 보드: BOARD_SEC 고정(띠별 순회 2.57초 × 12 유지)
    - CTA: OUTRO_LEAD + outro_dur + OUTRO_TAIL 이상 (기본 OUTRO_SEC보다 짧아지지 않음)
    """
    hook_sec = max(HOOK_SEC, _frame_ceil(HOOK_START + hook_dur + HOOK_TAIL, fps))
    outro_sec = max(OUTRO_SEC, _frame_ceil(OUTRO_LEAD + outro_dur + OUTRO_TAIL, fps))
    return round(hook_sec, 6), BOARD_SEC, round(outro_sec, 6)

_TRIM_AF = (
    "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,"
    "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.04,areverse"
)


def setup_logging(verbose: bool) -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(levelname)s %(message)s",
        stream=sys.stderr,
    )


# --------------------------------------------------------------------------- #
# 나레이션 (구간별 합성 → 침묵 트림 → 사이 간격만 두고 이어 붙이기)
# --------------------------------------------------------------------------- #
def _ffmpeg_bin() -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        raise RuntimeError("ffmpeg를 찾을 수 없습니다.")
    return exe


def _trim_silence(src: Path, dst: Path) -> Path:
    subprocess.run(
        [_ffmpeg_bin(), "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
         "-af", _TRIM_AF, "-c:a", "libmp3lame", "-b:a", "128k", "-ar", "44100", str(dst)],
        check=True, capture_output=True, timeout=120,
    )
    return dst


def _concat_with_gap(parts: list[Path], gap: float, out_path: Path) -> Path:
    af = []
    labels = []
    for i, _ in enumerate(parts):
        af.append(f"[{i}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}]")
        labels.append(f"[a{i}]")
        if i < len(parts) - 1:
            af.append(f"anullsrc=r=44100:cl=stereo,atrim=0:{gap:.3f},asetpts=N/SR/TB[g{i}]")
            labels.append(f"[g{i}]")
    af.append("".join(labels) + f"concat=n={len(labels)}:v=0:a=1[out]")
    cmd = [_ffmpeg_bin(), "-y", "-hide_banner", "-loglevel", "error"]
    for p in parts:
        cmd += ["-i", str(p)]
    cmd += ["-filter_complex", ";".join(af), "-map", "[out]", "-c:a", "libmp3lame", "-b:a", "128k", "-ar", "44100", str(out_path)]
    subprocess.run(cmd, check=True, capture_output=True, timeout=120)
    return out_path


def build_joined_narration(
    pieces: list[tuple[str, str]], gap: float, out_path: Path, sidecar: Path, force: bool = False
) -> dict:
    """pieces를 각각 edge-tts로 합성·트림한 뒤 gap 간격으로 이어 붙여 out_path(mp3)로 저장."""
    fp = json.dumps({"voice": VOICE, "pieces": pieces, "gap": gap}, ensure_ascii=False, sort_keys=True)
    if not force and out_path.exists() and sidecar.exists():
        try:
            meta = json.loads(sidecar.read_text(encoding="utf-8"))
            if meta.get("fingerprint") == fp and out_path.stat().st_size > 512:
                dur = probe_audio_duration(out_path)
                log.info("나레이션 캐시 재사용: %s (%.2f초)", out_path.name, dur)
                return {"path": out_path, "duration_sec": dur, "cached": True, "text": " ".join(t for t, _ in pieces)}
        except Exception:  # noqa: BLE001
            pass
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix="hook38_tts_", dir=str(out_path.parent)))
    try:
        trimmed: list[Path] = []
        for i, (text, rate) in enumerate(pieces):
            raw = tmp_dir / f"p{i}.mp3"
            synthesize_edge(text, raw, voice=VOICE, rate=rate)
            trimmed.append(_trim_silence(raw, tmp_dir / f"p{i}.trim.mp3"))
        _concat_with_gap(trimmed, gap, out_path)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    dur = probe_audio_duration(out_path)
    sidecar.write_text(
        json.dumps(
            {"fingerprint": fp, "voice": VOICE, "pieces": pieces, "gap": gap, "duration_sec": round(dur, 3),
             "text": " ".join(t for t, _ in pieces)},
            ensure_ascii=False, indent=2,
        ) + "\n",
        encoding="utf-8",
    )
    log.info("나레이션 합성: %s (%.2f초, 구간 %d개 + 간격 %.2fs)", out_path.name, dur, len(pieces), gap)
    return {"path": out_path, "duration_sec": dur, "cached": False, "text": " ".join(t for t, _ in pieces)}


# --------------------------------------------------------------------------- #
# 메타데이터 (앞 15자 내 핵심 훅 제목 · # 누락 0건 · 운명당 링크 · 고정 댓글)
# --------------------------------------------------------------------------- #
def build_hook38_metadata(day, theme) -> VideoMetadata:
    base = build_metadata(day, theme)
    best = [f for f in day.fortunes if f.icon == "○"][:4]
    short_names = "·".join(f.name.replace("띠", "") for f in best)
    full_names = "·".join(f.name for f in best)
    # 핵심 훅 "오늘 대박 띠 TOP 4!" 가 제목 앞 14자 안에 온다.
    title = f"오늘 대박 띠 TOP 4! {short_names} | {day.date_label} 띠별 운세 #오늘의운세 #띠별운세"
    if len(title) > 100:
        title = title[:99] + "…"
    hook_line = f"🧧 오늘 대박 나는 띠 TOP 4 → {full_names} ({day.date_label})"
    description = f"{hook_line}\n{base.description}"
    script = f"훅: {HOOK_NARRATION}\n마무리: {OUTRO_NARRATION}"
    return VideoMetadata(
        title=title,
        description=description,
        hashtags=list(base.hashtags),
        tags=list(base.tags),
        pinned_comment=base.pinned_comment,
        narration_script=script,
    )


# --------------------------------------------------------------------------- #
# 영상 합성
# --------------------------------------------------------------------------- #
def build_video_38(
    renderer: Hook38Renderer,
    out_path: Path,
    hook_mp3: Path,
    hook_delay: float,
    outro_mp3: Path,
    outro_delay: float,
    bgm_path: Path | None,
    bgm_volume: float,
    bgm_fade_in: float,
    bgm_fade_out: float,
) -> dict:
    ff = check_ffmpeg()
    tmp_path = out_path.with_name(f".{out_path.stem}_building_{os.getpid()}.mp4")
    if tmp_path.exists():
        tmp_path.unlink()
    narration_tracks = [
        {"path": hook_mp3, "volume": 1.0, "delays": [hook_delay], "label": "hook"},
        {"path": outro_mp3, "volume": 1.0, "delays": [outro_delay], "label": "cta"},
    ]
    cmd = build_ffmpeg_command(
        ffmpeg=ff.ffmpeg,
        width=renderer.width,
        height=renderer.height,
        fps=renderer.fps,
        duration=renderer.total_duration,
        out_path=tmp_path,
        bgm=bgm_path,
        sfx=None,
        sfx_times=[],
        bgm_volume=bgm_volume,
        sfx_volume=0.55,
        bgm_fade_in=bgm_fade_in,
        bgm_fade_out=bgm_fade_out,
        narration=None,
        narration_tracks=narration_tracks,
    )
    log.info(
        "영상 합성 시작: %dx%d @%dfps, %.2f초(훅 %.2f + 보드 %.2f + CTA %.2f), %d프레임",
        renderer.width, renderer.height, renderer.fps, renderer.total_duration,
        renderer.hook_sec, renderer.board_sec, renderer.outro_sec, renderer.total_frames,
    )
    if bgm_path:
        log.info("  BGM: %s (volume=%.2f, 오행=%s)", bgm_path, bgm_volume, getattr(renderer.day, "element", "-") or "-")
    log.info("  나레이션[hook]: %s → %.2f초 시작 (%.2f초분)", hook_mp3.name, hook_delay, probe_audio_duration(hook_mp3))
    log.info("  나레이션[cta] : %s → %.2f초 시작 (%.2f초분)", outro_mp3.name, outro_delay, probe_audio_duration(outro_mp3))

    err_file = tempfile.TemporaryFile(mode="w+b")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err_file)
    assert proc.stdin is not None
    total = renderer.total_frames
    try:
        for idx, frame in enumerate(renderer.iter_frames()):
            proc.stdin.write(frame.convert("RGB").tobytes())
            if (idx + 1) % 120 == 0 or idx + 1 == total:
                log.info("  프레임 %d/%d (%.0f%%)", idx + 1, total, (idx + 1) * 100.0 / total)
        proc.stdin.close()
        rc = proc.wait()
    except BrokenPipeError:
        rc = proc.wait()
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
        raise RuntimeError(f"ffmpeg 실패(rc={rc}): {stderr_text[-1200:]}")
    if not tmp_path.exists() or tmp_path.stat().st_size == 0:
        raise RuntimeError(f"ffmpeg 출력 파일이 비었습니다: {stderr_text[-600:]}")
    os.replace(tmp_path, out_path)
    return probe_video(out_path, ff.ffprobe)


def cmd_run(args: argparse.Namespace) -> int:
    t0 = time.time()
    target = parse_date_arg(args.date)
    theme = load_theme(args.theme, PROJECT_ROOT)
    mode = args.theme_mode or theme_mode_of(theme)
    theme = resolve_theme_for_date(theme, target, mode)
    element = str(theme.get("resolved_element") or "")
    if element in ELEMENT_META:
        meta_el = ELEMENT_META[element]
        log.info(
            "배경 테마: %s(%s) · %s — %s %s (theme_mode=%s)",
            meta_el["ko"], meta_el["hanja"], theme.get("resolved_polarity_label", "-"),
            meta_el["tone"], theme.get("resolved_polarity_tone", "-"), mode,
        )
    day = create_source(PROJECT_ROOT, target, lang="ko").get_day(target)
    log.info("데이터: %s (%s)", day.source, day.date_label)
    log.info("일진: %s | 오행 %s", day.day_ganji, getattr(day, "element_label", element))
    for f in day.fortunes:
        log.info("  %s %s — %s (%s)", f.icon, f.name, f.basis, f.relation)

    out_dir = Path(args.out_dir) if args.out_dir else PROJECT_ROOT / "outputs" / f"{day.iso_date}-v2"
    if not out_dir.is_absolute():
        out_dir = (PROJECT_ROOT / out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    fonts = build_font_manager(theme, logger_=log)

    # 나레이션 (먼저 합성해 길이를 잰 뒤, 그 길이에 맞춰 훅/CTA 구간을 자동 맞춤)
    hook_info: dict | None = None
    outro_info: dict | None = None
    hook_sec, board_sec, outro_sec = HOOK_SEC, BOARD_SEC, OUTRO_SEC
    if not args.frames_only:
        hook_info = build_joined_narration(
            HOOK_PIECES, HOOK_GAP, out_dir / "narration_hook.mp3", out_dir / "narration_hook.json", force=args.force_tts
        )
        outro_info = build_joined_narration(
            OUTRO_PIECES, OUTRO_GAP, out_dir / "narration_outro.mp3", out_dir / "narration_outro.json", force=args.force_tts
        )
        hook_sec, board_sec, outro_sec = fit_timeline(hook_info["duration_sec"], outro_info["duration_sec"])
        log.info(
            "타임라인 자동 맞춤: 나레이션 훅 %.2f초 / CTA %.2f초 → 훅 %.2f + 보드 %.2f + CTA %.2f = 총 %.2f초",
            hook_info["duration_sec"], outro_info["duration_sec"],
            hook_sec, board_sec, outro_sec, hook_sec + board_sec + outro_sec,
        )

    renderer = Hook38Renderer(
        day, theme, fonts=fonts, logger_=log,
        hook_sec=hook_sec, board_sec=board_sec, outro_sec=outro_sec,
    )
    log.info("타임라인: 훅 %.2f초 → 보드 %.2f초(띠별 %.3f초×%d) → CTA %.2f초 = 총 %.2f초",
             renderer.hook_sec, renderer.board_sec, renderer.row_sec, renderer.n_rows, renderer.outro_sec, renderer.total_duration)

    # 미리보기 2장 (+ 램띠 여백 개선 확인용 v2 사본)
    hook_png = out_dir / "preview_hook_1s.png"
    board_png = out_dir / "preview_board_10s.png"
    board_png_v2 = out_dir / "preview_board_10s_v2.png"
    renderer.render_single(1.0).save(hook_png, format="PNG", optimize=True)
    board_img = renderer.render_single(10.0)
    board_img.save(board_png, format="PNG", optimize=True)
    board_img.save(board_png_v2, format="PNG", optimize=True)
    log.info("미리보기 저장: %s / %s / %s", hook_png, board_png, board_png_v2)
    if args.frames_only:
        return 0

    assert hook_info is not None and outro_info is not None
    outro_start = renderer.hook_sec + renderer.board_sec + OUTRO_LEAD
    if HOOK_START + hook_info["duration_sec"] > renderer.hook_sec - 0.05:
        log.warning("훅 나레이션(%.2f초)이 훅 구간(%.2f초) 끝에 너무 가깝습니다.", hook_info["duration_sec"], renderer.hook_sec)
    if outro_start + outro_info["duration_sec"] > renderer.total_duration - 0.05:
        log.warning("마무리 나레이션(%.2f초)이 영상 끝(%.2f초)에 너무 가깝습니다.", outro_info["duration_sec"], renderer.total_duration)
    log.info("나레이션 배치: 훅 %.2f→%.2f초 / CTA %.2f→%.2f초 (영상 %.2f초)",
             HOOK_START, HOOK_START + hook_info["duration_sec"],
             outro_start, outro_start + outro_info["duration_sec"], renderer.total_duration)

    # 메타데이터
    meta = build_hook38_metadata(day, theme)
    meta_path = write_metadata(meta, out_dir / f"metadata_{day.iso_date}.txt")
    log.info("메타데이터 저장: %s", meta_path)

    # BGM (오행 자동 매칭)
    audio_cfg = theme.get("audio", {}) or {}
    bgm_path = resolve_default_bgm(day, theme, audio_cfg)
    log.info("오행 자동 BGM 매칭: element=%s → %s", getattr(day, "element", "-"), bgm_path)

    video_path = out_dir / args.video_name
    probe = build_video_38(
        renderer, video_path,
        out_dir / "narration_hook.mp3", HOOK_START,
        out_dir / "narration_outro.mp3", outro_start,
        bgm_path,
        bgm_volume=float(audio_cfg.get("bgm_volume", 0.14)),
        bgm_fade_in=float(audio_cfg.get("bgm_fade_in_sec", 0.4)),
        bgm_fade_out=float(audio_cfg.get("bgm_fade_out_sec", 1.2)),
    )
    print("=== 38초 훅 쇼츠 생성 완료 ===")
    print(f"날짜      : {day.date_label} ({day.iso_date})")
    print(f"일진      : {day.day_ganji}")
    print(f"배경 테마 : {theme.get('resolved_element_label', '-')} {theme.get('resolved_polarity_label', '')} {theme.get('resolved_element_tone', '')}".rstrip())
    print(f"BGM       : {bgm_path}")
    print("대길 TOP4 : " + ", ".join(f.name for f in day.fortunes if f.icon == "○"))
    print(f"영상      : {video_path}")
    print(f"미리보기  : {hook_png} / {board_png}")
    print(f"메타      : {meta_path}")
    print(
        f"스펙      : {probe['width']}x{probe['height']} · {probe['video_codec']}/{probe['audio_codec']} · "
        f"{probe['duration']:.2f}초 · {probe['size_bytes'] / 1024 / 1024:.2f}MB · {time.time() - t0:.1f}초 소요"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="3초 훅 + 38초 압축형 운세 쇼츠 테스트 버전 생성기")
    p.add_argument("--date", default="2026-12-27", help="날짜 (기본 2026-12-27)")
    p.add_argument("--out-dir", default=None, help="출력 폴더 (기본 outputs/YYYY-MM-DD-v2)")
    p.add_argument("--theme", default=None, help="테마 JSON 경로 (기본 config/theme.json)")
    p.add_argument("--theme-mode", default=None, help="테마 모드 (기본 auto_element)")
    p.add_argument("--force-tts", action="store_true", help="캐시된 나레이션이 있어도 다시 합성")
    p.add_argument("--video-name", default="shorts_38s.mp4", help="출력 영상 파일명 (기본 shorts_38s.mp4)")
    p.add_argument("--frames-only", action="store_true", help="미리보기 2장만 저장하고 종료")
    p.add_argument("-v", "--verbose", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    setup_logging(args.verbose)
    try:
        return int(cmd_run(args) or 0)
    except KeyboardInterrupt:
        log.warning("사용자에 의해 중단되었습니다.")
        return 130
    except Exception as exc:  # noqa: BLE001
        log.error("오류: %s: %s", type(exc).__name__, exc)
        if args.verbose:
            raise
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
