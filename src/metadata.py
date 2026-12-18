"""유튜브 쇼츠 메타데이터(제목/설명/고정 댓글/해시태그) 생성 — ‘운세복주머니’ 3단 복붙 양식."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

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


def build_title(day: FortuneDay) -> str:
    """제목: `{M}월 {D}일 {요일} 오늘의 띠별 운세 | 쥐띠~돼지띠 #오늘의운세 #띠별운세`"""
    title = f"{day.date_label} {TITLE_SUFFIX}"
    if len(title) > YOUTUBE_TITLE_MAX:
        title = title[: YOUTUBE_TITLE_MAX - 1] + "…"
    return title


def build_hashtags(day: FortuneDay) -> list[str]:
    """해시태그: `#오늘의운세 #띠별운세 #{M}월운세 #운세복주머니 #쇼츠 #매일운세` (월은 날짜에서 자동 반영)."""
    month = day.date.month
    raw = [
        "#오늘의운세",
        "#띠별운세",
        f"#{month}월운세",
        "#운세복주머니",
        "#쇼츠",
        "#매일운세",
    ]
    hashtags: list[str] = []
    for h in raw:
        if h not in hashtags:
            hashtags.append(h)
    return hashtags


def build_description(day: FortuneDay, hashtags: list[str]) -> str:
    """설명 & 해시태그 (3줄 블록)."""
    lines = [
        f"{day.date_label}, {BRAND_NAME}에서 오늘의 띠별 운세를 전해 드립니다.",
        "출생연도는 입춘 이후 기준이며, 기분 좋은 하루를 위한 가벼운 참고로 봐 주세요.",
        " ".join(hashtags),
    ]
    return "\n".join(lines)[:YOUTUBE_DESC_MAX]


def build_pinned_comment() -> str:
    return PINNED_COMMENT


def build_metadata(day: FortuneDay, theme: Theme | None = None) -> VideoMetadata:
    # 양식은 ‘운세복주머니’ 채널 고정 템플릿을 쓴다(테마 hashtags 설정과 무관).
    _ = theme
    hashtags = build_hashtags(day)
    title = build_title(day)
    description = build_description(day, hashtags)
    pinned_comment = build_pinned_comment()
    script = day.narration_script or build_narration_script(
        day.date, daily_tip=day.daily_tip or build_daily_tip(day.date)
    )

    tags: list[str] = []
    for t in [h.lstrip("#") for h in hashtags] + [
        "12띠운세", "오늘운세", "운세풀이", day.date_label + " 운세", "shorts", "쇼츠",
    ]:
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
