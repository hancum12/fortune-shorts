"""유튜브 쇼츠 메타데이터(제목/설명/해시태그) 생성."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .models import FortuneDay
from .theme import Theme

YOUTUBE_TITLE_MAX = 100
YOUTUBE_DESC_MAX = 5000


def _fmt_time(sec: float) -> str:
    sec = int(round(sec))
    return f"{sec // 60}:{sec % 60:02d}"


@dataclass
class VideoMetadata:
    title: str
    description: str
    hashtags: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)

    def to_text(self) -> str:
        lines = [
            "[제목]",
            self.title,
            "",
            "[설명]",
            self.description,
            "",
            "[해시태그]",
            " ".join(self.hashtags),
            "",
            "[태그]",
            ", ".join(self.tags),
            "",
        ]
        return "\n".join(lines)


def build_metadata(day: FortuneDay, theme: Theme) -> VideoMetadata:
    content = theme.get("content", {}) or {}
    timing = theme.get("timing", {}) or {}
    intro = float(timing.get("intro_duration", timing.get("intro_sec", 3.0)))
    row = float(timing.get("per_zodiac_duration", timing.get("row_sec", 4.0)))

    title = f"{day.date_label} 오늘의 띠별 운세 | 쥐띠부터 돼지띠까지 12띠 총정리 #shorts"
    if len(title) > YOUTUBE_TITLE_MAX:
        title = title[: YOUTUBE_TITLE_MAX - 1] + "…"

    desc_lines: list[str] = [
        f"{day.date_label}, 오늘의 12띠별 운세를 한눈에 확인하세요!",
        "",
        "▼ 띠별 오늘의 운세",
    ]
    for i, f in enumerate(day.fortunes):
        t = intro + i * row
        two_lines = " / ".join(f.lines)
        basis_part = f" | 근거: {f.basis}" if f.basis else ""
        desc_lines.append(f"[{_fmt_time(t)}] {f.icon} {f.name} ({f.years_short}) - {two_lines} [{f.icon_label}]{basis_part}")
    if day.day_ganji:
        desc_lines += ["", f"오늘의 일진: {day.day_ganji} (60갑자 일진과 12띠 전통 상성 기준)"]
    desc_lines += [
        "",
        f"※ {content.get('notice_text', '오늘과 내 띠의 전통 풀이 · 출생년도는 입춘 이후 기준')}",
        str(content.get("cta_text", "내 띠 찾으면 두 번 눌러 복 받아 가세요 ♥")),
        str(content.get("intro_hint", "좋아요·구독하고 내일 운세도 받아보세요")),
        "",
    ]

    base_hashtags = [str(h) for h in (theme.get("hashtags", []) or []) if str(h).strip()]
    date_tag = f"#{day.date.month}월{day.date.day}일운세"
    hashtags: list[str] = []
    for h in [date_tag] + base_hashtags:
        h = h if h.startswith("#") else f"#{h}"
        if h not in hashtags:
            hashtags.append(h)

    desc_lines.append(" ".join(hashtags))
    description = "\n".join(desc_lines)[:YOUTUBE_DESC_MAX]

    tags: list[str] = []
    for t in hashtags + ["12띠운세", "오늘운세", "운세풀이", day.date_label + " 운세", "shorts", "쇼츠"]:
        clean = t.lstrip("#").strip()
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

    return VideoMetadata(title=title, description=description, hashtags=hashtags, tags=trimmed)


def write_metadata(meta: VideoMetadata, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(meta.to_text(), encoding="utf-8")
    return path
