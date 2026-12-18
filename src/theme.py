"""테마(theme.json) 로드와 기본값 병합."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from .errors import ThemeError

DEFAULT_THEME: dict[str, Any] = {
    "resolution": {"width": 1080, "height": 1920},
    "fps": 30,
    "timing": {
        "intro_duration": 3.0,
        "per_zodiac_duration": 4.0,
        "outro_duration": 4.0,
        "highlight_up_sec": 0.22,
        "highlight_down_sec": 0.28,
        "crossfade_sec": 0.30,
        "intro_fade_in_sec": 0.30,
    },
    "safe_area": {"enabled": True, "right_pct": 18, "bottom_pct": 28, "top_pct": 0, "left_pct": 0},
    "fonts": {"regular": "", "bold": "", "synthetic_bold": True, "candidates_regular": [], "candidates_bold": []},
    "colors": {
        "bg_stops": [[0.0, "#C8431F"], [0.28, "#DA5A31"], [0.55, "#E67547"], [0.80, "#F0A172"], [1.0, "#F8C7A5"]],
        "hl_good_left": "#1F6B45",
        "hl_good_right": "#2F8B57",
        "hl_neutral_left": "#9A5A12",
        "hl_neutral_right": "#C9821E",
        "hl_caution_left": "#8F1D18",
        "hl_caution_right": "#C4241B",
        "hl_text": "#FFFFFF",
    },
    "content": {
        "title": "오늘의 띠별 운세",
        "date_badge_format": "• {date_label} · {ganji_label} •",
        "date_badge_format_plain": "• {date_label} •",
        "years_format": "short",
        "year_suffix": "년생",
        "cta_text": "내 띠 찾으면 두 번 눌러 복 받아 가세요 ♥",
        "cta_emphasis": "두 번 눌러 복 받아 가세요",
        "notice_text": "오늘과 내 띠의 전통 풀이 · 출생년도는 입춘 이후 기준",
        "intro_title": "오늘의\n띠별 운세",
        "intro_subtitle": "12띠의 오늘 운세를 하나씩 짚어드립니다",
        "intro_hint": "좋아요·구독하고 내일 운세도 받아보세요",
        "outro_line1": "오늘의 운세는 어떠셨나요?",
        "outro_line2": "내일도 좋은 기운 가득하세요!",
        "outro_cta": "좋아요 · 구독 · 알림 설정",
        "outro_footer": "내일 다시 만나요!",
    },
    "show_status_icon": True,
    "show_ganji_in_canvas": True,
    "background_image": "",
    "hashtags": ["#오늘의운세", "#띠별운세", "#운세복주머니", "#쇼츠", "#매일운세"],
    "audio": {
        "bgm": "assets/bgm_calm.mp3",
        "bgm_volume": 0.14,
        "bgm_fade_in_sec": 0.4,
        "bgm_fade_out_sec": 1.2,
        "sfx": "",
        "sfx_volume": 0.55,
        "narration_path": "assets/narration_cta.mp3",
        "narration_volume": 1.0,
        "narration_delay_sec": 0.3,
        "narration_repeat_outro": True,
        "narration_end_margin_sec": 0.5,
    },
}


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


class Theme:
    """점 표기 접근을 지원하는 테마 래퍼. 예: theme.get('colors.gold')."""

    def __init__(self, data: dict[str, Any], project_root: Path, path: Path | None = None) -> None:
        self.data = data
        self.project_root = project_root
        self.path = path
        self.logger = None

    def get(self, dotted: str, default: Any = None) -> Any:
        node: Any = self.data
        for part in dotted.split("."):
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                return default
        return node if node is not None else default

    def color(self, key: str, default: str = "#000000") -> str:
        return str(self.get(f"colors.{key}", default))

    def resolve_path(self, raw: str | None) -> Path | None:
        """상대 경로는 프로젝트 루트(없으면 테마 파일 폴더) 기준으로 해석한다."""
        if not raw or not str(raw).strip():
            return None
        p = Path(str(raw)).expanduser()
        if p.is_absolute():
            return p
        for base in (self.project_root, self.path.parent if self.path else None, self.path.parent.parent if self.path else None):
            if base is None:
                continue
            cand = (base / p).resolve()
            if cand.exists():
                return cand
        return (self.project_root / p).resolve()

    @property
    def width(self) -> int:
        return int(self.get("resolution.width", 1080))

    @property
    def height(self) -> int:
        return int(self.get("resolution.height", 1920))

    @property
    def fps(self) -> int:
        return int(self.get("fps", 30))


def load_theme(theme_path: str | Path | None, project_root: Path) -> Theme:
    path = Path(theme_path) if theme_path else project_root / "config" / "theme.json"
    if not path.is_absolute():
        candidate = (Path.cwd() / path)
        path = candidate if candidate.exists() else (project_root / path)
    path = path.resolve()
    if not path.exists():
        raise ThemeError(
            f"테마 파일을 찾을 수 없습니다: {path}\n"
            f"해결: --theme 경로를 지정하거나 {project_root / 'config' / 'theme.json'} 파일을 만드세요."
        )
    try:
        with path.open("r", encoding="utf-8-sig") as fp:
            user_data = json.load(fp)
    except json.JSONDecodeError as exc:
        raise ThemeError(f"테마 JSON 문법 오류 ({path}): {exc}") from exc
    if not isinstance(user_data, dict):
        raise ThemeError(f"테마 파일은 JSON 객체여야 합니다: {path}")
    merged = deep_merge(DEFAULT_THEME, user_data)
    # 구버전 timing 키(intro_sec/row_sec/outro_sec)만 지정한 테마도 새 키로 이어 받는다.
    user_timing = user_data.get("timing")
    if isinstance(user_timing, dict):
        for old_key, new_key in (
            ("intro_sec", "intro_duration"),
            ("row_sec", "per_zodiac_duration"),
            ("outro_sec", "outro_duration"),
        ):
            if old_key in user_timing and new_key not in user_timing:
                merged["timing"][new_key] = user_timing[old_key]
    return Theme(merged, project_root=project_root, path=path)
