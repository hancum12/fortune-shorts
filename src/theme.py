"""테마(theme.json) 로드와 기본값 병합."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from .errors import ThemeError
from . import langs

# --------------------------------------------------------------------------- #
# 일진 천간 오행(목·화·토·금·수) 5색 전통 테마 팔레트
#   - theme_mode="auto_element"(기본): 그날 일진의 천간 오행 팔레트를 자동 적용
#   - theme_mode="wood"|"fire"|"earth"|"metal"|"water": 수동 고정
#   - theme_mode="custom": theme.json colors 를 그대로 사용
#   어떤 테마에서도 12띠 카드(크림색)·표정 배지(대길/무난/조심)·날짜 배지·하단 배너·입춘 안내문의
#   대비가 선명하도록 팔레트마다 배경/글자/배지/배너 색을 함께 정의한다.
# --------------------------------------------------------------------------- #
ELEMENT_ORDER: tuple[str, ...] = ("wood", "fire", "earth", "metal", "water")
ELEMENT_META: dict[str, dict[str, str]] = {
    "wood": {"key": "wood", "ko": "목", "hanja": "木", "name": "나무", "tone": "청록·비취 한옥 톤"},
    "fire": {"key": "fire", "ko": "화", "hanja": "火", "name": "불", "tone": "단청 홍색 톤"},
    "earth": {"key": "earth", "ko": "토", "hanja": "土", "name": "흙", "tone": "황금·황토 톤"},
    "metal": {"key": "metal", "ko": "금", "hanja": "金", "name": "쇠", "tone": "먹색·은빛+금테 톤"},
    "water": {"key": "water", "ko": "수", "hanja": "水", "name": "물", "tone": "깊은 남색·청자 톤"},
}

# 테마와 무관하게 유지하는 공통(가독성 확보) 색 — 12띠 크림색 카드·표정 배지·글자·배너 텍스트
_THEME_COMMON_COLORS: dict[str, Any] = {
    "card_fill": "#FFF6E4",
    "card_fill_highlight": "#FFFEF7",
    "card_border": "#EAD2A2",
    "divider": "#E3C48E",
    "text_name": "#1D2B5C",
    "text_years": "#4A2C22",
    "text_fortune": "#1D2B5C",
    "subtitle_text": "#FFF3DC",
    "cta_text": "#FFFFFF",
    "cta_text_emphasis": "#FFE08A",
    "icon_good": "#2E8B57",
    "icon_neutral": "#D98A00",
    "icon_caution": "#C62828",
    "hl_good_left": "#1F6B45",
    "hl_good_right": "#2F8B57",
    "hl_neutral_left": "#9A5A12",
    "hl_neutral_right": "#C9821E",
    "hl_caution_left": "#8F1D18",
    "hl_caution_right": "#C4241B",
    "hl_text": "#FFFFFF",
}

# 오행별 배경·포인트·배지·배너 색 (bg_stops 시작→끝은 요청된 전통 색감 그대로, 아래쪽은 안내문 가독성을 위해 밝게 여운)
_ELEMENT_COLOR_OVERRIDES: dict[str, dict[str, Any]] = {
    "wood": {
        "bg_stops": [[0.0, "#0F4C3A"], [0.30, "#155C47"], [0.58, "#1E7A5E"], [0.82, "#5AA88B"], [1.0, "#C4E3D5"]],
        "gold": "#F3D27C", "gold_light": "#FFF1C9", "gold_dark": "#7E5F1C", "frame": "#F0D486",
        "title_fill": "#123B2E", "title_outline": "#FFE9B4", "title_outline_edge": "#7A5A1C", "title_shadow": "#06251B",
        "badge_fill": "#0B3B2D", "badge_fill_dark": "#06251B", "badge_border": "#F3D27C", "badge_text": "#FFF1C9",
        "card_shadow": "#06251B", "card_border_highlight": "#F2C24A", "text_notice": "#0B3A2C",
        "cta_fill_left": "#0E5C45", "cta_fill_right": "#1E8A68", "cta_border": "#FFE9B4",
        "sparkle": "#FFF0C0", "cloud_fill": "#E9F6EF", "cloud_outline": "#F3D27C",
        "pouch_fill": "#16805F", "pouch_dark": "#0B4A38",
    },
    "fire": {
        "bg_stops": [[0.0, "#A8241E"], [0.28, "#C03024"], [0.55, "#D9462F"], [0.80, "#ED8A68"], [1.0, "#F8C7A5"]],
        "gold": "#F4C869", "gold_light": "#FFE9B4", "gold_dark": "#A56E26", "frame": "#F2C369",
        "title_fill": "#1E2C60", "title_outline": "#FFD98F", "title_outline_edge": "#B9782A", "title_shadow": "#4A1D0E",
        "badge_fill": "#6B2440", "badge_fill_dark": "#43142A", "badge_border": "#F4C869", "badge_text": "#FFE7AB",
        "card_shadow": "#5A1A0A", "card_border_highlight": "#F2B24A", "text_notice": "#5A2414",
        "cta_fill_left": "#C4241B", "cta_fill_right": "#E43B2B", "cta_border": "#FFD98F",
        "sparkle": "#FFE6A8", "cloud_fill": "#FFE9CC", "cloud_outline": "#F4C869",
        "pouch_fill": "#D8352A", "pouch_dark": "#9E1F18",
    },
    "earth": {
        "bg_stops": [[0.0, "#7E4E12"], [0.30, "#96601A"], [0.58, "#C48324"], [0.82, "#E7B95C"], [1.0, "#F7E1B4"]],
        "gold": "#F7D57E", "gold_light": "#FFF2CC", "gold_dark": "#7A4E10", "frame": "#F6D88E",
        "title_fill": "#4A2A08", "title_outline": "#FFE9B0", "title_outline_edge": "#6E3E08", "title_shadow": "#3A1D04",
        "badge_fill": "#5A3608", "badge_fill_dark": "#3C2204", "badge_border": "#F7D57E", "badge_text": "#FFF2CC",
        "card_shadow": "#3E2004", "card_border_highlight": "#F0A93B", "text_notice": "#4A2A08",
        "cta_fill_left": "#8F4E10", "cta_fill_right": "#B76818", "cta_border": "#FFE9B0",
        "sparkle": "#FFF1C4", "cloud_fill": "#FFF1D6", "cloud_outline": "#F7D57E",
        "pouch_fill": "#C9751F", "pouch_dark": "#8A4A10",
    },
    "metal": {
        "bg_stops": [[0.0, "#252E3D"], [0.32, "#2F3B4F"], [0.58, "#45536B"], [0.82, "#8796AF"], [1.0, "#D5DEEA"]],
        "gold": "#F4C869", "gold_light": "#FFE9B4", "gold_dark": "#8E6A24", "frame": "#F4C869",
        "title_fill": "#1B2432", "title_outline": "#FFE3A0", "title_outline_edge": "#8E6A24", "title_shadow": "#0B1018",
        "badge_fill": "#2B3648", "badge_fill_dark": "#151C28", "badge_border": "#F4C869", "badge_text": "#FFE9B4",
        "card_shadow": "#0E141E", "card_border_highlight": "#F4C869", "text_notice": "#1E2635",
        "cta_fill_left": "#2C3648", "cta_fill_right": "#4A5B78", "cta_border": "#F4C869",
        "sparkle": "#FFF0C8", "cloud_fill": "#E8EDF5", "cloud_outline": "#F4C869",
        "pouch_fill": "#5A6B88", "pouch_dark": "#2C3648",
    },
    "water": {
        "bg_stops": [[0.0, "#13264B"], [0.32, "#19325F"], [0.58, "#244880"], [0.82, "#5E86BD"], [1.0, "#C5D8EF"]],
        "gold": "#F2D07C", "gold_light": "#FFF0C8", "gold_dark": "#84631F", "frame": "#EED184",
        "title_fill": "#0E2142", "title_outline": "#FFE9B4", "title_outline_edge": "#7E5E1C", "title_shadow": "#07132A",
        "badge_fill": "#142A52", "badge_fill_dark": "#0A1A36", "badge_border": "#F2D07C", "badge_text": "#FFF0C8",
        "card_shadow": "#081832", "card_border_highlight": "#F2C24A", "text_notice": "#0F1E3C",
        "cta_fill_left": "#1A3A6E", "cta_fill_right": "#2C5C9C", "cta_border": "#FFE9B4",
        "sparkle": "#FFF0C8", "cloud_fill": "#E5EEF8", "cloud_outline": "#F2D07C",
        "pouch_fill": "#2A5A96", "pouch_dark": "#132A52",
    },
}

ELEMENT_THEMES: dict[str, dict[str, Any]] = {
    key: {**_THEME_COMMON_COLORS, **_ELEMENT_COLOR_OVERRIDES[key]} for key in ELEMENT_ORDER
}

THEME_MODES: tuple[str, ...] = ("auto_element", "wood", "fire", "earth", "metal", "water", "custom")

# 천간 음양(홀짝) — 같은 오행이 이틀 연속(예: 무진=양토 → 기사=음토) 걸려도
# 배경 톤과 무늬 밀도로 한눈에 구분되도록 한다. 양간(갑·병·무·경·임)=밝은 톤, 음간(을·정·기·신·계)=깊고 묵직한 톤.
POLARITY_META: dict[str, dict[str, str]] = {
    "yang": {"key": "yang", "ko": "양", "hanja": "陽", "name": "양간", "tone": "밝고 환한 톤"},
    "yin": {"key": "yin", "ko": "음", "hanja": "陰", "name": "음간", "tone": "깊고 묵직한 톤"},
}
POLARITY_ORDER: tuple[str, ...] = ("yang", "yin")


def _hex_to_rgb(value: str) -> tuple[int, int, int] | None:
    s = str(value).strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        return None
    try:
        return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
    except ValueError:
        return None


def _mix_hex(color: str, other: str, amount: float) -> str:
    """color를 other 쪽으로 amount(0~1)만큼 섞은 #RRGGBB. 파싱 실패 시 원래 값 유지."""
    a, b = _hex_to_rgb(color), _hex_to_rgb(other)
    if a is None or b is None:
        return color
    t = max(0.0, min(1.0, float(amount)))
    rgb = tuple(int(round(a[i] * (1.0 - t) + b[i] * t)) for i in range(3))
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def apply_polarity_tone(colors: dict[str, Any], polarity: str | None) -> dict[str, Any]:
    """오행 팔레트에 천간 음양 톤을 반영한다(양간=밝은 톤, 음간=깊고 묵직한 톤).

    배경 그라데이션(bg_stops)의 밝기·깊이를 바꾸고, 반짝임·구름 색도 톤에 맞춰 살짝 조정한다.
    하늘색 계열만 건드리므로 카드·배지·배너의 대비는 그대로 유지된다.
    """
    out = copy.deepcopy(colors)
    if polarity not in POLARITY_META:
        return out
    stops = out.get("bg_stops") or []
    if polarity == "yang":
        # 양간: 따뜻한 흰빛을 섞어 한 톤 환하게
        out["bg_stops"] = [[p, _mix_hex(str(c), "#FFF6E0", 0.11)] for p, c in stops]
        if out.get("sparkle"):
            out["sparkle"] = _mix_hex(str(out["sparkle"]), "#FFFFFF", 0.28)
        if out.get("cloud_fill"):
            out["cloud_fill"] = _mix_hex(str(out["cloud_fill"]), "#FFFFFF", 0.20)
    else:
        # 음간: 먹빛을 섞어 한 톤 깊고 묵직하게
        out["bg_stops"] = [[p, _mix_hex(str(c), "#120A06", 0.17)] for p, c in stops]
        if out.get("sparkle"):
            out["sparkle"] = _mix_hex(str(out["sparkle"]), "#D9B36A", 0.30)
        if out.get("cloud_fill"):
            out["cloud_fill"] = _mix_hex(str(out["cloud_fill"]), str(out.get("gold", "#D9B36A")), 0.22)
    return out


