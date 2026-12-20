"""띠별 운세 쇼츠 이미지 렌더러 (Pillow 전용, 외부 이미지 없이 전통 디자인을 그린다).

- render_base(): 정지 표 1장 (preview.png)
- iter_frames(): 인트로 → 12띠 하이라이트 → 아웃트로 프레임 시퀀스 (1080x1920)
"""
from __future__ import annotations

import logging
import math
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Iterator

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from .errors import FontNotFoundError
from . import langs
from .ganji import day_ganji
from .icons import zodiac_icon
from .models import FortuneDay, ZodiacFortune
from .theme import POLARITY_META, Theme

logger = logging.getLogger(__name__)

RGBA = tuple[int, int, int, int]

# 오행 키 → 읽기 좋은 이름(인트로 칩 문구) — ko 기본값, 언어별 표기는 langs.ELEMENT_NAMES
ELEMENT_NAMES: dict[str, str] = {
    "wood": "나무", "fire": "불", "earth": "흙", "metal": "쇠", "water": "물",
}


# --------------------------------------------------------------------------- #
# 색/그라데이션 유틸
# --------------------------------------------------------------------------- #
def hex_rgba(value: str, alpha: int = 255) -> RGBA:
    s = str(value).strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) == 6:
        r, g, b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
        return (r, g, b, alpha)
    if len(s) == 8:
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), int(s[6:8], 16))
    raise ValueError(f"색상 값이 올바르지 않습니다: {value!r}")


def lighten(color: str, amount: float = 0.85) -> RGBA:
    r, g, b, _ = hex_rgba(color)
    return (
        int(r + (255 - r) * amount),
        int(g + (255 - g) * amount),
        int(b + (255 - b) * amount),
        255,
    )


def darken(color: str, amount: float = 0.2) -> RGBA:
    """색을 어둡게(amount 0~1만큼 검정으로 섞음) — 흰 글씨 대비를 높일 때 사용."""
    r, g, b, _ = hex_rgba(color)
    k = max(0.0, min(1.0, amount))
    return (int(round(r * (1 - k))), int(round(g * (1 - k))), int(round(b * (1 - k))), 255)


# --------------------------------------------------------------------------- #
# 등급 표정 아이콘(벡터 도형) — 이모지 폰트 없이 Pillow/Canvas 어디서든 동일하게 그린다
# --------------------------------------------------------------------------- #
_FACE_FILL = (255, 224, 102, 255)
_FACE_LINE = (92, 52, 16, 255)
_FACE_BLUSH = (255, 176, 140, 255)
_DROP_BLUE = (86, 194, 245, 255)


def _draw_sweat_drop(d: ImageDraw.ImageDraw, x: float, y: float, s: float) -> None:
    """땀방울: 아래 둥근 물방울 + 위 뾰족한 끝 + 흰 하이라이트 점."""
    br = s * 0.55
    by = y + s * 0.45
    d.polygon([(x, y - s * 0.95), (x - br * 0.92, by - br * 0.25), (x + br * 0.92, by - br * 0.25)], fill=_DROP_BLUE)
    d.ellipse((x - br, by - br, x + br, by + br), fill=_DROP_BLUE)
    hr = br * 0.32
    hx, hy = x - br * 0.45, by - br * 0.30
    d.ellipse((hx - hr, hy - hr, hx + hr, hy + hr), fill=(255, 255, 255, 235))


def _draw_face_icon(d: ImageDraw.ImageDraw, kind: str, cx: float, cy: float, size: float) -> None:
    """등급 표정 얼굴(노란 원 + 눈·입·볼·땀방울)을 벡터 도형으로 그린다.

    kind: "good"(눈웃음 활짝) / "neutral"(잔잔한 미소) / "caution"(걱정 눈썹 + 땀방울)
    """
    r = size / 2.0
    lw_face = max(2, int(round(size * 0.075)))
    lw = max(3, int(round(size * 0.12)))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=_FACE_FILL, outline=_FACE_LINE, width=lw_face)
    # 볼터치
    for sx in (-1, 1):
        bx, by, br = cx + sx * r * 0.56, cy + r * 0.28, r * 0.20
        d.ellipse((bx - br, by - br * 0.72, bx + br, by + br * 0.72), fill=_FACE_BLUSH)
    if kind == "good":
        # 눈웃음(∩ ∩) + 활짝 미소
        for sx in (-1, 1):
            ex, ey, er = cx + sx * r * 0.36, cy - r * 0.12, r * 0.22
            d.arc((ex - er, ey - er, ex + er, ey + er), start=200, end=340, fill=_FACE_LINE, width=lw)
        mr = r * 0.46
        d.arc((cx - mr, cy + r * 0.02 - mr, cx + mr, cy + r * 0.02 + mr), start=20, end=160, fill=_FACE_LINE, width=lw)
    elif kind == "neutral":
        # 단정한 점눈 + 잔잔한 미소
        for sx in (-1, 1):
            ex, ey, er = cx + sx * r * 0.36, cy - r * 0.10, r * 0.125
            d.ellipse((ex - er, ey - er, ex + er, ey + er), fill=_FACE_LINE)
        mr = r * 0.34
        d.arc((cx - mr, cy + r * 0.06 - mr, cx + mr, cy + r * 0.06 + mr), start=25, end=155, fill=_FACE_LINE, width=lw)
    else:
        # 걱정 눈썹 + 점눈 + 동그란 입 + 땀방울
        for sx in (-1, 1):
            ex, ey, er = cx + sx * r * 0.33, cy - r * 0.08, r * 0.125
            d.ellipse((ex - er, ey - er, ex + er, ey + er), fill=_FACE_LINE)
        bw = max(2, int(round(size * 0.09)))
        d.line([(cx - r * 0.56, cy - r * 0.34), (cx - r * 0.20, cy - r * 0.46)], fill=_FACE_LINE, width=bw)
        d.line([(cx + r * 0.56, cy - r * 0.34), (cx + r * 0.20, cy - r * 0.46)], fill=_FACE_LINE, width=bw)
        d.ellipse((cx - r * 0.16, cy + r * 0.18, cx + r * 0.16, cy + r * 0.46), fill=_FACE_LINE)
        _draw_sweat_drop(d, cx + r * 0.78, cy - r * 0.52, r * 0.42)


def smoothstep(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _vertical_gradient(w: int, h: int, c_top: str, c_bottom: str) -> Image.Image:
    top = np.array(hex_rgba(c_top)[:3], dtype=np.float32)
    bot = np.array(hex_rgba(c_bottom)[:3], dtype=np.float32)
    t = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    column = (top[None, :] * (1 - t) + bot[None, :] * t).astype(np.uint8)  # (h, 3)
    arr = np.repeat(column[:, None, :], w, axis=1)
    return Image.fromarray(arr, "RGB")


def _horizontal_gradient(w: int, h: int, c_left: str, c_right: str) -> Image.Image:
    a = np.array(hex_rgba(c_left)[:3], dtype=np.float32)
    b = np.array(hex_rgba(c_right)[:3], dtype=np.float32)
    t = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :, None]
    row = (a[None, None, :] * (1 - t) + b[None, None, :] * t).astype(np.uint8)  # (1,w,3)
    arr = np.repeat(row, h, axis=0)
    return Image.fromarray(arr, "RGB")


