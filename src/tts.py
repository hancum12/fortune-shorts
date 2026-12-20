"""나레이션 음성 합성(TTS) — 오늘의 일진 대본을 실제 한국어 음성 MP3로 만든다.

- 기본 엔진: edge-tts (인터넷 연결만 있으면 API 키 없이 무료로 한국어 신경망 음성 합성)
    · ko-KR-SunHiNeural (여성, 다정한 톤 — 기본)
    · ko-KR-InJoonNeural (남성)
  생성 파일: outputs/YYYY-MM-DD/narration_daily.mp3
- 선택 엔진: Gemini TTS (GEMINI_API_KEY 가 있을 때)
    · gemini-2.5-flash-preview-tts → 24kHz PCM(L16) 응답을 WAV로 저장

`narration_daily.mp3`는 그날의 `narration_script`(날짜·일진·오행·대길 띠·daily_tip·CTA)를
그대로 읽어, 영상 초반부 나레이션으로 쓰인다. 같은 대본·목소리·속도면 캐시된 파일을 재사용한다.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import logging
import os
import urllib.error
import urllib.request
import wave
from datetime import datetime
from pathlib import Path
from typing import Any

from .errors import FortuneShortsError
from . import langs

logger = logging.getLogger(__name__)

EDGE_VOICES = (
    "ko-KR-SunHiNeural", "ko-KR-InJoonNeural",
    "zh-CN-XiaoxiaoNeural", "zh-CN-YunxiNeural",
    "en-US-JennyNeural", "en-US-AriaNeural",
)
DEFAULT_EDGE_VOICE = "ko-KR-SunHiNeural"
DEFAULT_EDGE_RATE = "+12%"
DEFAULT_GEMINI_TTS_MODEL = "gemini-2.5-flash-preview-tts"
DEFAULT_GEMINI_TTS_VOICE = "Kore"


def default_voice_for(lang: str = "ko") -> str:
    lang = langs.normalize_lang(lang)
    return langs.LANG_AUDIO.get(lang, {}).get("daily_narration_voice", DEFAULT_EDGE_VOICE)


def default_rate_for(lang: str = "ko") -> str:
    lang = langs.normalize_lang(lang)
    return langs.LANG_AUDIO.get(lang, {}).get("daily_narration_rate", DEFAULT_EDGE_RATE)


class TtsError(FortuneShortsError):
    """TTS 합성 실패."""


def script_fingerprint(text: str, provider: str, voice: str, rate: str = "") -> str:
    raw = f"{provider}|{voice}|{rate}|{' '.join(str(text or '').split())}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _edge_available() -> bool:
    try:
        import edge_tts  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


async def _edge_save(text: str, out_path: Path, voice: str, rate: str) -> None:
    import edge_tts

    kwargs: dict[str, Any] = {"voice": voice}
    if rate:
        kwargs["rate"] = rate
    communicate = edge_tts.Communicate(text, **kwargs)
    await communicate.save(str(out_path))


def synthesize_edge(text: str, out_path: str | Path, voice: str = DEFAULT_EDGE_VOICE, rate: str = DEFAULT_EDGE_RATE) -> Path:
    """edge-tts로 한국어 음성을 합성해 MP3로 저장한다."""
    text = " ".join(str(text or "").split())
    if not text:
        raise TtsError("TTS로 읽을 대본이 비어 있습니다.")
    if not _edge_available():
        raise TtsError(
            "edge-tts 패키지가 설치되어 있지 않습니다. `pip install edge-tts` 후 다시 실행하세요."
        )
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".part")
    try:
        asyncio.run(_edge_save(text, tmp, voice or DEFAULT_EDGE_VOICE, rate or DEFAULT_EDGE_RATE))
    except Exception as exc:  # noqa: BLE001 - 네트워크/서비스 오류를 한 번에 안내
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
        raise TtsError(f"edge-tts 합성 실패: {type(exc).__name__}: {exc}") from exc
    if not tmp.exists() or tmp.stat().st_size == 0:
        raise TtsError("edge-tts가 빈 파일을 만들었습니다.")
    os.replace(tmp, out)
    return out


def synthesize_gemini_tts(
    text: str,
    out_path: str | Path,
    api_key: str | None = None,
    model: str = DEFAULT_GEMINI_TTS_MODEL,
    voice: str = DEFAULT_GEMINI_TTS_VOICE,
    timeout: int = 120,
    lang: str = "ko",
) -> Path:
    """Gemini TTS(generateContent AUDIO)로 음성을 합성해 WAV로 저장한다."""
    text = " ".join(str(text or "").split())
    key = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
    if not key:
        raise TtsError("Gemini TTS를 쓰려면 GEMINI_API_KEY가 필요합니다.")
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    prompt = langs.LANG_AUDIO.get(langs.normalize_lang(lang), {}).get("gemini_tts_prompt", "한국어로 따뜻하고 자연스럽게 읽어 주세요")
    body = {
        "contents": [{"parts": [{"text": f"{prompt}:\n{text}"}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice or DEFAULT_GEMINI_TTS_VOICE}}},
        },
    }
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        method="POST",
    )
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        part = data["candidates"][0]["content"]["parts"][0]
        inline = part.get("inlineData") or part.get("inline_data") or {}
        b64 = inline.get("data") or ""
        if not b64:
            raise TtsError("Gemini TTS 응답에 오디오 데이터가 없습니다.")
        pcm = base64.b64decode(b64)
    except TtsError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise TtsError(f"Gemini TTS 실패: {type(exc).__name__}: {exc}") from exc
    wav_out = out.with_suffix(".wav")
    with wave.open(str(wav_out), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(pcm)
    return wav_out


def _probe_duration(path: Path) -> float:
    import shutil
    import subprocess

    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return 0.0
    try:
        res = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
            capture_output=True, text=True, timeout=30,
        )
        return float(res.stdout.strip().splitlines()[0])
    except Exception:  # noqa: BLE001
        return 0.0


def synthesize_daily_audio(
    script_text: str,
    out_dir: str | Path,
    provider: str = "edge",
    voice: str | None = None,
    rate: str | None = None,
    gemini_api_key: str | None = None,
    force: bool = False,
    logger_: logging.Logger | None = None,
    lang: str = "ko",
) -> dict[str, Any]:
    """그날의 나레이션 대본 → outputs/.../narration_daily.mp3.

    반환: {"path": Path, "provider": str, "voice": str, "duration_sec": float, "cached": bool, "fingerprint": str}
    `provider="edge"`(기본)가 실패하고 Gemini 키가 있으면 Gemini TTS로 자동 폴백한다.
    lang으로 목소리 기본값(ko: ko-KR-SunHiNeural · zh: zh-CN-XiaoxiaoNeural · en: en-US-JennyNeural)을 고른다.
    """
    log = logger_ or logger
    lang = langs.normalize_lang(lang)
    text = " ".join(str(script_text or "").split())
    if not text:
        raise TtsError("나레이션 대본이 비어 있어 오디오를 만들 수 없습니다.")
    out_dir = Path(out_dir)
    provider = (provider or "edge").strip().lower()
    default_voice = default_voice_for(lang)
    use_voice = voice or (DEFAULT_GEMINI_TTS_VOICE if provider.startswith("gemini") else default_voice)
    use_rate = (rate if rate is not None else default_rate_for(lang)) if provider == "edge" else ""
    fp = script_fingerprint(text, provider, use_voice, use_rate)
    ext = "wav" if provider.startswith("gemini") else "mp3"
    audio_path = out_dir / f"narration_daily.{ext}"
    meta_path = out_dir / "narration_daily.json"
    cached_meta: dict[str, Any] = {}
    if meta_path.exists():
        try:
            cached_meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            cached_meta = {}
    if not force and audio_path.exists() and cached_meta.get("fingerprint") == fp and audio_path.stat().st_size > 512:
        dur = _probe_duration(audio_path)
        log.info("나레이션 오디오 캐시 재사용: %s (%.2f초, %s)", audio_path, dur, use_voice)
        return {
            "path": audio_path, "provider": provider, "voice": use_voice,
            "duration_sec": dur, "cached": True, "fingerprint": fp, "script": text,
        }

    log.info("나레이션 합성 시작: provider=%s voice=%s lang=%s (%.0f자)", provider, use_voice, lang, len(text))
    err: Exception | None = None
    if provider in ("edge", "auto"):
        try:
            synthesize_edge(text, audio_path, voice=use_voice or default_voice, rate=use_rate or default_rate_for(lang))
            provider_used = "edge"
            err = None
        except Exception as exc:  # noqa: BLE001
            err = exc
            log.warning("edge-tts 합성 실패: %s", exc)
            provider_used = ""
    else:
        provider_used = ""

    if provider.startswith("gemini") or (not provider_used and (gemini_api_key or os.environ.get("GEMINI_API_KEY"))):
        try:
            gmodel = os.environ.get("GEMINI_TTS_MODEL", "").strip() or DEFAULT_GEMINI_TTS_MODEL
            gvoice = voice if (voice and provider.startswith("gemini")) else DEFAULT_GEMINI_TTS_VOICE
            wav = synthesize_gemini_tts(text, audio_path, api_key=gemini_api_key, model=gmodel, voice=gvoice, lang=lang)
            audio_path = wav
            provider_used = "gemini"
            err = None
        except Exception as exc:  # noqa: BLE001
            err = exc
            log.warning("Gemini TTS 합성 실패: %s", exc)

    if not provider_used or not audio_path.exists():
        raise TtsError(f"나레이션 음성을 만들지 못했습니다: {err}")

    dur = _probe_duration(audio_path)
    meta = {
        "date_dir": out_dir.name,
        "lang": lang,
        "provider": provider_used,
        "voice": voice or (DEFAULT_GEMINI_TTS_VOICE if provider_used == "gemini" else default_voice),
        "rate": use_rate if provider_used == "edge" else "",
        "duration_sec": round(dur, 3),
        "fingerprint": fp,
        "script": text,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }
    try:
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except OSError:
        pass
    log.info("나레이션 합성 완료: %s (%.2f초, provider=%s)", audio_path, dur, provider_used)
    return {
        "path": audio_path, "provider": provider_used, "voice": meta["voice"],
        "duration_sec": dur, "cached": False, "fingerprint": fp, "script": text,
    }


__all__ = [
    "EDGE_VOICES",
    "DEFAULT_EDGE_VOICE",
    "DEFAULT_EDGE_RATE",
    "DEFAULT_GEMINI_TTS_MODEL",
    "DEFAULT_GEMINI_TTS_VOICE",
    "TtsError",
    "default_voice_for",
    "default_rate_for",
    "script_fingerprint",
    "synthesize_edge",
    "synthesize_gemini_tts",
    "synthesize_daily_audio",
]