def polarity_of(target: Any) -> str:
    """날짜의 일진 천간으로 음양을 정한다 — 양간(갑·병·무·경·임)=yang, 음간(을·정·기·신·계)=yin."""
    from .ganji import day_ganji

    try:
        stem_idx = int(getattr(day_ganji(target), "stem_idx", 0))
    except Exception:  # noqa: BLE001 - 날짜 해석 실패 시 기본 양간
        return "yang"
    return "yang" if stem_idx % 2 == 0 else "yin"


def element_palette(element: str) -> dict[str, Any]:
    """오행 키 → colors 팔레트(딕셔너리 복사본)."""
    return copy.deepcopy(ELEMENT_THEMES[element])


def theme_mode_of(theme: "Theme") -> str:
    mode = str(theme.get("theme_mode", "auto_element") or "auto_element").strip().lower()
    return mode if mode in THEME_MODES else "auto_element"


def resolve_element_key(target: Any, mode: str = "auto_element") -> str | None:
    """theme_mode와 날짜로 실제 적용할 오행 키를 정한다(custom이면 None)."""
    mode = str(mode or "auto_element").strip().lower()
    if mode == "custom":
        return None
    if mode in ELEMENT_META:
        return mode
    from .ganji import day_ganji

    return day_ganji(target).element


