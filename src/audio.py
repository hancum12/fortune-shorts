"""오늘의 일진 나레이션 오디오 준비·배포 — edge-tts로 만든 날짜별 해설을 웹 스튜디오와 공유한다.

- `prepare_daily_narration()` : outputs/YYYY-MM-DD/narration_daily.mp3 를 합성(또는 캐시 재사용)하고
  docs/assets/daily/YYYY-MM-DD.mp3 + YYYY-MM-DD.json 을 갱신해 웹 스튜디오가 키 없이도
  그날 고유의 일진 해설 음성을 바로 불러올 수 있게 한다.
- `resolve_narration_plan()` : 영상 합성에 쓸 나레이션 배치(인트로=오늘의 일진 대본, 아웃트로=기본 CTA)를 정리한다.
"""
from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from .errors import FortuneShortsError
from . import langs
from .models import FortuneDay
from .theme import Theme
from .fortune_generator import build_narration_script
from .tts import TtsError, default_rate_for, default_voice_for, synthesize_daily_audio

logger = logging.getLogger(__name__)


@dataclass
class DailyNarrationResult:
    path: Path
    provider: str
    voice: str
    duration_sec: float
    cached: bool
    script: str
    public_path: Path | None = None
    public_meta_path: Path | None = None
    warnings: list[str] = field(default_factory=list)


def _to_mp3(src: Path, dst: Path) -> Path:
    """WAV 등 다른 형식이면 MP3로 바꿔 저장한다(이미 .mp3면 그대로 복사)."""
    if src.suffix.lower() == ".mp3":
        if src.resolve() != dst.resolve():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        return dst
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst.with_suffix(src.suffix))
        return dst.with_suffix(src.suffix)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".part.mp3")
    subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-codec:a", "libmp3lame", "-b:a", "128k", str(tmp)],
        check=True, capture_output=True, timeout=120,
    )
    os.replace(tmp, dst)
    return dst


