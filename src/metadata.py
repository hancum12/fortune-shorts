"""유튜브 쇼츠 메타데이터(제목/설명/고정 댓글/해시태그) 생성 — ‘운세복주머니’ 3단 복붙 양식.

언어(ko/zh/en)별로 유튜브 쇼츠 전용 제목·설명·해시태그·고정 댓글을 만든다.
(글로벌 버전은 유튜브 쇼츠 전용 양식만 쓴다.)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from . import langs
from .models import FortuneDay
from .theme import Theme
from .fortune_generator import build_daily_tip, build_narration_script

YOUTUBE_TITLE_MAX = 100
YOUTUBE_DESC_MAX = 5000

BRAND_NAME = "운세복주머니"
TITLE_SUFFIX = "오늘의 띠별 운세 | 쥐띠~돼지띠 #오늘의운세 #띠별운세"
PINNED_COMMENT = (
    '오늘 내 띠 운세는 어떠셨나요? 댓글에 띠와 함께 "복 받아 갑니다!" '
    "남겨주시면 기분 좋은 하루가 찾아올 거예요 🧧"
)


def _fmt_time(sec: float) -> str:
    sec = int(round(sec))
    return f"{sec // 60}:{sec % 60:02d}"


@dataclass
class VideoMetadata:
    title: str
    description: str
    hashtags: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    pinned_comment: str = ""
    narration_script: str = ""

    def to_text(self) -> str:
        lines = [
            "[제목]",
            self.title,
            "",
            "[설명]",
            self.description,
            "",
        ]
        if self.narration_script:
            lines += [
                "[오늘의 나레이션 대본]",
                self.narration_script,
                "",
            ]
        lines += [
            "[고정 댓글]",
            self.pinned_comment,
            "",
            "[해시태그]",
            " ".join(self.hashtags),
            "",
            "[태그]",
            ", ".join(self.tags),
            "",
        ]
        return "\n".join(lines)


def _meta_lang(day: FortuneDay, lang: str | None = None) -> str:
    return langs.normalize_lang(lang or getattr(day, "lang", "ko"))


def _fmt_fields(day: FortuneDay, lang: str) -> dict[str, str]:
    cfg = langs.METADATA_CONFIG[lang]
    g_el = day.element
    vibe = langs.day_vibe(day.date, g_el)
    return {
        "date_label": day.date_label,
        "date_long": day.date_long_label,
        "brand": cfg.get("brand", ""),
        "month": str(day.date.month),
        "vibe": vibe["vibe"],
        "vibe_short": vibe["short"],
        "vibe_spoken": vibe["spoken"],
        "planet": vibe["planet_en"],
    }


def build_title(day: FortuneDay, lang: str | None = None) -> str:
    """제목: ko `{M}월 {D}일 {요일} 오늘의 띠별 운세 | …` / zh/en은 언어별 유튜브 쇼츠 제목."""
    lang = _meta_lang(day, lang)
    cfg = langs.METADATA_CONFIG[lang]
    if lang == "ko":
        title = f"{day.date_label} {TITLE_SUFFIX}"
    elif lang == "en":
        title = f"{day.date_label} · {cfg['title_suffix']}"
    else:
        title = f"{day.date_label} {cfg['title_suffix']}"
    if len(title) > YOUTUBE_TITLE_MAX:
        title = title[: YOUTUBE_TITLE_MAX - 1] + "…"
    return title


def build_hashtags(day: FortuneDay, lang: str | None = None) -> list[str]:
    """해시태그 — ko 기존 6개 / zh·en 유튜브 쇼츠 전용 해시태그."""
    lang = _meta_lang(day, lang)
    cfg = langs.METADATA_CONFIG[lang]
    month = day.date.month
    hashtags: list[str] = []
    for h in cfg["hashtags"]:
        tag = str(h).format(month=month)
        if tag and tag not in hashtags:
            hashtags.append(tag)
    return hashtags


def build_description(day: FortuneDay, hashtags: list[str], lang: str | None = None) -> str:
    """설명 & 해시태그 블록. ko는 설명 끝·해시태그 앞에 운명당 링크 문구가 들어간다."""
    lang = _meta_lang(day, lang)
    cfg = langs.METADATA_CONFIG[lang]
    fields = _fmt_fields(day, lang)
    lines = [
        str(cfg["desc1"]).format(**fields),
        str(cfg["desc2"]).format(**fields),
    ]
    link_block = str(cfg.get("link_block") or "").strip()
    if link_block:
        lines += ["", link_block.format(**fields), ""]
    lines.append(" ".join(hashtags))
    return "\n".join(lines)[:YOUTUBE_DESC_MAX]


def build_pinned_comment(lang: str | None = None) -> str:
    lang = langs.normalize_lang(lang or "ko")
    cfg = langs.METADATA_CONFIG[lang]
    comment = str(cfg["pinned"])
    link_block = str(cfg.get("link_block") or "").strip()
    if link_block:
        comment = f"{comment}\n\n{link_block}"
    return comment


def build_metadata(day: FortuneDay, theme: Theme | None = None, lang: str | None = None) -> VideoMetadata:
    # 양식은 채널 고정 템플릿을 쓴다(테마 hashtags 설정과 무관).
    _ = theme
    meta_lang = _meta_lang(day, lang)
    fields = _fmt_fields(day, meta_lang)
    hashtags = build_hashtags(day, meta_lang)
    title = build_title(day, meta_lang)
    description = build_description(day, hashtags, meta_lang)
    pinned_comment = build_pinned_comment(meta_lang)
    script = day.narration_script or build_narration_script(
        day.date, daily_tip=day.daily_tip or build_daily_tip(day.date, None, meta_lang), lang=meta_lang
    )

    cfg = langs.METADATA_CONFIG[meta_lang]
    extra = [str(t).format(**fields) for t in cfg.get("extra_tags", [])]
    tags: list[str] = []
    for t in [h.lstrip("#") for h in hashtags] + extra:
        clean = str(t).strip().lstrip("#")
        if clean and clean not in tags:
            tags.append(clean)
    # YouTube 태그 전체 길이 제한(약 500자) 안전하게 자르기
    trimmed: list[str] = []
    total = 0
    for t in tags:
        if total + len(t) + 1 > 480:
            break
        trimmed.append(t)
        total += len(t) + 1

    return VideoMetadata(
        title=title,
        description=description,
        hashtags=hashtags,
        tags=trimmed,
        pinned_comment=pinned_comment,
        narration_script=script,
    )


def write_metadata(meta: VideoMetadata, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(meta.to_text(), encoding="utf-8")
    return path