def apply_element_theme(theme: "Theme", element: str, polarity: str | None = None) -> "Theme":
    """테마의 colors를 해당 오행 팔레트로 교체한 새 Theme를 돌려준다.

    polarity('yang'|'yin')가 주어지면 같은 오행이 이틀 연속 걸려도 구분되도록
    음양 톤(양간=밝은 톤, 음간=깊고 묵직한 톤)을 함께 적용한다.
    """
    if element not in ELEMENT_THEMES:
        return theme
    data = copy.deepcopy(theme.data)
    colors = dict(data.get("colors", {}) or {})
    colors.update(element_palette(element))
    if polarity in POLARITY_META:
        colors = apply_polarity_tone(colors, polarity)
    data["colors"] = colors
    data["resolved_element"] = element
    meta = ELEMENT_META[element]
    data["resolved_element_label"] = f"{meta['ko']}({meta['hanja']})"
    data["resolved_element_tone"] = meta["tone"]
    if polarity in POLARITY_META:
        pm = POLARITY_META[polarity]
        data["resolved_polarity"] = polarity
        data["resolved_polarity_label"] = f"{pm['ko']}({pm['hanja']})"
        data["resolved_polarity_tone"] = pm["tone"]
    return Theme(data, theme.project_root, theme.path)


def resolve_theme_for_date(theme: "Theme", target: Any, mode: str | None = None) -> "Theme":
    """날짜(또는 수동 theme_mode)에 맞는 오행 테마(+천간 음양 톤)를 적용한 Theme을 반환한다."""
    use_mode = str(mode).strip().lower() if mode else theme_mode_of(theme)
    element = resolve_element_key(target, use_mode)
    if element is None:
        return theme
    return apply_element_theme(theme, element, polarity=polarity_of(target))