def _rounded_gradient(w: int, h: int, radius: int, c_top: str, c_bottom: str, horizontal: bool = False) -> Image.Image:
    grad = _horizontal_gradient(w, h, c_top, c_bottom) if horizontal else _vertical_gradient(w, h, c_top, c_bottom)
    mask = Image.new("L", (max(1, w), max(1, h)), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
    out = grad.convert("RGBA")
    out.putalpha(mask)
    return out


def cover_resize(img: Image.Image, w: int, h: int) -> Image.Image:
    scale = max(w / img.width, h / img.height)
    nw, nh = max(w, int(round(img.width * scale))), max(h, int(round(img.height * scale)))
    resized = img.resize((nw, nh), Image.LANCZOS)
    left = (nw - w) // 2
    top = (nh - h) // 2
    return resized.crop((left, top, left + w, top + h))


# --------------------------------------------------------------------------- #
# 폰트
# --------------------------------------------------------------------------- #
class FontManager:
    def __init__(self, regular_path: Path, bold_path: Path | None, synthetic_bold: bool, logger_: logging.Logger | None = None) -> None:
        self.regular_path = regular_path
        self.bold_path = bold_path
        self.synthetic_bold = synthetic_bold or bold_path is None
        self.has_real_bold = bold_path is not None
        self._cache: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}
        self.logger = logger_ or logger

    def font(self, size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
        size = max(1, int(round(size)))
        path = self.bold_path if (bold and self.has_real_bold and self.bold_path is not None) else self.regular_path
        key = (str(path), size)
        if key not in self._cache:
            self._cache[key] = ImageFont.truetype(str(path), size)
        return self._cache[key]

    def stroke(self, size: int, bold: bool = False) -> int:
        """합성 볼드(외곽선 덧칠) 두께. 실제 굵은 폰트가 있으면 0."""
        if not bold or self.has_real_bold and not self.synthetic_bold:
            return 0
        if size < 16:
            return 0
        if size < 40:
            return 1
        return max(2, int(round(size * 0.045)))

    def text_width(self, text: str, size: int, bold: bool = False) -> float:
        font = self.font(size, bold)
        sw = self.stroke(size, bold)
        return float(font.getlength(text) + sw * 2)

    def draw(
        self,
        draw: ImageDraw.ImageDraw,
        xy: tuple[float, float],
        text: str,
        size: int,
        fill: RGBA | str,
        bold: bool = False,
        anchor: str = "la",
        stroke_extra: int = 0,
        stroke_fill: RGBA | str | None = None,
        stroke_width: int | None = None,
    ) -> None:
        if not text:
            return
        font = self.font(size, bold)
        sw = self.stroke(size, bold) if stroke_width is None else stroke_width
        sw += stroke_extra
        draw.text(
            xy,
            text,
            font=font,
            fill=fill,
            anchor=anchor,
            stroke_width=max(0, sw),
            stroke_fill=stroke_fill if stroke_fill is not None else fill,
        )


def _try_load_font(path: Path) -> tuple[bool, str]:
    if not path.exists():
        return False, "파일 없음"
    if not path.is_file():
        return False, "파일이 아님"
    try:
        f = ImageFont.truetype(str(path), 24)
        mask = f.getmask("가")
        if mask.getbbox() is None or f.getlength("가") <= 0:
            return False, "한글 글리프 없음"
    except Exception as exc:  # noqa: BLE001 - 폰트 로드 실패 사유를 그대로 보여 준다
        return False, f"로드 실패 ({exc})"
    return True, "ok"


def build_font_manager(
    theme: Theme,
    cli_font: str | None = None,
    cli_font_bold: str | None = None,
    logger_: logging.Logger | None = None,
) -> FontManager:
    """테마/환경변수/CLI/후보 경로 순으로 한글 폰트를 찾아 FontManager를 만든다."""
    log = logger_ or logger
    env_regular = os.environ.get("FORTUNE_FONT_PATH", "").strip()
    env_bold = os.environ.get("FORTUNE_FONT_BOLD_PATH", "").strip()
    theme_regular = str(theme.get("fonts.regular", "") or "").strip()
    theme_bold = str(theme.get("fonts.bold", "") or "").strip()
    candidates_regular = list(theme.get("fonts.candidates_regular", []) or [])
    candidates_bold = list(theme.get("fonts.candidates_bold", []) or [])
    synthetic_allowed = bool(theme.get("fonts.synthetic_bold", True))

    def collect(cli: str | None, env: str, theme_val: str, cands: list[str]) -> list[tuple[str, Path]]:
        out: list[tuple[str, Path]] = []
        seen: set[str] = set()
        for label, raw in (("CLI", cli), ("환경변수", env), ("theme.json", theme_val)):
            if raw and str(raw).strip():
                key = str(raw).strip()
                if key not in seen:
                    seen.add(key)
                    out.append((label, Path(key).expanduser()))
        for c in cands:
            if c and str(c).strip() and str(c).strip() not in seen:
                seen.add(str(c).strip())
                out.append(("후보 경로", Path(str(c)).expanduser()))
        return out

    regular_checked: list[str] = []
    regular_path: Path | None = None
    for origin, path in collect(cli_font, env_regular, theme_regular, candidates_regular):
        ok, reason = _try_load_font(path)
        regular_checked.append(f"  - [{origin}] {path} ({reason})")
        if ok:
            regular_path = path
            break
    if regular_path is None:
        raise FontNotFoundError(
            "한글 폰트 파일을 찾지 못했습니다.\n"
            "확인한 경로:\n" + "\n".join(regular_checked) + "\n"
            "해결 방법:\n"
            "  1) theme.json 의 fonts.regular 에 한글 폰트(.ttf/.otf/.ttc) 절대경로를 지정하세요.\n"
            "  2) 또는 환경변수 FORTUNE_FONT_PATH=/경로/폰트.ttf 로 지정하세요.\n"
            "  3) 또는 CLI 옵션 --font /경로/폰트.ttf 로 지정하세요.\n"
            "  4) 폰트가 없다면 설치: Linux `sudo apt-get install fonts-noto-cjk` / "
            "Windows는 C:/Windows/Fonts/malgun.ttf(맑은 고딕), macOS는 /System/Library/Fonts/AppleSDGothicNeo.ttc 가 기본 포함입니다."
        )

    bold_checked: list[str] = []
    bold_path: Path | None = None
    for origin, path in collect(cli_font_bold, env_bold, theme_bold, candidates_bold):
        if path == regular_path and style_is_regular_only(path):
            bold_checked.append(f"  - [{origin}] {path} (굵은 폰트 아님 → 합성 볼드 사용)")
            continue
        ok, reason = _try_load_font(path)
        bold_checked.append(f"  - [{origin}] {path} ({reason})")
        if ok:
            bold_path = path
            break

    synthetic = synthetic_allowed or bold_path is None
    log.info("한글 폰트: regular=%s / bold=%s (synthetic=%s)", regular_path, bold_path or regular_path, synthetic)
    if bold_path is None:
        log.info(
            "굵은 한글 폰트를 찾지 못해 합성 볼드(외곽선)로 표시합니다. "
            "더 선명한 굵은 글씨를 원하면 theme.json fonts.bold 또는 FORTUNE_FONT_BOLD_PATH를 지정하세요."
        )
    return FontManager(regular_path, bold_path, synthetic_bold=synthetic, logger_=log)


def style_is_regular_only(path: Path) -> bool:
    name = path.name.lower()
    return not any(tag in name for tag in ("bold", "black", "heavy", "extrabold", "semibold"))


# --------------------------------------------------------------------------- #
# 레이아웃
# --------------------------------------------------------------------------- #
@dataclass
class Layout:
    width: int
    height: int
    cx: float
    frame: tuple[int, int, int, int]
    content_left: int
    content_right: int
    badge_y: int
    badge_h: int
    title_top: int
    title_size: int
    cards_top: int
    card_x: int
    card_w: int
    card_h: int
    card_gap: int
    cards_bottom: int
    cta_top: int
    cta_h: int
    cta_left: int
    cta_right: int
    notice_cy: int
    legend_cy: int
    k: float  # 카드 내부 요소 배율


# --------------------------------------------------------------------------- #
# SceneRenderer
# --------------------------------------------------------------------------- #
class SceneRenderer:
    def __init__(
        self,
        day: FortuneDay,
        theme: Theme,
        fonts: FontManager | None = None,
        template_image: str | Path | None = None,
        show_status_icon: bool | None = None,
        logger_: logging.Logger | None = None,
    ) -> None:
        self.day = day
        self.theme = theme
        self.logger = logger_ or logger
        self.fonts = fonts or build_font_manager(theme, logger_=self.logger)
        self.width = theme.width
        self.height = theme.height
        self.fps = theme.fps
        self.timing = theme.get("timing", {}) or {}
        self.intro_sec = float(self.timing.get("intro_duration", self.timing.get("intro_sec", 3.0)))
        self.row_sec = float(self.timing.get("per_zodiac_duration", self.timing.get("row_sec", 4.0)))
        self.outro_sec = float(self.timing.get("outro_duration", self.timing.get("outro_sec", 4.0)))
        self.up_sec = float(self.timing.get("highlight_up_sec", 0.22))
        self.down_sec = float(self.timing.get("highlight_down_sec", 0.28))
        self.crossfade_sec = float(self.timing.get("crossfade_sec", 0.30))
        self.intro_fade_in_sec = float(self.timing.get("intro_fade_in_sec", 0.30))
        self.show_status_icon = bool(theme.get("show_status_icon", True)) if show_status_icon is None else show_status_icon
        self.show_ganji_in_canvas = bool(theme.get("show_ganji_in_canvas", True))
        self.lang = langs.normalize_lang(getattr(day, "lang", "ko"))
        self.ganji = day_ganji(day.date)
        self.vibe = langs.day_vibe(day.date, self.ganji.element)
        self.zh_animal = langs.ZH_ZODIAC_NAMES[self.ganji.branch_idx % 12]
        if self.lang == "zh":
            self.ganji_label = f"{self.ganji.hanja}日({self.zh_animal}日)"
        elif self.lang == "en":
            self.ganji_label = self.vibe["vibe"]
        else:
            self.ganji_label = f"{self.ganji.name}일({self.ganji.animal} 날)"
        self.element = self.ganji.element
        self.element_label = langs.ELEMENT_LABELS[self.lang].get(self.element, self.ganji.element_label)
        self.element_name = langs.ELEMENT_NAMES[self.lang].get(self.element, ELEMENT_NAMES.get(self.element, ""))
        self.status_labels = langs.LANG_GRADES[self.lang]
        content_from_theme = dict(theme.get("content", {}) or {})
        if self.lang == "ko":
            self.content = {**langs.LANG_CONTENT["ko"], **content_from_theme}
        else:
            self.content = {**langs.LANG_CONTENT[self.lang]}
        self._fmt_fields = {
            "date_label": day.date_label,
            "date_long": day.date_long_label,
            "ganji_label": self.ganji_label,
            "ganji_name": self.ganji.name,
            "ganji_hanja": self.ganji.hanja,
            "animal": self.zh_animal if self.lang == "zh" else self.ganji.animal,
            "vibe": self.vibe["vibe"],
            "vibe_short": self.vibe["short"],
            "element_label": self.element_label,
            "element_name": self.element_name,
            "element_en": langs.WESTERN_ELEMENT_EN[self.vibe["day_element"]],
            "planet": self.vibe["planet_en"],
        }
        self.daily_tip = (day.daily_tip or "").strip()
        self.narration_script = (day.narration_script or "").strip()

        tmpl = template_image if template_image else (theme.resolve_path(str(theme.get("background_image", "") or "")) if theme.get("background_image") else None)
        if tmpl is not None:
            tmpl = Path(tmpl)
            if not tmpl.exists():
                raise FontNotFoundError(f"배경 템플릿 이미지를 찾을 수 없습니다: {tmpl}")
        self.template_path = tmpl

        self.layout = self._compute_layout()
        self.bg_layer = self._build_background()
        self.board_base = self._build_board_base()
        self.intro_frame = self._build_intro()
        self.outro_frame = self._build_outro()
        self.intro_dark = ImageEnhance.Brightness(self.intro_frame).enhance(0.30)
        self._hl_cards = self._build_highlight_cards()
        self._alpha_tables = [[int(v * lvl / 32) for v in range(256)] for lvl in range(33)]
        self._board_start = self.board_base  # 인트로→본편 크로스페이드용

    # ---- 타임라인 --------------------------------------------------------- #
    @property
    def n_rows(self) -> int:
        return len(self.day.fortunes)

    @property
    def board_duration(self) -> float:
        return self.row_sec * self.n_rows

    @property
    def total_duration(self) -> float:
        return self.intro_sec + self.board_duration + self.outro_sec

    @property
    def total_frames(self) -> int:
        return int(round(self.total_duration * self.fps))

    @property
    def sfx_times(self) -> list[float]:
        """각 띠 하이라이트 시작 시점(초)."""
        return [self.intro_sec + i * self.row_sec for i in range(self.n_rows)]

    # ---- 레이아웃 계산 ----------------------------------------------------- #
    def _compute_layout(self) -> Layout:
        W, H = self.width, self.height
        sa = self.theme.get("safe_area", {}) or {}
        if bool(sa.get("enabled", True)):
            right_limit = W * (1 - float(sa.get("right_pct", 18)) / 100.0)
            bottom_limit = H * (1 - float(sa.get("bottom_pct", 28)) / 100.0)
            left_limit = W * float(sa.get("left_pct", 0)) / 100.0
            top_limit = H * float(sa.get("top_pct", 0)) / 100.0
        else:
            right_limit, bottom_limit, left_limit, top_limit = W, H, 0, 0

        frame_left = int(round(left_limit + 24))
        frame_top = int(round(top_limit + 32))
        frame_right = int(math.floor(right_limit - 9))
        frame_bottom = int(math.floor(bottom_limit - 10))
        content_left = frame_left + 24
        content_right = frame_right - 24
        cx = (content_left + content_right) / 2.0

        badge_h = 54
        badge_y = frame_top + 20
        title_size = 72
        title_top = badge_y + badge_h + 2
        title_block_h = int(title_size * 1.16) + 8
        cards_top = title_top + title_block_h + 14

        cta_h = 78
        notice_font = 21
        legend_h = self._LEGEND_PILL_H
        # 하단 순서: 12띠 카드 → ○△! 범례(확대) → 붉은 배너 → 입춘 안내문
        notice_cy = frame_bottom - 12 - int(notice_font * 0.72)
        cta_top = notice_cy - int(notice_font * 0.72) - 8 - cta_h
        legend_cy = cta_top - 12 - legend_h // 2
        legend_top = legend_cy - legend_h // 2
        # 마지막 카드의 금색 하이라이트 글로우(약 17px)까지 범례와 겹치지 않게 20px 여유
        cards_avail = (legend_top - 20) - cards_top
        gap = 5
        card_h = max(48, (cards_avail - gap * (12 - 1)) // 12)
        used = card_h * 12 + gap * 11
        cards_y0 = cards_top + max(0, (cards_avail - used) // 2)

        card_x = content_left
        card_w = content_right - content_left
        k = max(1.0, min(1.45, card_h / 81.0))

        return Layout(
            width=W, height=H, cx=cx,
            frame=(frame_left, frame_top, frame_right, frame_bottom),
            content_left=content_left, content_right=content_right,
            badge_y=badge_y, badge_h=badge_h,
            title_top=title_top, title_size=title_size,
            cards_top=cards_y0, card_x=card_x, card_w=card_w, card_h=card_h,
            card_gap=gap, cards_bottom=cards_y0 + used,
            cta_top=cta_top, cta_h=cta_h, cta_left=content_left, cta_right=content_right,
            notice_cy=notice_cy, legend_cy=legend_cy, k=k,
        )

    # ---- 배경 ------------------------------------------------------------- #
    def _bg_element(self) -> str:
        """배경 무늬에 쓸 오행 키(테마에 없으면 그날 일진의 천간 오행)."""
        el = str(self.theme.get("resolved_element", "") or self.ganji.element or "fire").lower()
        return el if el in ("wood", "fire", "earth", "metal", "water") else "fire"

    def _bg_polarity(self) -> str:
        """천간 음양 — 양간(짝수 천간)=yang(밝은 톤), 음간(홀수 천간)=yin(깊고 묵직한 톤)."""
        pol = str(self.theme.get("resolved_polarity", "") or "").lower()
        if pol in POLARITY_META:
            return pol
        return "yang" if int(getattr(self.ganji, "stem_idx", 0)) % 2 == 0 else "yin"

    @staticmethod
    def _leaf_points(cx: float, cy: float, length: float, width: float, angle_deg: float) -> list[tuple[float, float]]:
        """대나무 잎 모양(양 끝이 뾰족한 잎) 폴리곤 좌표."""
        ang = math.radians(angle_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        n = 12
        pts: list[tuple[float, float]] = []
        for side in (1, -1):
            seq = range(n + 1) if side == 1 else range(n, -1, -1)
            for i in seq:
                t = i / n
                u = (t - 0.5) * length
                v = side * math.sin(t * math.pi) * width * 0.5
                pts.append((cx + u * ca - v * sa, cy + u * sa + v * ca))
        return pts

    def _paste_mood_layer(self, layer: Image.Image, polarity: str, L: Layout) -> Image.Image:
        """음양 분위기 — 양간은 위쪽에 환한 햇살 광휘, 음간은 위·아래 가장자리에 깊은 비네트."""
        W, H = self.width, self.height
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        if polarity == "yang":
            cx, cy, radius = L.cx, 150.0, 600.0
            dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2 * 0.72) / radius
            alpha = np.clip(1.0 - dist, 0.0, 1.0) ** 2 * 44.0
            mood_arr = np.zeros((H, W, 4), dtype=np.uint8)
            mood_arr[..., 0], mood_arr[..., 1], mood_arr[..., 2] = 255, 244, 212
            mood_arr[..., 3] = np.clip(alpha, 0, 255).astype(np.uint8)
            return Image.alpha_composite(layer, Image.fromarray(mood_arr, "RGBA"))
        # 음간: 위·아래 가장자리와 좌우 모서리를 깊게 가라앉힌다
        top = np.clip(1.0 - yy / 300.0, 0.0, 1.0) ** 1.6 * 64.0
        bottom = np.clip((yy - (H - 330.0)) / 330.0, 0.0, 1.0) ** 1.6 * 78.0
        side = np.clip(1.0 - np.minimum(xx, W - 1 - xx) / 150.0, 0.0, 1.0) ** 1.8 * 34.0
        alpha = np.clip(top + bottom + side, 0.0, 110.0)
        mood_arr = np.zeros((H, W, 4), dtype=np.uint8)
        mood_arr[..., 0], mood_arr[..., 1], mood_arr[..., 2] = 16, 8, 4
        mood_arr[..., 3] = alpha.astype(np.uint8)
        return Image.alpha_composite(layer, Image.fromarray(mood_arr, "RGBA"))

    def _build_element_pattern_layer(self) -> Image.Image:
        """오행 5종 배경 무늬 + 천간 음양 변주 레이어.

        - 목(木): 대나무 줄기·잎사귀  - 화(火): 전통 창살·등불  - 토(土): 기와지붕·산수 능선
        - 금(金): 보름달·구름·별     - 수(水): 물결·별빛
        - 양간=더 밝고 여유 있게(sp)·음간=더 촘촘하고 차분하게
        """
        W, H = self.width, self.height
        L = self.layout
        element = self._bg_element()
        polarity = self._bg_polarity()
        k = 1.0 if polarity == "yang" else 0.84          # 음간은 무늬를 조금 더 차분하게
        sp = 1.14 if polarity == "yang" else 0.86          # 음간은 무늬 간격을 촘촘하게(묵직한 결)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        layer = self._paste_mood_layer(layer, polarity, L)
        pat = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(pat)
        gold = hex_rgba(self.theme.color("gold", "#F4C869"))
        gold_light = hex_rgba(self.theme.color("gold_light", "#FFE9B4"))
        gold_dark = hex_rgba(self.theme.color("gold_dark", "#A56E26"))
        sparkle = hex_rgba(self.theme.color("sparkle", "#FFE6A8"))
        cloud_fill = hex_rgba(self.theme.color("cloud_fill", "#FFE9CC"))
        cloud_outline = hex_rgba(self.theme.color("cloud_outline", "#F4C869"))
        if element == "wood":
            self._pattern_wood(d, L, gold, gold_light, gold_dark, k, sp)
        elif element == "fire":
            self._pattern_fire(pat, d, L, gold, gold_light, gold_dark, k, sp)
        elif element == "earth":
            self._pattern_earth(d, L, gold, gold_light, gold_dark, k, sp)
        elif element == "metal":
            self._pattern_metal(pat, d, L, gold, gold_light, gold_dark, sparkle, cloud_fill, cloud_outline, k, sp)
        else:
            self._pattern_water(d, L, gold, gold_light, gold_dark, sparkle, k, sp)
        return Image.alpha_composite(layer, pat)

    @staticmethod
    def _rgba(color: RGBA, alpha: int) -> RGBA:
        return (color[0], color[1], color[2], max(0, min(255, int(alpha))))

    def _pattern_wood(self, d: ImageDraw.ImageDraw, L: Layout, gold: RGBA, gold_light: RGBA, gold_dark: RGBA, k: float, sp: float) -> None:
        """목(木) — 좌우 대나무 줄기와 위·아래 띠의 잎사귀."""
        W, H = self.width, self.height
        for i, x in enumerate((76, 136, 196, W - 196, W - 136, W - 76)):
            xo = x + (5 if i % 2 == 0 else -4)
            w = 15 if i % 3 else 18
            d.rounded_rectangle((xo - w // 2, 0, xo + w // 2, H), radius=w // 2, fill=self._rgba(gold_light, 34 * k))
            d.line([(xo - w // 2 + 3, 0), (xo - w // 2 + 3, H)], fill=self._rgba(gold_light, 50 * k), width=2)
            step = int(150 * sp)
            for y in range(52, H, max(60, step)):
                d.rectangle((xo - w // 2 - 3, y, xo + w // 2 + 3, y + 5), fill=self._rgba(gold_dark, 74 * k))
                d.line((xo - w // 2 + 2, y + 1, xo + w // 2 - 2, y + 1), fill=self._rgba(gold_light, 96 * k), width=2)
        # 잎사귀 군락: 위·아래 띠 + 화면 전체에 옅게 흩어진 잎
        leaves: list[tuple[float, float, float, float, float]] = []
        for base_x, dirn in ((126, 1), (W - 126, -1)):
            for j in range(5):
                leaves.append((base_x + dirn * (40 + j * 26), 50 + j * 34 + (8 if j % 2 else 0), 96 - j * 6, 21, 24 * dirn - j * 15 * dirn))
                leaves.append((base_x - dirn * (18 + j * 20), 96 + j * 32, 80, 18, -34 * dirn + j * 12 * dirn))
        for j in range(10):
            x = 96 + j * (W - 192) / 9
            leaves.append((x, 188 - (j % 3) * 18, 74 * sp, 15, ((j * 37) % 90) - 45))
            leaves.append((x + 26 * math.sin(j * 1.7), H - 58 - (j % 4) * 22, 80 * sp, 16, ((j * 53) % 120) - 60))
        for j in range(12):
            x = 120 + ((j * 173) % max(1, W - 240))
            y = 280 + ((j * 271) % max(1, H - 560))
            leaves.append((x, y, 70, 14, ((j * 61) % 140) - 70))
        for cx_, cy_, ln, wd, an in leaves:
            d.polygon(self._leaf_points(cx_, cy_, ln, wd, an), fill=self._rgba(gold_light, 62 * k))
            ang = math.radians(an)
            dx, dy = math.cos(ang) * ln * 0.36, math.sin(ang) * ln * 0.36
            d.line([(cx_ - dx, cy_ - dy), (cx_ + dx, cy_ + dy)], fill=self._rgba(gold_dark, 52 * k), width=2)

    def _pattern_fire(self, pat: Image.Image, d: ImageDraw.ImageDraw, L: Layout, gold: RGBA, gold_light: RGBA, gold_dark: RGBA, k: float, sp: float) -> None:
        """화(火) — 은은한 전통 창살 격자와 위·아래 띠의 창살 프리즈, 등불."""
        W, H = self.width, self.height
        cell = max(80, int(126 * sp))
        for x in range(0, W + cell, cell):
            d.line([(x, 0), (x, H)], fill=self._rgba(gold, 15 * k), width=3)
        for y in range(0, H + cell, cell):
            d.line([(0, y), (W, y)], fill=self._rgba(gold, 15 * k), width=3)
        s = 17
        for gy, y in enumerate(range(0, H + cell, cell)):
            for gx, x in enumerate(range(0, W + cell, cell)):
                if (gx + gy) % 2 == 0:
                    col = self._rgba(gold, 26 * k)
                    d.rectangle((x - s, y - s, x + s, y + s), outline=col, width=2)
                    d.line([(x - s, y), (x + s, y)], fill=col, width=2)
                    d.line([(x, y - s), (x, y + s)], fill=col, width=2)
        # 위·아래 띠: 연속 사각 창살 프리즈
        def frieze(y0: int) -> None:
            h = 34
            col = self._rgba(gold_light, 54 * k)
            d.line([(0, y0), (W, y0)], fill=self._rgba(gold, 60 * k), width=3)
            d.line([(0, y0 + h), (W, y0 + h)], fill=self._rgba(gold, 60 * k), width=3)
            step = max(44, int(58 * sp))
            for x in range(0, W + step, step):
                d.rectangle((x, y0, x + step - 4, y0 + h), outline=col, width=2)
                d.line([(x + (step - 4) // 2, y0), (x + (step - 4) // 2, y0 + h)], fill=col, width=2)
                d.line([(x, y0 + h // 2), (x + step - 4, y0 + h // 2)], fill=col, width=2)
        frieze(16)
        frieze(H - 50)
        # 등불 — 위쪽 좌우(끈 달린 등불)와 아래쪽 좌우(작은 등불)
        for lx, ly, sc, cord in ((178, 74, 1.0, True), (W - 178, 74, 1.0, True), (146, H - 62, 0.62, False), (W - 146, H - 62, 0.62, False)):
            self._draw_lantern(d, lx, ly, sc, gold, gold_light, gold_dark, k, cord)

    def _draw_lantern(self, d: ImageDraw.ImageDraw, cx: float, cy: float, s: float, gold: RGBA, gold_light: RGBA, gold_dark: RGBA, k: float, cord: bool = True) -> None:
        rw, rh = 27 * s, 33 * s
        if cord:
            d.line([(cx, cy - rh - 46 * s), (cx, cy - rh - 8 * s)], fill=self._rgba(gold_dark, 110 * k), width=max(2, int(3 * s)))
        for i, rr in enumerate((2.2, 1.8, 1.45, 1.15)):
            d.ellipse((cx - rw * rr, cy - rh * rr, cx + rw * rr, cy + rh * rr), fill=self._rgba(gold_light, 12 * k))
        d.rounded_rectangle((cx - rw * 0.45, cy - rh - 7 * s, cx + rw * 0.45, cy - rh + 1 * s), radius=3 * s, fill=self._rgba(gold_dark, 190 * k))
        d.ellipse((cx - rw, cy - rh, cx + rw, cy + rh), fill=self._rgba(gold_light, 78 * k), outline=self._rgba(gold, 190 * k), width=max(2, int(3 * s)))
        for dx in (-0.5, 0.0, 0.5):
            d.arc((cx - rw * 0.92, cy - rh * 0.92, cx + rw * 0.92, cy + rh * 0.92), 270 - 40 * (1 - abs(dx) * 2), 270 + 40 * (1 - abs(dx) * 2), fill=self._rgba(gold_dark, 90 * k), width=max(1, int(2 * s)))
        d.line([(cx - rw * 0.72, cy), (cx + rw * 0.72, cy)], fill=self._rgba(gold_dark, 100 * k), width=max(1, int(2 * s)))
        d.rounded_rectangle((cx - rw * 0.4, cy + rh - 2 * s, cx + rw * 0.4, cy + rh + 6 * s), radius=2 * s, fill=self._rgba(gold_dark, 190 * k))
        for i in range(-2, 3):
            d.line([(cx + i * 3.2 * s, cy + rh + 6 * s), (cx + i * 4.2 * s, cy + rh + 26 * s)], fill=self._rgba(gold, 150 * k), width=max(1, int(2 * s)))

    def _pattern_earth(self, d: ImageDraw.ImageDraw, L: Layout, gold: RGBA, gold_light: RGBA, gold_dark: RGBA, k: float, sp: float) -> None:
        """토(土) — 위·아래 기와지붕 처마 띠와 아래쪽 겹겹의 산수 능선."""
        W, H = self.width, self.height

        def eave(y: int, flip: int) -> None:
            step = max(56, int(90 * sp))
            d.line([(0, y), (W, y)], fill=self._rgba(gold, 70 * k), width=4)
            d.line([(0, y + flip * 9), (W, y + flip * 9)], fill=self._rgba(gold_dark, 72 * k), width=3)
            for x in range(-step // 2, W + step, step):
                box = (x, y - 34, x + step - 12, y + 12) if flip > 0 else (x, y - 12, x + step - 12, y + 34)
                d.arc(box, 180, 360, fill=self._rgba(gold_light, 76 * k), width=4)
                d.arc(box, 0, 180, fill=self._rgba(gold_dark, 54 * k), width=2)
                d.line([(x + 6, y + flip * 4), (x + 6, y + flip * 16)], fill=self._rgba(gold_dark, 50 * k), width=2)

        eave(48, 1)
        eave(H - 48, -1)
        # 산수 능선 — 아래쪽에 겹겹이 이어지는 산등성이
        ridges = [(0.68, 120, 2.6, 38, 0.4, 22), (0.76, 140, 3.4, 34, 1.7, 30), (0.84, 110, 2.9, 30, 3.1, 40), (0.92, 90, 4.1, 26, 0.9, 52)]
        for base_frac, amp, freq, fill_a, phase, line_a in ridges:
            pts: list[tuple[float, float]] = []
            for x in range(-40, W + 60, 24):
                t = x / W * math.pi * 2.0
                y = H * base_frac - amp * (0.5 + 0.5 * math.sin(t * freq + phase)) - amp * 0.22 * math.sin(t * freq * 2.3 + phase * 1.4)
                pts.append((x, y))
            poly = pts + [(W + 60, H + 40), (-40, H + 40)]
            d.polygon(poly, fill=self._rgba(gold_dark, fill_a * k))
            d.line(pts, fill=self._rgba(gold_light, line_a * 2.0 * k), width=4, joint="curve")
            d.line([(px, py + 6) for px, py in pts], fill=self._rgba(gold_dark, line_a * k), width=2)
        # 능선 위 작은 소나무/들풀 표시
        for j in range(16):
            x = 70 + ((j * 197) % max(1, W - 140))
            y = H * 0.86 - 26 * math.sin((x / W) * 2 * math.pi * 2.6 + 0.4)
            d.line([(x, y), (x, y - 14)], fill=self._rgba(gold_dark, 60 * k), width=2)
            d.ellipse((x - 8, y - 26, x + 8, y - 12), outline=self._rgba(gold_dark, 55 * k), width=2)

    def _pattern_metal(self, pat: Image.Image, d: ImageDraw.ImageDraw, L: Layout, gold: RGBA, gold_light: RGBA, gold_dark: RGBA, sparkle: RGBA, cloud_fill: RGBA, cloud_outline: RGBA, k: float, sp: float) -> None:
        """금(金) — 위쪽 가운데 보름달과 구름, 별."""
        W, H = self.width, self.height
        cx, my, mr = L.cx, 150.0, 98.0
        for rr in range(int(mr + 76), int(mr), -8):
            d.ellipse((cx - rr, my - rr, cx + rr, my + rr), fill=(255, 246, 220, int(9 * k)))
        d.ellipse((cx - mr, my - mr, cx + mr, my + mr), fill=(255, 245, 214, int(64 * k)), outline=self._rgba(gold, 128 * k), width=3)
        d.ellipse((cx - mr + 14, my - mr + 14, cx + mr - 14, my + mr - 14), outline=self._rgba(gold_light, 60 * k), width=2)
        for dx, dy, r in ((-34, -18, 17), (22, -28, 11), (30, 26, 20), (-16, 30, 9)):
            d.ellipse((cx + dx - r, my + dy - r, cx + dx + r, my + dy + r), fill=self._rgba(gold, 30 * k))
        # 구름 — 달을 스치는 긴 구름과 화면 곳곳의 작은 구름
        cfill = self._rgba(cloud_fill, 70 * k)
        cout = self._rgba(cloud_outline, 90 * k)
        for gx, gy, gw in ((cx - 210, 118, 190), (cx + 235, 186, 220), (150, H - 120, 150), (W - 170, H - 180, 170), (W * 0.3, H * 0.58, 130), (W * 0.72, H * 0.66, 150)):
            self._draw_cloud(pat, int(gx), int(gy), int(gw * sp), cfill, cout)
        d = ImageDraw.Draw(pat)
        # 별
        stars = []
        for j in range(22):
            x = 60 + ((j * 149) % max(1, W - 120))
            y = 40 + ((j * 97) % 190) if j < 10 else 260 + ((j * 283) % max(1, H - 520))
            r = 5 if j % 3 else 8
            stars.append((x, y, r))
        for sx, sy, sr in stars:
            self._draw_sparkle(d, int(sx), int(sy), sr, self._rgba(gold_light, 170 * k))
            d.ellipse((sx - 1.6, sy - 1.6, sx + 1.6, sy + 1.6), fill=(255, 255, 255, int(190 * k)))

    def _pattern_water(self, d: ImageDraw.ImageDraw, L: Layout, gold: RGBA, gold_light: RGBA, gold_dark: RGBA, sparkle: RGBA, k: float, sp: float) -> None:
        """수(水) — 아래쪽 절반의 물결과 위쪽 밤하늘의 별빛."""
        W, H = self.width, self.height
        waves = [
            (0.60, 15, 300, 30, 3), (0.66, 19, 340, 34, 3), (0.72, 15, 280, 38, 4),
            (0.78, 21, 360, 42, 4), (0.84, 17, 300, 46, 4), (0.90, 21, 340, 52, 5), (0.96, 14, 260, 46, 4),
        ]
        for i, (base_frac, amp, wavelength, alpha, width) in enumerate(waves):
            wl = wavelength * sp
            pts = []
            for x in range(-20, W + 40, 18):
                y = H * base_frac + amp * math.sin((x / wl + i * 0.37) * 2 * math.pi) + amp * 0.35 * math.sin((x / (wl * 0.45) + i * 0.6) * 2 * math.pi)
                pts.append((x, y))
            if base_frac >= 0.82:
                d.line([(px, py + 5) for px, py in pts], fill=self._rgba(gold_dark, alpha * 0.78 * k), width=3, joint="curve")
            d.line(pts, fill=self._rgba(gold_light, alpha * k), width=width, joint="curve")
            if i % 2 == 0:
                for px, py in pts[4::9]:
                    d.arc((px - 10, py - 12, px + 10, py + 2), 200, 340, fill=self._rgba(gold, 90 * k), width=2)
        # 별빛 — 위쪽과 화면 곳곳의 점별·반짝임
        for j in range(30):
            x = 54 + ((j * 163) % max(1, W - 108))
            y = 36 + ((j * 89) % 205) if j < 14 else 260 + ((j * 311) % max(1, H - 520))
            if j % 4 == 0:
                self._draw_sparkle(d, int(x), int(y), 7, self._rgba(sparkle, 185 * k))
            else:
                rr = 1.6 + (j % 3) * 0.9
                d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(255, 252, 238, int(150 * k)))

    def _build_background(self) -> Image.Image:
        W, H = self.width, self.height
        if self.template_path is not None:
            with Image.open(self.template_path) as im:
                bg = cover_resize(im.convert("RGB"), W, H)
            self.logger.info("배경 템플릿 이미지 사용: %s", self.template_path)
            return bg

        # 1) 세로 그라데이션 (붉은 주황 → 아래로 갈수록 연한 살구빛)
        stops = [(float(p), str(c)) for p, c in (self.theme.get("colors.bg_stops", []) or [])]
        if not stops:
            stops = [(0.0, "#C8431F"), (0.55, "#E67547"), (1.0, "#F8C7A5")]
        pos = np.array([p for p, _ in stops], dtype=np.float32)
        cols = np.array([hex_rgba(c)[:3] for _, c in stops], dtype=np.float32)
        ys = np.linspace(0.0, 1.0, H, dtype=np.float32)
        column = np.stack([np.interp(ys, pos, cols[:, ch]) for ch in range(3)], axis=1).astype(np.uint8)
        arr = np.repeat(column[:, None, :], W, axis=1)
        bg = Image.fromarray(arr, "RGB").convert("RGBA")

        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        gold = hex_rgba(self.theme.color("gold", "#F4C869"))
        gold_light = hex_rgba(self.theme.color("gold_light", "#FFE9B4"))
        gold_dark = hex_rgba(self.theme.color("gold_dark", "#A56E26"))
        L = self.layout
        cx = L.cx

        # 2) 오행 5종 배경 무늬(목=대나무·화=창살과 등불·토=기와지붕과 산수·금=보름달과 구름·수=물결과 별빛)
        #    + 천간 음양 변주(양간=환한 톤·음간=깊고 묵직한 톤) — 테마 색·무늬가 날짜별로 실제로 달라진다.
        bg = Image.alpha_composite(bg, self._build_element_pattern_layer())

        # 3) 금색 전통 테두리 + 모서리 격자 문양
        fx0, fy0, fx1, fy1 = L.frame
        frame_col = hex_rgba(self.theme.color("frame", "#F2C369"))
        d.rounded_rectangle((fx0 + 3, fy0 + 4, fx1 + 3, fy1 + 4), radius=6, outline=(90, 28, 12, 110), width=6)
        d.rounded_rectangle((fx0, fy0, fx1, fy1), radius=5, outline=frame_col, width=5)
        d.rounded_rectangle((fx0 + 10, fy0 + 10, fx1 - 10, fy1 - 10), radius=4, outline=(255, 226, 160, 170), width=2)
        csize = 46
        for x, sx in ((fx0, 1), (fx1, -1)):
            for y, sy in ((fy0, 1), (fy1, -1)):
                self._draw_corner_lattice(d, x, y, sx, sy, csize, frame_col, 3)

        # 4) 상단 양쪽 매듭/술 장식
        span = fx1 - fx0
        self._draw_tassel(d, fx0 + int(span * 0.072), fy0, gold, gold_light, gold_dark)
        self._draw_tassel(d, fx1 - int(span * 0.072), fy0, gold, gold_light, gold_dark)

        # 5) 반짝임(✦) 장식
        sparkle_col = hex_rgba(self.theme.color("sparkle", "#FFE6A8"))
        for sx, sy, sr in (
            (150, 78, 11), (238, 58, 7), (356, 48, 5), (664, 62, 8), (742, 84, 12),
            (112, 200, 8), (792, 186, 9), (628, 44, 6), (176, 128, 5), (728, 132, 5),
            (64, 420, 6), (820, 380, 6), (40, 860, 5), (1000 if fx1 > 1000 else 838, 720, 5),
        ):
            if fx0 + 14 < sx < fx1 - 14 and fy0 + 14 < sy < fy1 - 14:
                self._draw_sparkle(d, sx, sy, sr, sparkle_col)

        # 6) 구름 장식
        cloud_fill = hex_rgba(self.theme.color("cloud_fill", "#FFE9CC"), 225)
        cloud_outline = hex_rgba(self.theme.color("cloud_outline", "#F4C869"))
        self._draw_cloud(overlay, int(cx * 0.25), 172, 100, cloud_fill, cloud_outline)
        self._draw_cloud(overlay, int(cx * 1.72), 222, 116, cloud_fill, cloud_outline)
        self._draw_cloud(overlay, fx0 + 58, 268, 78, cloud_fill, cloud_outline)

        bg = Image.alpha_composite(bg, overlay)
        return bg.convert("RGB")

    @staticmethod
    def _draw_corner_lattice(d: ImageDraw.ImageDraw, x: int, y: int, sx: int, sy: int, size: int, color: RGBA, width: int) -> None:
        def X(u: float) -> float:
            return x + sx * u

        def Y(v: float) -> float:
            return y + sy * v

        s = size
        # 바깥 사각형 + 내부 격자/번개 문양 (전통 창살 느낌)
        d.rectangle((min(X(0), X(s)), min(Y(0), Y(s)), max(X(0), X(s)), max(Y(0), Y(s))), outline=color, width=width)
        d.line([(X(0.36 * s), Y(0)), (X(0.36 * s), Y(s))], fill=color, width=width)
        d.line([(X(0), Y(0.36 * s)), (X(s), Y(0.36 * s))], fill=color, width=width)
        d.line([(X(0.68 * s), Y(0.36 * s)), (X(0.68 * s), Y(s))], fill=color, width=width)
        d.line([(X(0.36 * s), Y(0.68 * s)), (X(s), Y(0.68 * s))], fill=color, width=width)
        # 짧은 연장선
        d.line([(X(s), Y(0.18 * s)), (X(1.55 * s), Y(0.18 * s))], fill=color, width=width)
        d.line([(X(0.18 * s), Y(s)), (X(0.18 * s), Y(1.55 * s))], fill=color, width=width)

    @staticmethod
    def _draw_sparkle(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int, color: RGBA) -> None:
        pts = []
        for i in range(8):
            ang = math.radians(i * 45 - 90)
            rad = r if i % 2 == 0 else r * 0.26
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        d.polygon(pts, fill=color)

    def _draw_tassel(self, d: ImageDraw.ImageDraw, cx: int, top_y: int, gold: RGBA, light: RGBA, dark: RGBA) -> None:
        # 위에서 내려오는 끈
        d.line([(cx, top_y), (cx, top_y + 24)], fill=dark, width=5)
        d.line([(cx, top_y), (cx, top_y + 24)], fill=gold, width=3)
        # 매듭(사각 고리 4개 + 가운데 마름모)
        ky = top_y + 42
        for dx, dy in ((0, -10), (0, 10), (-10, 0), (10, 0)):
            box = (cx + dx - 7, ky + dy - 7, cx + dx + 7, ky + dy + 7)
            d.ellipse(box, outline=dark, width=5)
            d.ellipse(box, outline=gold, width=3)
        d.polygon([(cx, ky - 8), (cx + 8, ky), (cx, ky + 8), (cx - 8, ky)], fill=gold, outline=dark)
        # 술 상단 캡
        d.rounded_rectangle((cx - 9, ky + 20, cx + 9, ky + 30), radius=4, fill=gold, outline=dark, width=2)
        d.ellipse((cx - 6, ky + 28, cx + 6, ky + 38), fill=gold, outline=dark, width=2)
        # 술 털
        for i in range(-3, 4):
            x_top = cx + i * 3.2
            x_bot = cx + i * 4.2
            d.line([(x_top, ky + 37), (x_bot, ky + 84)], fill=dark, width=4)
            d.line([(x_top, ky + 37), (x_bot, ky + 84)], fill=light if i % 2 == 0 else gold, width=2)
        # 반짝임
        self._draw_sparkle(d, cx - 24, ky - 4, 5, light)

    def _draw_cloud(self, target: Image.Image, cx: int, cy: int, w: int, fill: RGBA, outline: RGBA) -> None:
        h = max(24, int(w * 0.62))
        mask = Image.new("L", (w, h), 0)
        md = ImageDraw.Draw(mask)
        md.rounded_rectangle((int(w * 0.06), int(h * 0.52), int(w * 0.94), int(h * 0.88)), radius=int(h * 0.18), fill=255)
        md.ellipse((int(w * 0.10), int(h * 0.28), int(w * 0.48), int(h * 0.86)), fill=255)
        md.ellipse((int(w * 0.30), int(h * 0.06), int(w * 0.72), int(h * 0.80)), fill=255)
        md.ellipse((int(w * 0.54), int(h * 0.26), int(w * 0.90), int(h * 0.84)), fill=255)
        ol = 3
        dil = mask.filter(ImageFilter.MaxFilter(2 * ol + 1))
        ring = ImageChops.subtract(dil, mask)
        x0, y0 = cx - w // 2, cy - h // 2
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        layer.paste(Image.new("RGBA", (w, h), outline), (0, 0), ring)
        layer.paste(Image.new("RGBA", (w, h), fill), (0, 0), mask)
        ld = ImageDraw.Draw(layer)
        # 구름 소용돌이 선
        ld.arc((int(w * 0.36), int(h * 0.22), int(w * 0.70), int(h * 0.62)), 170, 380, fill=outline, width=3)
        ld.arc((int(w * 0.48), int(h * 0.34), int(w * 0.66), int(h * 0.56)), 200, 420, fill=outline, width=2)
        target.alpha_composite(layer, (x0, y0))

    # ---- 헤더/푸터 --------------------------------------------------------- #
    def _fmt_content(self, key: str, default: str = "") -> str:
        """content[key] 템플릿을 오늘 날짜·일진·오행·바이브 값으로 포맷한다."""
        template = str(self.content.get(key, default) or default)
        try:
            return template.format(**self._fmt_fields)
        except (KeyError, IndexError, ValueError):
            return template

    def _badge_text(self) -> str:
        date_label = self.day.date_label
        if self.show_ganji_in_canvas:
            fmt = str(self.content.get("date_badge_format", "• {date_label} · {ganji_label} •"))
            if "{ganji_label}" not in fmt and "{vibe}" not in fmt:
                # 예전 사용자 테마 형식('• {date_label} •')에도 일진을 덧붙인다
                fmt = fmt.replace("{date_label}", "{date_label} · {ganji_label}")
            return fmt.format(**self._fmt_fields)
        fmt = str(self.content.get("date_badge_format_plain", "• {date_label} •"))
        return fmt.format(date_label=date_label)

    def _draw_badge(self, canvas: Image.Image, d: ImageDraw.ImageDraw, cy: int, height: int = 54, font_size: int = 31) -> tuple[int, int, int, int]:
        text = self._badge_text()
        L = self.layout
        max_w = max(240, (L.content_right - L.content_left) - 4)
        size = font_size
        # 배지 밖으로 글자가 넘치지 않게 글자 크기를 자동으로 줄인다
        while size > 14 and self.fonts.text_width(text, size, bold=True) + 84 > max_w:
            size -= 1
        font_size = size
        tw = self.fonts.text_width(text, font_size, bold=True)
        w = int(round(tw + 84))
        h = height
        x0 = int(round(self.layout.cx - w / 2))
        y0 = int(round(cy - h / 2))
        c1 = self.theme.color("badge_fill", "#6B2440")
        c2 = self.theme.color("badge_fill_dark", "#43142A")
        border = hex_rgba(self.theme.color("badge_border", "#F4C869"))
        # 그림자
        sh = Image.new("RGBA", (w + 24, h + 24), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((12, 16, 12 + w, 16 + h), radius=h // 2, fill=(60, 14, 8, 110))
        sh = sh.filter(ImageFilter.GaussianBlur(5))
        canvas.alpha_composite(sh, (x0 - 12, y0 - 12))
        # 그라데이션 배지
        badge = _rounded_gradient(w, h, h // 2, c1, c2)
        canvas.alpha_composite(badge, (x0, y0))
        # 금테 + 양끝 장식
        d.rounded_rectangle((x0, y0, x0 + w - 1, y0 + h - 1), radius=h // 2, outline=border, width=3)
        d.rounded_rectangle((x0 + 5, y0 + 5, x0 + w - 6, y0 + h - 6), radius=h // 2, outline=(255, 226, 160, 120), width=1)
        for dx in (x0 + 26, x0 + w - 26):
            d.polygon([(dx, cy - 6), (dx + 5, cy), (dx, cy + 6), (dx - 5, cy)], fill=border)
        self.fonts.draw(d, (self.layout.cx, cy - 1), text, font_size, hex_rgba(self.theme.color("badge_text", "#FFE7AB")), bold=True, anchor="mm")
        return (x0, y0, x0 + w, y0 + h)

    def _draw_title(self, d: ImageDraw.ImageDraw, cx: float, top_y: float, text: str, size: int, anchor: str = "mt") -> None:
        fonts = self.fonts
        font = fonts.font(size, bold=True)
        sw = max(1, fonts.stroke(size, bold=True))
        fill = hex_rgba(self.theme.color("title_fill", "#1E2C60"))
        outline = hex_rgba(self.theme.color("title_outline", "#FFD98F"))
        edge = hex_rgba(self.theme.color("title_outline_edge", "#B9782A"))
        shadow = hex_rgba(self.theme.color("title_shadow", "#4A1D0E"), 150)
        off_out = max(8, int(round(size * 0.16)))
        off_in = max(5, int(round(size * 0.115)))
        # 1) 그림자
        d.text((cx + max(3, size // 16), top_y + max(4, size // 12)), text, font=font, fill=shadow, anchor=anchor, stroke_width=sw + off_out, stroke_fill=shadow)
        # 2) 바깥 진한 금색 테두리
        d.text((cx, top_y), text, font=font, fill=edge, anchor=anchor, stroke_width=sw + off_out, stroke_fill=edge)
        # 3) 밝은 금색 테두리
        d.text((cx, top_y), text, font=font, fill=outline, anchor=anchor, stroke_width=sw + off_in, stroke_fill=outline)
        # 4) 남색 본문
        d.text((cx, top_y), text, font=font, fill=fill, anchor=anchor, stroke_width=sw, stroke_fill=fill)

    def _draw_header(self, canvas: Image.Image, d: ImageDraw.ImageDraw) -> None:
        L = self.layout
        self._draw_badge(canvas, d, L.badge_y + L.badge_h // 2, height=L.badge_h, font_size=31)
        title = str(self.content.get("title", "오늘의 띠별 운세"))
        self._draw_title(d, L.cx, L.title_top, title, L.title_size, anchor="mt")

    def _draw_cta_banner(self, canvas: Image.Image, d: ImageDraw.ImageDraw, top: int, height: int, left: int, right: int, text: str, emphasis: str = "", font_size: int = 29, pouch: bool = True) -> None:
        """정지 상태 CTA 배너(아웃트로 중앙 배너 등). 하단 고정 배너는 _cta_banner_overlay()가 애니메이션으로 그린다."""
        w = right - left
        c1 = self.theme.color("cta_fill_left", "#C4241B")
        c2 = self.theme.color("cta_fill_right", "#E43B2B")
        border = hex_rgba(self.theme.color("cta_border", "#FFD98F"))
        # 그림자
        sh = Image.new("RGBA", (w + 24, height + 24), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((12, 16, 12 + w, 16 + height), radius=16, fill=(70, 18, 8, 110))
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)), (left - 12, top - 12))
        banner = _rounded_gradient(w, height, 16, c1, c2, horizontal=True)
        canvas.alpha_composite(banner, (left, top))
        d.rounded_rectangle((left, top, left + w - 1, top + height - 1), radius=16, outline=border, width=3)
        d.rounded_rectangle((left + 5, top + 5, left + w - 6, top + height - 6), radius=12, outline=(255, 226, 160, 110), width=1)

        cy = top + height / 2
        text_cx = self.layout.cx - (28 if pouch else 0)
        base_col = hex_rgba(self.theme.color("cta_text", "#FFFFFF"))
        emph_col = hex_rgba(self.theme.color("cta_text_emphasis", "#FFE08A"))
        segments: list[tuple[str, RGBA]] = []
        if emphasis and emphasis in text:
            before, _, after = text.partition(emphasis)
            if before:
                segments.append((before, base_col))
            segments.append((emphasis, emph_col))
            if after:
                segments.append((after, base_col))
        else:
            segments = [(text, base_col)]
        # 폭에 맞게 글자 크기 미세 조정
        size = font_size
        def total_w(sz: int) -> float:
            return sum(self.fonts.text_width(seg, sz, bold=True) for seg, _ in segments)
        avail = w - (110 if pouch else 40)
        while size > 18 and total_w(size) > avail:
            size -= 1
        x = text_cx - total_w(size) / 2
        for seg, col in segments:
            self.fonts.draw(d, (x, cy), seg, size, col, bold=True, anchor="lm")
            x += self.fonts.text_width(seg, size, bold=True)

        if pouch:
            self._draw_pouch(canvas, d, right - 46, int(cy))

    def _draw_pouch(self, canvas: Image.Image, d: ImageDraw.ImageDraw, cx: int, cy: int, scale: float = 1.0) -> None:
        s = float(scale)
        fill = hex_rgba(self.theme.color("pouch_fill", "#D8352A"))
        dark = hex_rgba(self.theme.color("pouch_dark", "#9E1F18"))
        gold = hex_rgba(self.theme.color("gold", "#F4C869"))
        light = hex_rgba(self.theme.color("gold_light", "#FFE9B4"))
        lw2 = max(1, int(round(2 * s)))
        lw4 = max(1, int(round(4 * s)))
        # 주머니 본체
        d.ellipse((cx - 23 * s, cy - 12 * s, cx + 23 * s, cy + 28 * s), fill=fill, outline=dark, width=lw2)
        d.ellipse((cx - 15 * s, cy - 2 * s, cx + 2 * s, cy + 20 * s), fill=(238, 92, 74, 255))
        # 목 부분
        d.polygon([(cx - 14 * s, cy - 2 * s), (cx - 11 * s, cy - 22 * s), (cx + 11 * s, cy - 22 * s), (cx + 14 * s, cy - 2 * s)], fill=fill, outline=dark)
        d.rectangle((cx - 13 * s, cy - 22 * s, cx + 13 * s, cy - 15 * s), fill=dark)
        # 금색 끈
        d.line([(cx - 15 * s, cy - 8 * s), (cx + 15 * s, cy - 8 * s)], fill=gold, width=lw4)
        d.line([(cx - 15 * s, cy - 8 * s), (cx + 15 * s, cy - 8 * s)], fill=light, width=max(1, int(round(s))))
        # 복(福) 글자
        self.fonts.draw(d, (cx, cy + 8 * s), "福", max(8, int(round(22 * s))), light, bold=True, anchor="mm")
        # 작은 하트
        self._draw_heart(d, cx + 26 * s, cy - 20 * s, 7 * s, (255, 150, 170, 255))
    @staticmethod
    def _draw_heart(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float, color: RGBA) -> None:
        d.ellipse((cx - r, cy - r * 0.7, cx, cy + r * 0.3), fill=color)
        d.ellipse((cx, cy - r * 0.7, cx + r, cy + r * 0.3), fill=color)
        d.polygon([(cx - r * 0.95, cy - r * 0.05), (cx + r * 0.95, cy - r * 0.05), (cx, cy + r * 1.15)], fill=color)

    # ---- 하단 참여 유도 배너(애니메이션) --------------------------------- #
    # 영상 내내 하단에 고정으로 깔리며 ① 맥박(밝기·금테·광채) ② 대각선 빛 스윕
    # ③ 왼쪽 ‘톡! 톡!’ 두 번 누르는 손가락+하트 버튼+파동 링 ④ 오른쪽 복주머니 까닥 모션이
    # 모두 t(초)만의 함수로 결정된다. 웹 스튜디오 docs/index.html Canvas와 같은 수식·계수.
    _CTA_PULSE_SEC = 1.3            # 맥박·톡톡 2박자 주기(초)
    _CTA_SHIMMER_PERIOD_SEC = 2.6    # 빛 스윕 주기(초)
    _CTA_SHIMMER_DUR_SEC = 1.2       # 빛 스윕이 배너를 가로지르는 시간(초)
    _CTA_BEATS = ((0.10, 0.24), (0.40, 0.54))  # 톡! 톡! 두 번 누르는 구간(주기 비율 0~1)
    _CTA_RING_START = (0.10, 0.40)   # 파동 링이 퍼지기 시작하는 주기 비율
    _CTA_RING_DUR = 0.42             # 파동 링이 퍼져 사라지는 시간(주기 비율)
    _CTA_SHIMMER_BAND = 74.0         # 빛 스윕 넓은 띠의 반폭(px)
    _CTA_SHIMMER_STREAK = 26.0       # 빛 스윕 밝은 줄기의 반폭(px)
    _CTA_SHIMMER_OFFSET = 26.0       # 줄기가 띠보다 앞서가는 거리(px)
    _CTA_SHEAR = 0.6                 # 빛 스윕 대각선 기울기
    _CTA_GLOW_PAD = 26               # 글로우·손가락이 배너 밖으로 나가는 여백(px)
    _CTA_LEVELS = 8                  # 맥박 단계(글로우·문구 색 프리셋 개수)
    _CTA_PREVIEW_T = 5.4             # preview.png 정지 컷에 쓸 애니메이션 시각(초)
    _CTA_GADGET_SS = 2.0             # 손가락·하트 버튼 2배 슈퍼샘플링

    @classmethod
    def cta_anim_state(cls, t: float) -> dict:
        """시각 t(초) → 배너 애니메이션 상태(맥박·눌림·파동 링·스윕·복주머니 기울기)."""
        period = cls._CTA_PULSE_SEC
        b = (float(t) % period) / period
        pulse = 0.5 - 0.5 * math.cos(2.0 * math.pi * b)
        press = 0.0
        for b0, b1 in cls._CTA_BEATS:
            if b0 <= b < b1:
                press = math.sin(math.pi * (b - b0) / (b1 - b0))
                break
        rings: list[tuple[float, float, float]] = []
        for b0 in cls._CTA_RING_START:
            rp = (b - b0) / cls._CTA_RING_DUR
            if b >= b0 and rp < 1.0:
                rings.append((rp, (1.0 - rp) * 0.95, max(1.0, 4.5 - 3.5 * rp)))
        sc = float(t) % cls._CTA_SHIMMER_PERIOD_SEC
        sweep = (sc / cls._CTA_SHIMMER_DUR_SEC) if sc < cls._CTA_SHIMMER_DUR_SEC else None
        wobble = 12.0 * math.sin(2.0 * math.pi * b)
        return {"b": b, "pulse": pulse, "press": press, "rings": rings, "sweep": sweep, "wobble": wobble}

    def _cta_anim_assets(self, w: int, h: int, text: str, emphasis: str, font_size: int) -> dict:
        """하단 배너 애니메이션에 필요한 정적 자산(마스크·그라데이션·문구·글로우·복주머니)을 캐시한다."""
        cache = self.__dict__.setdefault("_cta_asset_cache", {})
        key = (int(w), int(h), text, emphasis, int(font_size))
        if key in cache:
            return cache[key]
        radius = min(16, h // 2)
        pad = self._CTA_GLOW_PAD
        s = h / 78.0
        text_left = int(round(96 * s))
        text_right = int(round(92 * s))
        # 몸통: 좌→우 빨강 그라데이션(float32 원본 — 프레임마다 밝기·스윕만 입힌다)
        c1 = np.array(hex_rgba(self.theme.color("cta_fill_left", "#C4241B"))[:3], dtype=np.float32)
        c2 = np.array(hex_rgba(self.theme.color("cta_fill_right", "#E43B2B"))[:3], dtype=np.float32)
        tx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :, None]
        base_rgb = np.repeat(c1[None, None, :] * (1 - tx) + c2[None, None, :] * tx, h, axis=0).astype(np.float32)
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
        # 빛 스윕 좌표: x + shear*(y-cy) 가 같은 대각선 띠. 웹 Canvas도 같은 방향 그라데이션
        xs = np.arange(w, dtype=np.float32)[None, :]
        ys = (np.arange(h, dtype=np.float32) - (h - 1) / 2.0)[:, None]
        coords = (xs + self._CTA_SHEAR * ys).astype(np.float32)
        # 바깥 금빛 글로우(맥박 단계별)
        glow = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.rounded_rectangle((pad - 1, pad - 1, pad + w, pad + h), radius=radius + 2, outline=(255, 214, 120, 235), width=6)
        gd.rounded_rectangle((pad + 2, pad + 2, pad + w - 3, pad + h - 3), radius=radius, fill=(255, 206, 110, 140))
        glow = glow.filter(ImageFilter.GaussianBlur(9))
        glow_alpha = glow.getchannel("A")
        glow_levels = []
        for lvl in range(self._CTA_LEVELS + 1):
            k = lvl / self._CTA_LEVELS
            g = glow.copy()
            g.putalpha(glow_alpha.point(lambda v, sc=0.20 + 0.80 * k: int(v * sc)))
            glow_levels.append(g)
        text_layers, fitted = self._build_cta_text_layers(w, h, text, emphasis, font_size, text_left, text_right)
        pouch = self._build_pouch_sprite(96)
        assets = {
            "radius": radius, "gscale": s, "mask": mask, "base_rgb": base_rgb, "coords": coords,
            "glow_levels": glow_levels, "text_layers": text_layers, "text_size": fitted,
            "pouch": pouch, "pouch_off": 46,
        }
        cache[key] = assets
        return assets

    def _build_cta_text_layers(self, w: int, h: int, text: str, emphasis: str, font_size: int, text_left: int, text_right: int) -> tuple[list[Image.Image], int]:
        """배너 문구를 맥박 단계별(강조 금색 밝기 변화) RGBA 레이어로 미리 렌더링한다."""
        base_col = hex_rgba(self.theme.color("cta_text", "#FFFFFF"))
        emph_col = hex_rgba(self.theme.color("cta_text_emphasis", "#FFE08A"))
        bright = (255, 249, 224)
        segments: list[tuple[str, str]] = []
        if emphasis and emphasis in text:
            before, _, after = text.partition(emphasis)
            if before:
                segments.append((before, "base"))
            segments.append((emphasis, "emph"))
            if after:
                segments.append((after, "base"))
        else:
            segments = [(text, "base")]

        def total_w(sz: int) -> float:
            return sum(self.fonts.text_width(seg, sz, bold=True) for seg, _ in segments)

        avail = w - text_left - text_right
        size = int(font_size)
        while size > 16 and total_w(size) > avail:
            size -= 1
        cx = (text_left + (w - text_right)) / 2.0
        cy = h / 2.0
        x0 = cx - total_w(size) / 2.0
        layers: list[Image.Image] = []
        for lvl in range(self._CTA_LEVELS + 1):
            k = lvl / self._CTA_LEVELS
            ec = tuple(int(round(emph_col[i] + (bright[i] - emph_col[i]) * 0.75 * k)) for i in range(3)) + (255,)
            img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            # 1) 진한 그림자 — 밝은 빛 스윕이 지나가도 글씨가 선명하게
            x = x0
            for seg, _kind in segments:
                self.fonts.draw(d, (x + 1, cy + 2), seg, size, (84, 14, 8, 210), bold=True, anchor="lm")
                x += self.fonts.text_width(seg, size, bold=True)
            # 2) 본체(흰색 + 강조 금색)
            x = x0
            for seg, kind in segments:
                self.fonts.draw(d, (x, cy), seg, size, ec if kind == "emph" else base_col, bold=True, anchor="lm")
                x += self.fonts.text_width(seg, size, bold=True)
            layers.append(img)
        return layers, size

    def _build_pouch_sprite(self, size: int = 96) -> Image.Image:
        big = size * 2
        img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
        self._draw_pouch(img, ImageDraw.Draw(img), big // 2, big // 2, scale=2.0)
        return img.resize((size, size), Image.LANCZOS)

    def _draw_cta_tap_gadget(self, target: Image.Image, cx: int, cy: int, s: float, st: dict) -> None:
        """왼쪽 ‘톡! 톡!’ 손가락 + 하트 버튼 + 파동 링 (2배 슈퍼샘플 뒤 축소)."""
        ss = self._CTA_GADGET_SS
        u = s * ss
        gw, gh = int(round(100 * u)), int(round(96 * u))
        img = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        ox, oy = gw / 2.0, gh / 2.0
        press = float(st["press"])
        cream = (255, 250, 238, 255)
        edge = hex_rgba(self.theme.color("gold_dark", "#A56E26"))
        gold = hex_rgba(self.theme.color("cta_border", "#FFD98F"))
        ring_col = hex_rgba(self.theme.color("gold_light", "#FFE9B4"))
        lw = max(2, int(round(2.0 * u)))
        # 1) 파동 링 — 톡! 톡! 누를 때마다 퍼져 나간다
        for rp, alpha, width in st["rings"]:
            r = (12.0 + 28.0 * rp) * u
            d.ellipse((ox - r, oy + 6 * u - r, ox + r, oy + 6 * u + r), outline=ring_col[:3] + (int(255 * alpha),), width=max(1, int(round(width * u))))
        # 2) 하트(좋아요) 버튼 — 누르면 하트가 톡톡 커진다
        by = oy + 13 * u
        br = 18 * u
        d.ellipse((ox - br, by - br, ox + br, by + br), fill=(255, 248, 232, 255), outline=gold, width=max(2, int(round(2.6 * u))))
        d.ellipse((ox - br * 0.78, by - br * 0.78, ox + br * 0.78, by + br * 0.78), outline=(244, 200, 105, 150), width=max(1, int(round(1.0 * u))))
        # 누를 때 버튼 옆으로 톡! 튀는 짧은 빛살
        if press > 0.05:
            ba = int(255 * min(1.0, press * 1.25))
            for ang_deg in (-150.0, -30.0, 150.0, 30.0):
                ang = math.radians(ang_deg)
                r0, r1 = br * 1.28, br * 1.62
                d.line((ox + math.cos(ang) * r0, by + math.sin(ang) * r0, ox + math.cos(ang) * r1, by + math.sin(ang) * r1),
                       fill=ring_col[:3] + (ba,), width=max(2, int(round(2.4 * u))))
        self._draw_heart(d, ox, by, 10.0 * u * (1.0 + 0.24 * press), (224, 54, 42, 255))
        # 3) 손가락 — 위에서 아래로 톡! 톡!
        tip_y = oy + (-8.0 + 10.0 * press) * u
        # 엄지(뒤) → 검지 → 손등(앞) 순서로 겹쳐 손처럼 보이게
        d.ellipse((ox + 8 * u, tip_y - 30 * u, ox + 21 * u, tip_y - 15 * u), fill=cream, outline=edge, width=lw)
        d.rounded_rectangle((ox - 6.5 * u, tip_y - 26 * u, ox + 6.5 * u, tip_y), radius=int(round(6.5 * u)), fill=cream, outline=edge, width=lw)
        d.rounded_rectangle((ox - 15 * u, tip_y - 34 * u, ox + 11 * u, tip_y - 19 * u), radius=int(round(8 * u)), fill=cream, outline=edge, width=lw)
        small = img.resize((int(round(gw / ss)), int(round(gh / ss))), Image.LANCZOS)
        target.alpha_composite(small, (int(round(cx - small.width / 2.0)), int(round(cy - small.height / 2.0))))

    def _cta_banner_overlay(self, t: float) -> tuple[Image.Image, tuple[int, int]]:
        """시각 t의 하단 CTA 배너 레이어(RGBA, 글로우 포함)와 붙일 좌표(좌상단)."""
        L = self.layout
        text, emphasis, _ = self._footer_texts()
        w, h = L.cta_right - L.cta_left, L.cta_h
        a = self._cta_anim_assets(w, h, text, emphasis, 38)
        st = self.cta_anim_state(t)
        pad = self._CTA_GLOW_PAD
        lvl = max(0, min(self._CTA_LEVELS, int(round(st["pulse"] * self._CTA_LEVELS))))
        overlay = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
        # 1) 바깥 금빛 글로우
        overlay.alpha_composite(a["glow_levels"][lvl], (0, 0))
        # 2) 몸통 — 맥박 밝기 + 대각선 빛 스윕
        lit = a["base_rgb"] * (1.0 + 0.16 * st["pulse"])
        sweep = st["sweep"]
        if sweep is not None:
            u = float(sweep)
            env = smoothstep(min(1.0, u / 0.10)) * smoothstep(min(1.0, (1.0 - u) / 0.10))
            bw = self._CTA_SHIMMER_BAND
            s_pos = -bw + u * (w + 2.0 * bw)
            stops = [0.0, 0.25, 0.5, 0.75, 1.0]
            prof = [1.0, 0.879, 0.5625, 0.191, 0.0]
            q1 = np.clip(np.abs(a["coords"] - s_pos) / bw, 0.0, 1.0)
            band = np.interp(q1.ravel(), stops, prof).reshape(q1.shape)
            sb = self._CTA_SHIMMER_STREAK
            q2 = np.clip(np.abs(a["coords"] - s_pos - self._CTA_SHIMMER_OFFSET) / sb, 0.0, 1.0)
            streak = np.interp(q2.ravel(), stops, prof).reshape(q2.shape)
            inten = (np.clip((0.62 * band + 0.42 * streak) * env, 0.0, 1.0) * 0.62)[..., None].astype(np.float32)
            sh_col = np.array([255, 247, 218], dtype=np.float32)
            lit = lit * (1.0 - inten) + sh_col * inten
        body = Image.fromarray(np.clip(lit, 0.0, 255.0).astype(np.uint8), "RGB").convert("RGBA")
        body.putalpha(a["mask"])
        overlay.alpha_composite(body, (pad, pad))
        # 3) 금테 — 맥박에 따라 두께·광채가 커진다
        k = st["pulse"]
        bcol = hex_rgba(self.theme.color("cta_border", "#FFD98F"))
        lcol = hex_rgba(self.theme.color("gold_light", "#FFE9B4"))
        mix = tuple(int(round(bcol[i] + (lcol[i] - bcol[i]) * (0.65 * k))) for i in range(3)) + (255,)
        bwid = 3 + int(round(1.2 * k))
        edge = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ed = ImageDraw.Draw(edge)
        ed.rounded_rectangle((0, 0, w - 1, h - 1), radius=a["radius"], outline=mix, width=bwid)
        ed.rounded_rectangle((5, 5, w - 6, h - 6), radius=max(2, a["radius"] - 4), outline=(255, 236, 186, int(70 + 150 * k)), width=1)
        overlay.alpha_composite(edge, (pad, pad))
        # 4) 문구(흰색 + 금색 강조)
        overlay.alpha_composite(a["text_layers"][lvl], (pad, pad))
        # 5) 왼쪽 톡! 톡! 손가락 + 하트 버튼, 오른쪽 까닥까닥 복주머니
        self._draw_cta_tap_gadget(overlay, pad + int(round(50 * a["gscale"])), pad + h // 2, a["gscale"], st)
        pouch = a["pouch"]
        rot = pouch.rotate(-st["wobble"], resample=Image.BICUBIC, center=(pouch.width // 2, pouch.height // 2))
        overlay.alpha_composite(rot, (pad + w - a["pouch_off"] - pouch.width // 2, pad + h // 2 - pouch.height // 2))
        return overlay, (L.cta_left - pad, L.cta_top - pad)

    def _paste_cta_banner(self, frame: Image.Image, t: float) -> Image.Image:
        """RGB 프레임 위에 시각 t의 하단 CTA 배너를 합성해 돌려준다."""
        overlay, pos = self._cta_banner_overlay(t)
        frame.paste(overlay, pos, overlay)
        return frame
    def _footer_texts(self) -> tuple[str, str, str]:
        cta_text = str(self.content.get("cta_text", "내 띠 찾으면 두 번 톡톡! 복 받아 가세요 ♥"))
        emphasis = str(self.content.get("cta_emphasis", ""))
        notice = str(self.content.get("notice_text", "오늘과 내 띠의 전통 풀이 · 출생년도는 입춘 이후 기준"))
        return cta_text, emphasis, notice

    def _draw_footer(self, canvas: Image.Image, d: ImageDraw.ImageDraw) -> None:
        L = self.layout
        cta_text, emphasis, notice = self._footer_texts()
        self._draw_cta_banner(canvas, d, L.cta_top, L.cta_h, L.cta_left, L.cta_right, cta_text, emphasis, font_size=30, pouch=True)
        self._draw_notice(canvas, d, notice)

    # ---- 상성 아이콘 범례 ------------------------------------------------- #
    # (표정 종류, 테마 색 키, 기본색, 설명 키) — 카드 오른쪽 입체 알약 배지의 전통 상성 의미
    _LEGEND_GROUPS = (
        ("good", "icon_good", "#2E8B57", "legend_good"),
        ("neutral", "icon_neutral", "#D98A00", "legend_neutral"),
        ("caution", "icon_caution", "#C62828", "legend_caution"),
    )

    # 범례 알약 크기(레이아웃 계산과 그리기가 같은 값을 쓰도록 상수로 둔다)
    _LEGEND_PILL_H = 44
    _LEGEND_ICON_SIZE = 30
    _LEGEND_TEXT_SIZE = 21

    def _legend_groups(self) -> tuple[tuple[str, str, str, str], ...]:
        return tuple((kind, color_key, default_hex, str(self.content.get(desc_key, ""))) for kind, color_key, default_hex, desc_key in self._LEGEND_GROUPS)

    def _draw_legend(self, canvas: Image.Image) -> None:
        """12띠 카드와 붉은 배너 사이에 표정+쉬운 단어 의미를 큰 고정 범례로 그린다."""
        if not self.show_status_icon:
            return
        L = self.layout
        icon_size = self._LEGEND_ICON_SIZE
        text_size = self._LEGEND_TEXT_SIZE
        gap_icon = 6
        gap_group = 20
        pad_x = 22
        pill_h = self._LEGEND_PILL_H
        groups = self._legend_groups()

        parts: list[tuple[str, RGBA, str, float, float]] = []
        total = 0.0
        for kind, color_key, default_hex, desc in groups:
            col = darken(self.theme.color(color_key, default_hex), 0.30)
            w_desc = self.fonts.text_width(desc, text_size, bold=True)
            parts.append((kind, col, desc, float(icon_size), w_desc))
            total += icon_size + gap_icon + w_desc
        total += gap_group * (len(parts) - 1)

        max_w = (L.content_right - L.content_left)
        while text_size > 15 and total + pad_x * 2 > max_w:
            text_size -= 1
            parts = []
            total = 0.0
            for kind, color_key, default_hex, desc in groups:
                col = darken(self.theme.color(color_key, default_hex), 0.30)
                w_desc = self.fonts.text_width(desc, text_size, bold=True)
                parts.append((kind, col, desc, float(icon_size), w_desc))
                total += icon_size + gap_icon + w_desc
            total += gap_group * (len(parts) - 1)

        pill_w = int(round(total + pad_x * 2))
        pill = Image.new("RGBA", (pill_w, pill_h + 8), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pill)
        # 부드러운 그림자
        pd.rounded_rectangle((4, 8, pill_w - 5, pill_h + 4), radius=(pill_h + 8) // 2, fill=(90, 36, 10, 70))
        # 밝은 크림색 알약 + 진한 금테 (대비 강화)
        pd.rounded_rectangle(
            (0, 0, pill_w - 1, pill_h - 1), radius=pill_h // 2,
            fill=(255, 248, 232, 240), outline=hex_rgba(self.theme.color("card_border", "#EAD2A2")), width=3,
        )
        pd.rounded_rectangle(
            (4, 4, pill_w - 5, pill_h - 5), radius=(pill_h - 8) // 2,
            outline=(255, 255, 255, 170), width=1,
        )
        x = float(pad_x)
        cy = pill_h / 2.0
        for kind, col, desc, w_icon, w_desc in parts:
            _draw_face_icon(pd, kind, x + icon_size / 2.0, cy - 1, float(icon_size))
            x += w_icon + gap_icon
            self.fonts.draw(pd, (x, cy - 1), desc, text_size, col, bold=True, anchor="lm")
            x += w_desc + gap_group
        canvas.alpha_composite(pill, (int(round(L.cx - pill_w / 2)), int(round(L.legend_cy - pill_h / 2))))

    def _draw_notice(self, canvas: Image.Image, d: ImageDraw.ImageDraw, notice: str, legend: bool = True) -> None:
        L = self.layout
        if legend:
            self._draw_legend(canvas)
        size = 21
        while size > 14 and self.fonts.text_width(notice, size, bold=False) > (L.content_right - L.content_left):
            size -= 1
        self.fonts.draw(d, (L.cx, L.notice_cy), notice, size, hex_rgba(self.theme.color("text_notice", "#5A2414")), bold=False, anchor="mm")

    # ---- 카드 ------------------------------------------------------------- #
    def _draw_card_content(self, img: Image.Image, d: ImageDraw.ImageDraw, fortune: ZodiacFortune, x0: float, y0: float, w: float, h: float, k: float) -> None:
        fonts = self.fonts
        cy = y0 + h / 2
        # 1) 띠 동물 / 별자리 아이콘
        icon_size = int(round(62 * k))
        icon = zodiac_icon(fortune.key, icon_size)
        img.alpha_composite(icon, (int(round(x0 + 40 * k - icon_size / 2)), int(round(cy - icon_size / 2))))
        # 2) 띠 / 별자리 이름 (카드 왼쪽 칸 폭에 맞춰 글자 크기 자동 축소)
        div_x = x0 + 262 * k
        name_col = hex_rgba(self.theme.color("text_name", "#1D2B5C"))
        name_size = int(round(27 * k))
        name_max_w = (div_x - (x0 + 80 * k)) - 10
        while name_size > 15 and fonts.text_width(fortune.name, name_size, bold=True) > name_max_w:
            name_size -= 1
        fonts.draw(d, (x0 + 80 * k, y0 + h * 0.335), fortune.name, name_size, name_col, bold=True, anchor="lm")
        # 3) 출생연도 (ko/zh) 또는 별자리 기간 (en)
        years_col = hex_rgba(self.theme.color("text_years", "#4A2C22"))
        if self.lang == "en":
            sub_text = fortune.sub_label or fortune.zodiac.date_range
        else:
            years_fmt = str(self.content.get("years_format", "short"))
            suffix = str(self.content.get("year_suffix", "년생"))
            if years_fmt == "full":
                sub_text = "·".join(str(y) for y in fortune.years) + suffix
            else:
                sub_text = "·".join(f"{y % 100:02d}" for y in fortune.years) + suffix
        sub_size = int(round(15 * k))
        if sub_text:
            sub_max_w = name_max_w
            while sub_size > 10 and fonts.text_width(sub_text, sub_size, bold=False) > sub_max_w:
                sub_size -= 1
            fonts.draw(d, (x0 + 80 * k, y0 + h * 0.71), sub_text, sub_size, years_col, bold=False, anchor="lm")
        # 4) 세로 구분선
        d.line([(div_x, y0 + h * 0.17), (div_x, y0 + h * 0.83)], fill=hex_rgba(self.theme.color("divider", "#E3C48E")), width=2)
        # 5) 두 줄 운세 문구
        text_x = x0 + 280 * k
        if self.show_status_icon:
            status_w = (self._STATUS_PILL_W + self._STATUS_PILL_RIGHT + self._STATUS_PILL_GAP) * k
        else:
            status_w = 18 * k
        max_text_w = (x0 + w - status_w) - text_x
        lines = fortune.lines[:2]
        size = int(round(24 * k))
        while size > 13 and max(fonts.text_width(ln, size, bold=True) for ln in lines) > max_text_w:
            size -= 1
        text_col = hex_rgba(self.theme.color("text_fortune", "#1D2B5C"))
        if len(lines) == 1:
            fonts.draw(d, (text_x, cy - 1), lines[0], size, text_col, bold=True, anchor="lm")
        else:
            line_gap = size * 1.17
            fonts.draw(d, (text_x, cy - line_gap / 2 - 1), lines[0], size, text_col, bold=True, anchor="lm")
            fonts.draw(d, (text_x, cy + line_gap / 2 - 1), lines[1], size, text_col, bold=True, anchor="lm")
        # 6) 길/보통/주의 등급 알약 배지 (문자 + 기호)
        if self.show_status_icon:
            pill_cx = x0 + w - (self._STATUS_PILL_RIGHT + self._STATUS_PILL_W / 2) * k
            self._draw_status_icon(img, fortune, pill_cx, cy, self._STATUS_PILL_W * k, self._STATUS_PILL_H * k, k)

    # 등급 알약 배지 크기(k=1.45에서 폭 약 142px · 높이 약 55px, 표정 지름 약 35px, 단어 27pt)
    _STATUS_PILL_W = 98
    _STATUS_PILL_H = 38
    _STATUS_PILL_RIGHT = 16
    _STATUS_PILL_GAP = 6
    _STATUS_FACE_K = 24
    _STATUS_FONT_K = 18.6
    _STATUS_LABELS = {"○": "대길", "△": "무난", "!": "조심"}
    _STATUS_KINDS = {"○": "good", "△": "neutral", "!": "caution"}

    def _draw_status_icon(self, img: Image.Image, fortune: ZodiacFortune, cx: float, cy: float, w: float, h: float, k: float) -> None:
        """카드 오른쪽 등급 배지: 색깔 입체 알약(초록=대길 · 주황/금=무난 · 빨강=조심) + 표정 얼굴 + 쉬운 단어."""
        key_map = {"○": "icon_good", "△": "icon_neutral", "!": "icon_caution"}
        defaults = {"○": "#2E8B57", "△": "#D98A00", "!": "#C62828"}
        dark_amt = {"○": 0.14, "△": 0.18, "!": 0.06}
        base_hex = self.theme.color(key_map.get(fortune.icon, "icon_good"), defaults.get(fortune.icon, "#2E8B57"))
        fill = darken(base_hex, dark_amt.get(fortune.icon, 0.15))
        edge = darken(base_hex, 0.48)
        label = self.status_labels.get(fortune.icon, "")
        kind = self._STATUS_KINDS.get(fortune.icon, "good")

        # 알약 + 그림자 + 입체 광택/그늘을 투명 레이어에 그려 카드에 합성한다.
        wpx, hpx = int(round(w)), int(round(h))
        m = int(round(4 * k))
        lw, lh = wpx + m * 2, hpx + m * 2 + int(round(4 * k))
        layer = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        px0, py0 = m, m
        px1, py1 = m + wpx - 1, m + hpx - 1
        radius = (py1 - py0) // 2
        # 그림자
        ld.rounded_rectangle((px0 + 1, py0 + int(round(3 * k)), px1 + 1, py1 + int(round(3 * k))), radius=radius, fill=(60, 24, 8, 90))
        # 본체(진한 색 채우기) + 진한 테두리
        ld.rounded_rectangle((px0, py0, px1, py1), radius=radius, fill=fill, outline=edge, width=max(2, int(round(2.6 * k))))
        # 입체감: 윗면 광택 + 아래쪽 그늘 (별도 레이어에 그려 합성)
        gloss = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
        gd = ImageDraw.Draw(gloss)
        gh = int(round(hpx * 0.42))
        gd.rounded_rectangle((px0 + int(round(4 * k)), py0 + int(round(2 * k)), px1 - int(round(4 * k)), py0 + gh), radius=max(2, gh // 2), fill=(255, 255, 255, 72))
        bh = max(2, int(round(hpx * 0.30)))
        gd.rounded_rectangle((px0 + int(round(4 * k)), py1 - bh, px1 - int(round(4 * k)), py1 - int(round(2 * k))), radius=max(2, bh // 2), fill=(0, 0, 0, 28))
        layer = Image.alpha_composite(layer, gloss)
        ld = ImageDraw.Draw(layer)
        # 표정 얼굴 + 단어를 가로 가운데 정렬
        face_d = self._STATUS_FACE_K * k
        size = int(round(self._STATUS_FONT_K * k))
        text_w = self.fonts.text_width(label, size, bold=True)
        gap = 4 * k
        group_w = face_d + gap + text_w
        gx = m + (wpx - group_w) / 2.0
        _draw_face_icon(ld, kind, gx + face_d / 2.0, m + hpx / 2.0, face_d)
        self.fonts.draw(ld, (gx + face_d + gap, m + hpx / 2.0 - 1), label, size, (255, 255, 255, 255), bold=True, anchor="lm")
        img.alpha_composite(layer, (int(round(cx - w / 2 - m)), int(round(cy - h / 2 - m))))

    def _render_card_image(self, fortune: ZodiacFortune, w: int, h: int, highlight: bool) -> tuple[Image.Image, Image.Image]:
        """카드 한 장을 RGBA 이미지로 그린다. (rgb, alpha) 반환."""
        k = self.layout.k
        pad = 28 if highlight else 16
        img = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        radius = int(round(18 * k))
        shadow = hex_rgba(self.theme.color("card_shadow", "#5A1A0A"))
        if not highlight:
            ox, oy, bw, bh = pad, pad, w, h
            # 부드러운 그림자 (2겹)
            d.rounded_rectangle((ox + 1, oy + 6, ox + bw + 1, oy + bh + 6), radius=radius, fill=(shadow[0], shadow[1], shadow[2], 55))
            d.rounded_rectangle((ox, oy + 3, ox + bw, oy + bh + 3), radius=radius, fill=(shadow[0], shadow[1], shadow[2], 60))
            d.rounded_rectangle((ox, oy, ox + bw - 1, oy + bh - 1), radius=radius,
                                fill=hex_rgba(self.theme.color("card_fill", "#FFF6E4")),
                                outline=hex_rgba(self.theme.color("card_border", "#EAD2A2")), width=2)
            # 상단 하이라이트 얇은 선
            d.line([(ox + radius, oy + 3), (ox + bw - radius, oy + 3)], fill=(255, 255, 255, 190), width=2)
        else:
            bw, bh = w + 10, h + 8
            ox, oy = pad - 5, pad - 4
            gold = hex_rgba(self.theme.color("card_border_highlight", "#F2B24A"))
            # 글로우
            glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
            gd.rounded_rectangle((ox - 5, oy - 5, ox + bw + 5, oy + bh + 5), radius=radius + 4, fill=(gold[0], gold[1], gold[2], 210))
            glow = glow.filter(ImageFilter.GaussianBlur(8))
            img = Image.alpha_composite(img, glow)
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((ox + 2, oy + 8, ox + bw + 2, oy + bh + 8), radius=radius, fill=(shadow[0], shadow[1], shadow[2], 70))
            d.rounded_rectangle((ox, oy, ox + bw - 1, oy + bh - 1), radius=radius,
                                fill=hex_rgba(self.theme.color("card_fill_highlight", "#FFFEF7")),
                                outline=gold, width=4)
            d.rounded_rectangle((ox + 7, oy + 7, ox + bw - 8, oy + bh - 8), radius=max(4, radius - 6), outline=(255, 214, 130, 130), width=1)
        self._draw_card_content(img, d, fortune, ox, oy, bw, bh, k)
        return img

    def _build_board_base(self) -> Image.Image:
        L = self.layout
        canvas = self.bg_layer.convert("RGBA")
        d = ImageDraw.Draw(canvas)
        self._draw_header(canvas, d)
        # 12장 카드 (그림자가 겹치지 않게 아래쪽 카드부터 위로 붙인다)
        card_pad = 16
        y_positions = [L.cards_top + i * (L.card_h + L.card_gap) for i in range(len(self.day.fortunes))]
        for fortune, y0 in reversed(list(zip(self.day.fortunes, y_positions))):
            card_img = self._render_card_image(fortune, L.card_w, L.card_h, highlight=False)
            canvas.alpha_composite(card_img, (L.card_x - card_pad, y0 - card_pad))
            d = ImageDraw.Draw(canvas)
        cta_text, emphasis, notice = self._footer_texts()
        self._draw_notice(canvas, d, notice)
        # 하단 참여 유도 배너는 매 프레임 frame_at()에서 애니메이션 레이어로 합성한다(항상 고정 표시).
        self.board_base = canvas.convert("RGB")
        return self.board_base

    def _build_highlight_cards(self) -> list[tuple[Image.Image, Image.Image, tuple[int, int]]]:
        L = self.layout
        pad = 28
        out = []
        for i, fortune in enumerate(self.day.fortunes):
            hl = self._render_card_image(fortune, L.card_w, L.card_h, highlight=True)
            alpha = hl.getchannel("A")
            rgb = Image.new("RGB", hl.size)
            rgb.paste(hl.convert("RGB"))
            y0 = L.cards_top + i * (L.card_h + L.card_gap)
            pos = (L.card_x - pad, y0 - pad)
            out.append((rgb, alpha, pos))
        return out

    # ---- 인트로/아웃트로 --------------------------------------------------- #
    @staticmethod
    def _is_wide_char(ch: str) -> bool:
        """CJK 글자(한자·가나 등) — 공백 없이 글자 단위로 줄바꿈할 수 있다."""
        return bool(ch) and ord(ch) >= 0x2E80

    def _wrap_text(self, text: str, size: int, max_w: float, bold: bool = True, max_lines: int = 4) -> list[str]:
        """폭에 맞춰 줄바꿈(한국어·영어는 공백 단위, 중국어는 글자 단위). max_lines를 넘으면 말줄임."""
        text = " ".join(str(text or "").split())
        if not text:
            return []
        lines: list[str] = []
        cur = ""
        i = 0
        n = len(text)
        while i < n and len(lines) < max_lines:
            ch = text[i]
            cand = cur + ch
            if cur and self.fonts.text_width(cand, size, bold=bold) > max_w:
                if ch != " " and not self._is_wide_char(ch) and " " in cur:
                    # 영문 단어 중간에서 끊지 않게 마지막 공백에서 자르고 남은 단어를 다음 줄로 넘긴다
                    sp = cur.rfind(" ")
                    tail = cur[sp + 1:]
                    head = cur[:sp].rstrip()
                    if head:
                        lines.append(head)
                        cur = tail
                        continue
                lines.append(cur.rstrip())
                cur = "" if ch == " " else ch
            else:
                cur = cand
            i += 1
        if cur.strip() and len(lines) < max_lines:
            lines.append(cur.rstrip())
        # 남은 글이 있으면 마지막 줄을 말줄임으로 줄인다
        if lines and (i < n or self.fonts.text_width(lines[-1], size, bold=bold) > max_w):
            last = lines[-1]
            while last and self.fonts.text_width(last + "…", size, bold=bold) > max_w:
                last = last[:-1]
            lines[-1] = last + "…"
        return lines

    def _best_zodiacs(self) -> list[ZodiacFortune]:
        """오늘 가장 좋은(○ 대길/大吉/Great) 항목 — 최대 4개(본명일·trine 포함)."""
        best = [f for f in self.day.fortunes if f.icon == "○"]
        if self.lang == "en":
            best = sorted(best, key=lambda f: 0 if f.relation == "trine" else 1)
        return best[:4] if best else list(self.day.fortunes[:2])

    def _build_intro(self) -> Image.Image:
        """인트로(0~4.5초) — 오늘의 일진(60갑자·오행)과 한 줄 팁 카드를 크게 보여 준다."""
        L = self.layout
        canvas = self.bg_layer.convert("RGBA")
        d = ImageDraw.Draw(canvas)
        content = self.content
        cx = L.cx
        cw = L.content_right - L.content_left

        # 1) 날짜 · 일진 배지
        self._draw_badge(canvas, d, 300, height=60, font_size=34)
        d = ImageDraw.Draw(canvas)

        # 2) 제목 ‘오늘의 일진’
        title = self._fmt_content("intro_title", "오늘의 일진").replace("\n", " ")
        title_size = 104
        while title_size > 60 and self.fonts.text_width(title, title_size, bold=True) > cw - 20:
            title_size -= 2
        self._draw_title(d, cx, 372, title, title_size, anchor="mt")

        # 3) 일진 큰 글씨 + 띠 이름 (또는 웨스턴 데일리 테마)
        ganji_line = self._fmt_content("intro_big_line", "{ganji_name}일 · {animal}의 날")
        g_size = 48
        while g_size > 30 and self.fonts.text_width(ganji_line, g_size, bold=True) > cw - 30:
            g_size -= 1
        self.fonts.draw(d, (cx + 2, 536 + 3), ganji_line, g_size, (60, 20, 8, 150), bold=True, anchor="mm")
        self.fonts.draw(d, (cx, 536), ganji_line, g_size, hex_rgba(self.theme.color("subtitle_text", "#FFF3DC")), bold=True, anchor="mm")

        # 4) 천간 오행 칩 (예: 천간 오행 · 화(火) 기운)
        chip_text = self._fmt_content("intro_chip", "천간 오행 · {element_label} {element_name} 기운")
        chip_size = 30
        while chip_size > 18 and self.fonts.text_width(chip_text, chip_size, bold=True) + 64 > cw:
            chip_size -= 1
        chip_w = int(self.fonts.text_width(chip_text, chip_size, bold=True) + 64)
        chip_h = 54
        chip_x = int(cx - chip_w / 2)
        chip_y = 590
        chip = _rounded_gradient(chip_w, chip_h, chip_h // 2, self.theme.color("badge_fill", "#6B2440"), self.theme.color("badge_fill_dark", "#43142A"))
        sh = Image.new("RGBA", (chip_w + 20, chip_h + 20), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((10, 14, 10 + chip_w, 14 + chip_h), radius=chip_h // 2, fill=(50, 12, 6, 90))
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4)), (chip_x - 10, chip_y - 10))
        canvas.alpha_composite(chip, (chip_x, chip_y))
        d = ImageDraw.Draw(canvas)
        d.rounded_rectangle((chip_x, chip_y, chip_x + chip_w - 1, chip_y + chip_h - 1), radius=chip_h // 2,
                            outline=hex_rgba(self.theme.color("badge_border", "#F4C869")), width=2)
        self.fonts.draw(d, (cx, chip_y + chip_h / 2 - 1), chip_text, chip_size,
                        hex_rgba(self.theme.color("badge_text", "#FFE7AB")), bold=True, anchor="mm")

        # 5) 오늘의 한 줄 팁 카드 (크림색 — 어떤 오행 테마에서도 대비 선명)
        tip = (self.day.daily_tip or "").strip()
        if tip:
            card_top = 686
            card_h = 324
            card_x = L.content_left + 4
            card_w = cw - 8
            radius = 26
            sh = Image.new("RGBA", (card_w + 36, card_h + 36), (0, 0, 0, 0))
            ImageDraw.Draw(sh).rounded_rectangle((18, 26, 18 + card_w, 26 + card_h), radius=radius, fill=(40, 14, 4, 120))
            canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (card_x - 18, card_top - 18))
            card = _rounded_gradient(card_w, card_h, radius, self.theme.color("card_fill", "#FFF6E4"), self.theme.color("card_fill", "#FFF6E4"))
            canvas.alpha_composite(card, (card_x, card_top))
            d = ImageDraw.Draw(canvas)
            d.rounded_rectangle((card_x, card_top, card_x + card_w - 1, card_top + card_h - 1), radius=radius,
                                outline=hex_rgba(self.theme.color("card_border_highlight", "#F2B24A")), width=4)
            d.rounded_rectangle((card_x + 8, card_top + 8, card_x + card_w - 9, card_top + card_h - 9), radius=radius - 6,
                                outline=(244, 200, 105, 110), width=1)
            tip_title = str(content.get("intro_tip_title", "오늘의 한 줄 팁"))
            badge_w = int(self.fonts.text_width(tip_title, 30, bold=True) + 44)
            badge_h = 46
            bxx = int(cx - badge_w / 2)
            byy = card_top - badge_h // 2 + 2
            fill1 = self.theme.color("cta_fill_left", "#C4241B")
            fill2 = self.theme.color("cta_fill_right", "#E43B2B")
            tag = _rounded_gradient(badge_w, badge_h, badge_h // 2, fill1, fill2, horizontal=True)
            canvas.alpha_composite(tag, (bxx, byy))
            d = ImageDraw.Draw(canvas)
            d.rounded_rectangle((bxx, byy, bxx + badge_w - 1, byy + badge_h - 1), radius=badge_h // 2,
                                outline=hex_rgba(self.theme.color("cta_border", "#FFD98F")), width=2)
            self.fonts.draw(d, (cx, byy + badge_h / 2 - 1), tip_title, 30, (255, 255, 255, 255), bold=True, anchor="mm")
            # 팁 본문: 카드 폭에 맞춰 2~3줄로 자동 줄바꿈
            max_w = card_w - 92
            tip_size = 42
            lines = self._wrap_text(tip, tip_size, max_w, bold=True, max_lines=3)
            while tip_size > 26 and lines and lines[-1].endswith("…"):
                tip_size -= 2
                lines = self._wrap_text(tip, tip_size, max_w, bold=True, max_lines=3)
            line_gap = int(tip_size * 1.34)
            block_h = line_gap * len(lines)
            start_y = card_top + card_h / 2 - block_h / 2 + line_gap / 2 + 10
            for i, ln in enumerate(lines):
                self.fonts.draw(d, (cx, start_y + i * line_gap), ln, tip_size,
                                hex_rgba(self.theme.color("text_fortune", "#1D2B5C")), bold=True, anchor="mm")
        else:
            card_top, card_h = 686, 0

        # 6) 오늘 특히 좋은 띠 (○ 대길) — 작은 아이콘 + 이름
        best = self._best_zodiacs()
        zy = card_top + card_h + 92
        label = str(content.get("intro_best_label", "오늘 특히 좋은 띠"))
        self.fonts.draw(d, (cx + 2, zy + 3), label, 32, (60, 20, 8, 150), bold=True, anchor="mm")
        self.fonts.draw(d, (cx, zy), label, 32, hex_rgba(self.theme.color("subtitle_text", "#FFF3DC")), bold=True, anchor="mm")
        icon_size = 88
        gap = 150
        ry = zy + 74
        for i, f in enumerate(best):
            ix = cx + (i - (len(best) - 1) / 2) * gap
            d.ellipse((ix - icon_size / 2 - 6, ry - 6, ix + icon_size / 2 + 6, ry + icon_size + 6),
                      fill=(255, 246, 228, 240), outline=(244, 200, 105, 255), width=3)
            canvas.alpha_composite(zodiac_icon(f.key, icon_size), (int(ix - icon_size / 2), int(ry)))
        d = ImageDraw.Draw(canvas)
        for i, f in enumerate(best):
            ix = cx + (i - (len(best) - 1) / 2) * gap
            self.fonts.draw(d, (ix, ry + icon_size + 30), f.name, 26,
                            hex_rgba(self.theme.color("subtitle_text", "#FFF3DC")), bold=True, anchor="mm")

        # 7) 안내 배너
        hint = str(content.get("intro_hint", "좋아요·구독하고 내일 운세도 받아보세요"))
        hint_size = 28
        while hint_size > 18 and self.fonts.text_width(hint, hint_size, bold=True) > (cw - 90):
            hint_size -= 1
        bw = int(self.fonts.text_width(hint, hint_size, bold=True) + 76)
        bh = 62
        bx = int(cx - bw / 2)
        by = ry + icon_size + 74
        shadow = Image.new("RGBA", (bw + 24, bh + 24), (0, 0, 0, 0))
        ImageDraw.Draw(shadow).rounded_rectangle((12, 16, 12 + bw, 16 + bh), radius=bh // 2, fill=(60, 18, 6, 100))
        canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(5)), (bx - 12, by - 12))
        pill = _rounded_gradient(bw, bh, bh // 2, self.theme.color("card_fill", "#FFF6E4"), self.theme.color("card_fill", "#FFF6E4"))
        canvas.alpha_composite(pill, (bx, by))
        d = ImageDraw.Draw(canvas)
        d.rounded_rectangle((bx, by, bx + bw - 1, by + bh - 1), radius=bh // 2,
                            outline=hex_rgba(self.theme.color("card_border", "#EAD2A2")), width=2)
        self.fonts.draw(d, (cx, by + bh / 2 - 1), hint, hint_size,
                        hex_rgba(self.theme.color("text_name", "#1D2B5C")), bold=True, anchor="mm")

        # 8) 12띠 미니 아이콘 줄 — 이어서 12띠 표가 시작됨을 알린다
        strip_label = str(content.get("intro_strip_label", "이어서 12띠 운세가 이어집니다"))
        strip_y = by + bh + 150
        self.fonts.draw(d, (cx + 2, strip_y + 3), strip_label, 26, (60, 20, 8, 150), bold=True, anchor="mm")
        self.fonts.draw(d, (cx, strip_y), strip_label, 26, hex_rgba(self.theme.color("subtitle_text", "#FFF3DC")), bold=True, anchor="mm")
        mini = 66
        mini_gap = (cw - mini * len(self.day.fortunes)) / max(1, len(self.day.fortunes) - 1)
        mini_y = strip_y + 46
        for i, f in enumerate(self.day.fortunes):
            ix = L.content_left + i * (mini + mini_gap)
            d.ellipse((ix - 4, mini_y - 4, ix + mini + 4, mini_y + mini + 4),
                      fill=(255, 246, 228, 225), outline=(244, 200, 105, 235), width=2)
            canvas.alpha_composite(zodiac_icon(f.key, mini), (int(ix), int(mini_y)))
        d = ImageDraw.Draw(canvas)
        self._draw_notice(canvas, d, str(content.get("notice_text", "오늘과 내 띠의 전통 풀이 · 출생년도는 입춘 이후 기준")), legend=False)
        return canvas.convert("RGB")

    def _build_outro(self) -> Image.Image:
        L = self.layout
        canvas = self.bg_layer.convert("RGBA")
        d = ImageDraw.Draw(canvas)
        content = self.content
        cx = L.cx
        cw = L.content_right - L.content_left
        line1 = str(content.get("outro_line1", "오늘의 운세는 어떠셨나요?"))
        line2 = str(content.get("outro_line2", "내일도 좋은 기운 가득하세요!"))
        l1_size = 38
        while l1_size > 22 and self.fonts.text_width(line1, l1_size, bold=True) > (L.content_right - L.content_left):
            l1_size -= 1
        self.fonts.draw(d, (cx + 2, 404 + 3), line1, l1_size, (70, 22, 10, 150), bold=True, anchor="mm")
        self.fonts.draw(d, (cx, 404), line1, l1_size, hex_rgba(self.theme.color("subtitle_text", "#FFF3DC")), bold=True, anchor="mm")
        l2_size = 58
        while l2_size > 28 and self.fonts.text_width(line2, l2_size, bold=True) > (L.content_right - L.content_left - 30):
            l2_size -= 1
        self._draw_title(d, cx, 468, line2, l2_size, anchor="mt")
        # 중앙 큰 CTA 배너
        cta_text = str(content.get("outro_cta", "좋아요 · 구독 · 알림 설정"))
        self._draw_cta_banner(canvas, d, 640, 92, L.content_left + 40, L.content_right - 40, cta_text, "", font_size=46, pouch=False)
        d = ImageDraw.Draw(canvas)
        # 12띠 아이콘 2줄
        icon_size = 72
        gap_x = 96
        rows = [self.day.fortunes[:6], self.day.fortunes[6:12]]
        base_y = 830
        for r, row in enumerate(rows):
            for c, fortune in enumerate(row):
                ix = int(cx + (c - (len(row) - 1) / 2) * gap_x - icon_size / 2)
                iy = base_y + r * 90
                d.ellipse((ix - 5, iy - 5, ix + icon_size + 5, iy + icon_size + 5), fill=(255, 246, 228, 235), outline=(244, 200, 105, 255), width=3)
                canvas.alpha_composite(zodiac_icon(fortune.key, icon_size), (ix, iy))
        d = ImageDraw.Draw(canvas)
        footer_text = str(content.get("outro_footer", "내일 다시 만나요!"))
        self._draw_title(d, cx, 1112, footer_text, 46, anchor="mt")

        # 오늘의 한 줄 팁 카드 (아웃트로에도 한 번 더 — 빈 공간을 채우고 체류시간을 돕는다)
        tip = (self.day.daily_tip or "").strip()
        if tip:
            card_top = 1236
            card_h = 268
            card_x = L.content_left + 4
            card_w = cw - 8
            radius = 24
            sh = Image.new("RGBA", (card_w + 32, card_h + 32), (0, 0, 0, 0))
            ImageDraw.Draw(sh).rounded_rectangle((16, 22, 16 + card_w, 22 + card_h), radius=radius, fill=(40, 14, 4, 110))
            canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)), (card_x - 16, card_top - 16))
            card = _rounded_gradient(card_w, card_h, radius, self.theme.color("card_fill", "#FFF6E4"), self.theme.color("card_fill", "#FFF6E4"))
            canvas.alpha_composite(card, (card_x, card_top))
            d = ImageDraw.Draw(canvas)
            d.rounded_rectangle((card_x, card_top, card_x + card_w - 1, card_top + card_h - 1), radius=radius,
                                outline=hex_rgba(self.theme.color("card_border_highlight", "#F2B24A")), width=3)
            tip_title = str(content.get("intro_tip_title", "오늘의 한 줄 팁"))
            badge_w = int(self.fonts.text_width(tip_title, 27, bold=True) + 40)
            badge_h = 42
            bxx = int(cx - badge_w / 2)
            byy = card_top - badge_h // 2 + 1
            tag = _rounded_gradient(badge_w, badge_h, badge_h // 2, self.theme.color("cta_fill_left", "#C4241B"), self.theme.color("cta_fill_right", "#E43B2B"), horizontal=True)
            canvas.alpha_composite(tag, (bxx, byy))
            d = ImageDraw.Draw(canvas)
            d.rounded_rectangle((bxx, byy, bxx + badge_w - 1, byy + badge_h - 1), radius=badge_h // 2,
                                outline=hex_rgba(self.theme.color("cta_border", "#FFD98F")), width=2)
            self.fonts.draw(d, (cx, byy + badge_h / 2 - 1), tip_title, 27, (255, 255, 255, 255), bold=True, anchor="mm")
            tip_size = 34
            max_w = card_w - 84
            lines = self._wrap_text(tip, tip_size, max_w, bold=True, max_lines=3)
            while tip_size > 22 and lines and lines[-1].endswith("…"):
                tip_size -= 2
                lines = self._wrap_text(tip, tip_size, max_w, bold=True, max_lines=3)
            line_gap = int(tip_size * 1.32)
            block_h = line_gap * len(lines)
            start_y = card_top + card_h / 2 - block_h / 2 + line_gap / 2 + 8
            for i, ln in enumerate(lines):
                self.fonts.draw(d, (cx, start_y + i * line_gap), ln, tip_size,
                                hex_rgba(self.theme.color("text_fortune", "#1D2B5C")), bold=True, anchor="mm")

        self._draw_notice(canvas, d, str(content.get("notice_text", "오늘과 내 띠의 전통 풀이 · 출생년도는 입춘 이후 기준")))
        return canvas.convert("RGB")

    # ---- 공개 렌더 메서드 --------------------------------------------------- #
    def render_base(self) -> Image.Image:
        """정지 표 1장(하이라이트 없음)을 RGB 이미지로 반환 — 하단 배너는 대표 시각 컷으로 합성."""
        return self._paste_cta_banner(self.board_base.copy(), self._CTA_PREVIEW_T)

    def render_board_frame(self, row_index: int, intensity: float) -> Image.Image:
        im = self.board_base.copy()
        if intensity > 0.004 and 0 <= row_index < len(self._hl_cards):
            lvl = min(1.0, intensity)
            rgb, alpha, pos = self._hl_cards[row_index]
            level = int(round(lvl * 32))
            mask = alpha.point(self._alpha_tables[level])
            im.paste(rgb, pos, mask)
        return im

    def frame_at(self, index: int) -> Image.Image:
        t = index / self.fps
        intro, row, outro = self.intro_sec, self.row_sec, self.outro_sec
        board = self.board_duration
        xf = self.crossfade_sec

        if t < intro - 1e-9:
            # 인트로 페이드인
            p_in = min(1.0, t / max(1e-6, self.intro_fade_in_sec))
            frame = self.intro_frame if p_in >= 1.0 else Image.blend(self.intro_dark, self.intro_frame, smoothstep(p_in))
            remain_in = intro - t
            if xf > 0 and remain_in < xf:
                a = smoothstep(1 - remain_in / xf)
                frame = Image.blend(frame, self.board_base, a)
            return self._paste_cta_banner(frame, t)

        if t < intro + board - 1e-9:
            tb = t - intro
            k = min(self.n_rows - 1, int(tb // row))
            local = tb - k * row
            if local < self.up_sec:
                inten = smoothstep(local / max(1e-6, self.up_sec))
            elif row - local < self.down_sec:
                inten = smoothstep((row - local) / max(1e-6, self.down_sec))
            else:
                inten = 1.0
            frame = self.render_board_frame(k, inten)
            remain_board = board - tb
            if xf > 0 and remain_board < xf:
                a = smoothstep(1 - remain_board / xf)
                frame = Image.blend(frame, self.outro_frame, a)
            return self._paste_cta_banner(frame, t)

        return self._paste_cta_banner(self.outro_frame.copy(), t)

    def iter_frames(self) -> Iterator[Image.Image]:
        for i in range(self.total_frames):
            yield self.frame_at(i)

    def save_preview(self, out_path: str | Path) -> Path:
        path = Path(out_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.render_base().save(path, format="PNG", optimize=True)
        return path

    def render_single(self, t_sec: float) -> Image.Image:
        idx = max(0, min(self.total_frames - 1, int(round(t_sec * self.fps))))
        return self.frame_at(idx)


def render_preview(
    day: FortuneDay,
    theme: Theme,
    out_path: str | Path,
    cli_font: str | None = None,
    cli_font_bold: str | None = None,
    template_image: str | Path | None = None,
    show_status_icon: bool | None = None,
    logger_: logging.Logger | None = None,
) -> Path:
    fonts = build_font_manager(theme, cli_font, cli_font_bold, logger_=logger_)
    renderer = SceneRenderer(day, theme, fonts=fonts, template_image=template_image, show_status_icon=show_status_icon, logger_=logger_)
    return renderer.save_preview(out_path)