def _update_daily_index(public_dir: Path) -> None:
    dates = sorted(p.stem for p in public_dir.glob("*.mp3"))
    index = {"dates": dates, "updated_at": datetime.now().isoformat(timespec="seconds")}
    try:
        (public_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except OSError:
        pass


def prepare_daily_narration(
    day: FortuneDay,
    theme: Theme | None,
    out_dir: str | Path,
    project_root: str | Path,
    provider: str = "edge",
    voice: str | None = None,
    rate: str | None = None,
    publish: bool = True,
    force: bool = False,
    logger_: logging.Logger | None = None,
    lang: str | None = None,
) -> DailyNarrationResult | None:
    """그날의 `narration_script`로 narration_daily.mp3 를 만들고 docs/assets/daily 에 배포한다.

    ko는 기존처럼 docs/assets/daily/{date}.mp3, zh/en은 docs/assets/daily/zh|en/{date}.mp3 로 배포한다.
    """
    log = logger_ or logger
    lang = langs.normalize_lang(lang or getattr(day, "lang", "ko"))
    script = (day.narration_script or "").strip()
    if not script:
        log.warning("나레이션 대본(narration_script)이 비어 있어 오늘의 일진 해설을 만들지 않습니다.")
        return None
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    audio_cfg = (theme.get("audio", {}) if theme is not None else {}) or {}
    theme_voice = str(audio_cfg.get("daily_narration_voice", "") or "").strip()
    theme_rate = str(audio_cfg.get("daily_narration_rate", "") or "").strip()
    if lang == "ko":
        voice = voice or theme_voice or None
        rate = rate if rate is not None else (theme_rate or None)
    else:
        voice = voice or (theme_voice if theme_voice and theme_voice == default_voice_for(lang) else "") or default_voice_for(lang)
        rate = rate if rate is not None else (theme_rate if theme_rate else default_rate_for(lang))

    try:
        res = synthesize_daily_audio(
            script, out_dir, provider=provider, voice=voice, rate=rate, force=force, logger_=log, lang=lang,
        )
    except TtsError as exc:
        log.warning("오늘의 일진 해설 음성 합성 실패: %s", exc)
        return None

    result = DailyNarrationResult(
        path=Path(res["path"]), provider=str(res["provider"]), voice=str(res["voice"]),
        duration_sec=float(res["duration_sec"] or 0.0), cached=bool(res["cached"]), script=script,
    )
    if publish:
        from .ganji import day_ganji

        g = day_ganji(day.date)
        subdir = langs.DAILY_NARRATION_SUBDIR.get(lang, "")
        base_dir = Path(project_root) / str(audio_cfg.get("daily_narration_dir", "docs/assets/daily") or "docs/assets/daily")
        public_dir = base_dir / subdir if subdir else base_dir
        try:
            public_dir.mkdir(parents=True, exist_ok=True)
            mp3 = _to_mp3(result.path, public_dir / f"{day.iso_date}.mp3")
            script_short = build_narration_script(
                day.date, g, day.daily_tip, compact=True, lang=lang
            )
            if lang == "ko":
                meta = {
                    "date": day.iso_date,
                    "date_label": day.date_label,
                    "day_ganji": g.full_label,
                    "ganji_name": f"{g.name}일",
                    "ganji_hanja": g.hanja,
                    "element": g.element,
                    "element_ko": g.element_ko,
                    "element_hanja": g.element_hanja,
                    "element_label": g.element_label,
                    "daily_tip": day.daily_tip,
                    "narration_script": script,
                    "narration_script_short": script_short,
                    "audio": f"./assets/daily/{day.iso_date}.mp3",
                    "voice": result.voice,
                    "provider": result.provider,
                    "duration_sec": round(result.duration_sec, 3),
                    "generated_at": datetime.now().isoformat(timespec="seconds"),
                }
            elif lang == "zh":
                animal = langs.ZH_ZODIAC_NAMES[g.branch_idx % 12]
                meta = {
                    "date": day.iso_date,
                    "date_label": day.date_label,
                    "lang": lang,
                    "day_ganji": f"{g.hanja}日({animal}日)",
                    "ganji_name": f"{g.hanja}日",
                    "ganji_hanja": g.hanja,
                    "element": g.element,
                    "element_label": langs.ELEMENT_LABELS["zh"][g.element],
                    "daily_tip": day.daily_tip,
                    "narration_script": script,
                    "narration_script_short": script_short,
                    "audio": f"./assets/daily/{subdir}/{day.iso_date}.mp3",
                    "voice": result.voice,
                    "provider": result.provider,
                    "duration_sec": round(result.duration_sec, 3),
                    "generated_at": datetime.now().isoformat(timespec="seconds"),
                }
            else:
                vibe = langs.day_vibe(day.date, g.element)
                meta = {
                    "date": day.iso_date,
                    "date_label": day.date_label,
                    "lang": lang,
                    "day_ganji": vibe["vibe"],
                    "ganji_name": vibe["vibe"],
                    "ganji_hanja": g.hanja,
                    "element": vibe["day_element"],
                    "element_label": vibe["short"],
                    "day_vibe": vibe,
                    "daily_tip": day.daily_tip,
                    "narration_script": script,
                    "narration_script_short": script_short,
                    "audio": f"./assets/daily/{subdir}/{day.iso_date}.mp3",
                    "voice": result.voice,
                    "provider": result.provider,
                    "duration_sec": round(result.duration_sec, 3),
                    "generated_at": datetime.now().isoformat(timespec="seconds"),
                }
            meta_path = public_dir / f"{day.iso_date}.json"
            meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            _update_daily_index(public_dir)
            result.public_path = mp3
            result.public_meta_path = meta_path
            log.info("웹 스튜디오용 일진 해설 배포: %s (%.2f초)", mp3, result.duration_sec)
        except Exception as exc:  # noqa: BLE001 - 배포 실패가 영상 생성을 막지 않게
            msg = f"docs/assets/daily 배포 실패: {exc}"
            result.warnings.append(msg)
            log.warning("%s", msg)
    return result


__all__ = ["DailyNarrationResult", "prepare_daily_narration"]