def apply_lang_theme(theme: "Theme", lang: str = "ko") -> "Theme":
    """언어(ko/zh/en)별 content 문구와 나레이션 음성 설정을 적용한 새 Theme를 돌려준다.

    - ko: 기존 theme.json content를 그대로 두고, 새로 추가된 키만 기본값으로 채운다.
    - zh/en: 캔버스·제목·배너·안내문·나레이션 CTA 음성 경로를 해당 언어 기본값으로 바꾼다.
      (CLI --theme로 직접 덮어쓴 값이 있으면 그 값을 우선한다)
    """
    lang = langs.normalize_lang(lang)
    data = copy.deepcopy(theme.data)
    content = dict(data.get("content", {}) or {})
    lang_content = langs.LANG_CONTENT.get(lang, {})
    if lang == "ko":
        for k, v in lang_content.items():
            content.setdefault(k, v)
    else:
        content.update(lang_content)
    data["content"] = content
    data["lang"] = lang
    audio = dict(data.get("audio", {}) or {})
    audio_cfg = langs.LANG_AUDIO.get(lang, {})
    if lang != "ko":
        audio["narration_path"] = audio_cfg.get("narration_path", audio.get("narration_path", "assets/narration_cta.mp3"))
        audio["daily_narration_voice"] = audio_cfg.get("daily_narration_voice", audio.get("daily_narration_voice", ""))
        audio["daily_narration_rate"] = audio_cfg.get("daily_narration_rate", audio.get("daily_narration_rate", ""))
    data["audio"] = audio
    return Theme(data, theme.project_root, theme.path)


DEFAULT_THEME: dict[str, Any] = {
    "resolution": {"width": 1080, "height": 1920},
    "fps": 30,
    "theme_mode": "auto_element",
    "timing": {
        "intro_duration": 4.5,
        "per_zodiac_duration": 4.0,
        "outro_duration": 5.5,
        "highlight_up_sec": 0.22,
        "highlight_down_sec": 0.28,
        "crossfade_sec": 0.30,
        "intro_fade_in_sec": 0.30,
    },
    "safe_area": {"enabled": True, "right_pct": 18, "bottom_pct": 28, "top_pct": 0, "left_pct": 0},
    "fonts": {"regular": "", "bold": "", "synthetic_bold": True, "candidates_regular": [], "candidates_bold": []},
    "colors": {
        "bg_stops": [[0.0, "#A8241E"], [0.28, "#C03024"], [0.55, "#D9462F"], [0.80, "#ED8A68"], [1.0, "#F8C7A5"]],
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
        "date_badge_format": "{date_label} · {ganji_label}",
        "date_badge_format_plain": "{date_label}",
        "years_format": "short",
        "year_suffix": "년생",
        "cta_text": "내 띠 찾으면 두 번 톡톡! 복 받아 가세요 ♥",
        "cta_emphasis": "두 번 톡톡! 복 받아 가세요",
        "notice_text": "오늘과 내 띠의 전통 풀이 · 출생년도는 입춘 이후 기준",
        "intro_title": "오늘의 일진",
        "intro_big_line": "{ganji_name}일 · {animal}의 날",
        "intro_chip": "천간 오행 · {element_label} {element_name} 기운",
        "intro_tip_title": "오늘의 한 줄 팁",
        "intro_best_label": "오늘 특히 좋은 띠",
        "intro_subtitle": "12띠의 오늘 운세를 하나씩 짚어드립니다",
        "intro_hint": "좋아요·구독하고 내일 운세도 받아보세요",
        "intro_strip_label": "이어서 12띠 운세가 이어집니다",
        "outro_line1": "오늘의 운세는 어떠셨나요?",
        "outro_line2": "내일도 좋은 기운 가득하세요!",
        "outro_cta": "좋아요 · 구독 · 알림 설정",
        "outro_footer": "내일 다시 만나요!",
        "legend_good": "대길(합·내 띠 날)",
        "legend_neutral": "무난(평·파)",
        "legend_caution": "조심(충·형·해)",
    },
    "show_status_icon": True,
    "show_ganji_in_canvas": True,
    "background_image": "",
    "hashtags": ["#오늘의운세", "#띠별운세", "#운세복주머니", "#쇼츠", "#매일운세"],
    "audio": {
        "bgm": "assets/bgm_calm.mp3",
        "bgm_by_element": {
            "wood": "assets/bgm_wood.mp3",
            "fire": "assets/bgm_fire.mp3",
            "earth": "assets/bgm_earth.mp3",
            "metal": "assets/bgm_metal.mp3",
            "water": "assets/bgm_water.mp3",
        },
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
        "daily_narration_voice": "ko-KR-SunHiNeural",
        "daily_narration_rate": "+12%",
        "daily_narration_dir": "docs/assets/daily",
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
