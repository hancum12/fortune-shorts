"""3초 훅 + 38초 압축형 쇼츠 렌더러 (2026-12-27 개선 테스트 버전).

기존 58초 기본 렌더러(SceneRenderer)는 그대로 두고 상속해서 타임라인과
훅(0.0~3.2초)·CTA 아웃트로(34.0~38.0초) 프레임만 새로 끼운다.

타임라인 (기본 총 38.0초, 1080×1920, 30fps):
  0.0 ~  3.2초 : 첫 3초 훅 — 금빛/붉은 배너 "오늘 대박 나는 띠 TOP 4!" + 대길 띠 4개 큰 아이콘
  3.2 ~ 34.0초 : 기존 고가독성 12띠 보드(띠별 하이라이트 순회 2.57초 × 12 + 하단 두 번 톡톡 배너)
 34.0 ~ 38.0초 : 빠른 루프 + 운명당 CTA — "무료 사주는 고정 댓글 운명당에서!" + 운명당 안내 배너

나레이션을 느리게(+10~12%대) 합성하면 훅/아웃트로 구간이 길어질 수 있으므로,
생성기(make_hook38.py)가 나레이션 길이에 맞춰 hook_sec·outro_sec를 넘겨 준다.
넘기지 않으면 위 기본값(HOOK_SEC/BOARD_SEC/OUTRO_SEC)을 그대로 쓴다.
"""
from __future__ import annotations

import logging
import math

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from .icons import zodiac_icon
from .renderer import (
    RGBA,
    SceneRenderer,
    _rounded_gradient,
    hex_rgba,
    smoothstep,
)

logger = logging.getLogger(__name__)

# ---- 타임라인 상수 (초) ----------------------------------------------------- #
HOOK_SEC = 3.2
BOARD_SEC = 30.8
OUTRO_SEC = 4.0
TOTAL_SEC = HOOK_SEC + BOARD_SEC + OUTRO_SEC  # 38.0
CROSSFADE_SEC = 0.24

# ---- 훅 문구 ---------------------------------------------------------------- #
HOOK_LINE1 = "오늘 대박 나는 띠"
HOOK_LINE2 = "TOP 4!"
HOOK_ICON_LABEL = "오늘의 대길 띠"
HOOK_HINT1 = "내 띠 있는지"
HOOK_HINT2 = "바로 확인해 보세요!"
HOOK_STRIP_LABEL = "이어서 12띠 운세 한눈에!"

# ---- 아웃트로(운명당 CTA) 문구 ---------------------------------------------- #
OUTRO_CHIP = "무료 사주 · 운명당"
OUTRO_TITLE1 = "무료 사주는"
OUTRO_TITLE2 = "고정 댓글 운명당에서!"
OUTRO_BRAND = "운명당"
OUTRO_SUB = "무료 사주 · 삼재 풀이"
OUTRO_URL = "hancum12.github.io/unmyeongdang"
OUTRO_GUIDE = "고정 댓글의 링크를 눌러 보세요!"
OUTRO_LINE = "내일 운세도 놓치지 마세요!"
OUTRO_CTA = "좋아요 · 구독 · 알림 설정"
OUTRO_STRIP_LABEL = "12띠 운세 · 매일 아침 업데이트"

# ---- 나레이션 대본 (edge-tts, 구간별로 따로 합성해 이어 붙인다) --------------- #
HOOK_NARRATION = "오늘 대박 나는 띠 네 곳! 내 띠 있는지 바로 확인해 보세요!"
OUTRO_NARRATION = "무료 사주는 고정 댓글 운명당에서! 내일 운세도 놓치지 마세요!"

# 붉은 배너 색 (오행 테마와 무관하게 어떤 배경에서도 튀는 빨강×금색)
_BANNER_LEFT = "#B4140F"
_BANNER_RIGHT = "#E43B2B"
_BANNER_GOLD = "#FFE9B4"
_BANNER_GOLD_DEEP = "#F3D27C"
_BANNER_TEXT = "#FFFFFF"
_BANNER_TOP4 = "#FFE08A"
_BANNER_STROKE = "#7A1A10"


class Hook38Renderer(SceneRenderer):
    """38초 압축형(3초 훅 + 12띠 보드 + 운명당 CTA) 프레임 렌더러."""

    # 카드 문구와 오른쪽 등급 배지 사이 최소 여백 배율 — 기본(6)보다 넓혀
    # 긴 문장(예: 뱀띠 둘째 줄)이 빨간 배지에 붙지 않게 숨통을 틔운다.
    # (기본 58초 SceneRenderer는 건드리지 않는다)
    _STATUS_PILL_GAP = 30

    def __init__(self, *args, hook_sec: float | None = None, board_sec: float | None = None,
                 outro_sec: float | None = None, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.hook_sec = float(hook_sec) if hook_sec is not None else HOOK_SEC
        self.board_sec = float(board_sec) if board_sec is not None else BOARD_SEC
        self.outro_sec = float(outro_sec) if outro_sec is not None else OUTRO_SEC
        self.intro_sec = self.hook_sec
        self.row_sec = self.board_sec / max(1, self.n_rows)
        self._hook_icon_centers: list[tuple[float, float, float]] = []
        self.hook_frame = self._build_hook_frame()
        self.hook_dark = ImageEnhance.Brightness(self.hook_frame).enhance(0.35)
        self._build_hook_glow()
        self.outro38_frame = self._build_outro38_frame()

    # ---- 타임라인 --------------------------------------------------------- #
    @property
    def board_duration(self) -> float:
        return self.row_sec * self.n_rows

    @property
    def total_duration(self) -> float:
        return self.hook_sec + self.board_sec + self.outro_sec

    @property
    def total_frames(self) -> int:
        return int(round(self.total_duration * self.fps))

    @property
    def sfx_times(self) -> list[float]:
        return [self.hook_sec + i * self.row_sec for i in range(self.n_rows)]

    # ---- 공통 헬퍼 -------------------------------------------------------- #
    def _fit_size(self, text: str, size: int, max_w: float, min_size: int = 20) -> int:
        while size > min_size and self.fonts.text_width(text, size, bold=True) > max_w:
            size -= 1
        return size

    def _draw_text_shadow(self, d: ImageDraw.ImageDraw, center: tuple[float, float], text: str, size: int,
                          color: RGBA, shadow: RGBA = (0, 0, 0, 160), off: tuple[float, float] = (3, 4),
                          stroke_extra: int = 0) -> None:
        self.fonts.draw(d, (center[0] + off[0], center[1] + off[1]), text, size, shadow, bold=True, anchor="mm", stroke_extra=stroke_extra)
        self.fonts.draw(d, center, text, size, color, bold=True, anchor="mm", stroke_extra=stroke_extra)

    def _relation_label(self, fortune) -> str:
        rel = str(getattr(fortune, "relation", "") or "")
        if rel in ("본명일", "same"):
            return "내 띠 날"
        if rel in ("", "평"):
            return "무난"
        return rel

    # ---- 훅 프레임 -------------------------------------------------------- #
    def _build_hook_frame(self) -> Image.Image:
        L = self.layout
        canvas = self.bg_layer.convert("RGBA")
        d = ImageDraw.Draw(canvas)
        cx = L.cx
        left, right = L.content_left, L.content_right
        cw = right - left

        # 1) 날짜 배지 (인사·설명보다 뒤 — 작게 위쪽에만)
        self._draw_badge(canvas, d, 168, height=58, font_size=33)
        d = ImageDraw.Draw(canvas)

        # 2) 빨강×금색 대배너
        top, bh = 262, 362
        radius = 36
        sh = Image.new("RGBA", (cw + 60, bh + 60), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((30, 42, 30 + cw, 42 + bh), radius=radius, fill=(16, 5, 2, 155))
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)), (left - 30, top - 30))
        banner = _rounded_gradient(cw, bh, radius, _BANNER_LEFT, _BANNER_RIGHT, horizontal=True)
        canvas.alpha_composite(banner, (left, top))
        d = ImageDraw.Draw(canvas)
        d.rounded_rectangle((left + 5, top + 5, right - 6, top + bh - 6), radius=radius - 4,
                            outline=hex_rgba(_BANNER_GOLD), width=6)
        d.rounded_rectangle((left + 16, top + 16, right - 17, top + bh - 17), radius=radius - 13,
                            outline=(hex_rgba(_BANNER_GOLD_DEEP)[:3] + (170,)), width=2)
        # 배너 모서리 반짝이
        gold_light = hex_rgba("#FFF1C9")
        for sx, sy, sr in ((left + 62, top + 60, 22), (right - 68, top + 70, 16),
                           (left + 86, top + bh - 58, 13), (right - 92, top + bh - 62, 19)):
            self._draw_sparkle(d, sx, sy, sr, gold_light)

        # 윗줄: 오늘 대박 나는 띠
        s1 = self._fit_size(HOOK_LINE1, 92, cw - 110)
        self._draw_text_shadow(d, (cx, top + 108), HOOK_LINE1, s1, hex_rgba(_BANNER_TEXT),
                               shadow=(92, 12, 6, 190), off=(4, 6), stroke_extra=2)
        # 아랫줄: TOP 4!
        s2 = self._fit_size(HOOK_LINE2, 172, cw - 120)
        y2 = top + 252
        self.fonts.draw(d, (cx + 7, y2 + 10), HOOK_LINE2, s2, (92, 12, 6, 170), bold=True, anchor="mm",
                        stroke_width=14, stroke_fill=(92, 12, 6, 170))
        self.fonts.draw(d, (cx, y2), HOOK_LINE2, s2, hex_rgba(_BANNER_TOP4), bold=True, anchor="mm",
                        stroke_width=12, stroke_fill=hex_rgba(_BANNER_STROKE))
        # TOP 4! 앞뒤 작은 별 장식
        self._draw_sparkle(d, int(cx - self.fonts.text_width(HOOK_LINE2, s2, bold=True) / 2 - 46), int(y2 - 6), 24, gold_light)
        self._draw_sparkle(d, int(cx + self.fonts.text_width(HOOK_LINE2, s2, bold=True) / 2 + 48), int(y2 - 18), 18, gold_light)

        # 3) "오늘의 대길 띠" 라벨
        label_y = 700
        self._draw_text_shadow(d, (cx, label_y), HOOK_ICON_LABEL, 38, hex_rgba(self.theme.color("gold_light", "#FFF1C9")),
                               shadow=(6, 30, 20, 190), off=(2, 3))

        # 4) 대길 띠 4개 큰 아이콘
        best = self._best_zodiacs()
        n = max(1, len(best))
        diam = 216 if n >= 4 else 236
        circle_cy = 872.0
        circle_top = circle_cy - diam / 2
        pitch = (cw - diam) / max(1, n - 1) if n > 1 else 0.0
        self._hook_icon_centers = []
        name_y = circle_top + diam + 54
        chip_y = name_y + 60
        for i, f in enumerate(best):
            ix = left + diam / 2 + i * pitch
            self._hook_icon_centers.append((ix, circle_cy, diam))
            box = (ix - diam / 2, circle_cy - diam / 2, ix + diam / 2, circle_cy + diam / 2)
            # 그림자 + 크림 원 + 금테 2겹
            shw = Image.new("RGBA", (int(diam) + 40, int(diam) + 40), (0, 0, 0, 0))
            ImageDraw.Draw(shw).ellipse((20, 28, 20 + diam, 28 + diam), fill=(10, 30, 22, 140))
            canvas.alpha_composite(shw.filter(ImageFilter.GaussianBlur(7)), (int(box[0]) - 20, int(box[1]) - 20))
            d = ImageDraw.Draw(canvas)
            d.ellipse(box, fill=(255, 246, 228, 250), outline=hex_rgba(_BANNER_GOLD), width=7)
            d.ellipse((box[0] + 9, box[1] + 9, box[2] - 9, box[3] - 9), outline=(hex_rgba(_BANNER_GOLD_DEEP)[:3] + (160,)), width=2)
            icon_size = int(diam * 0.80)
            canvas.alpha_composite(zodiac_icon(f.key, icon_size), (int(round(ix - icon_size / 2)), int(round(circle_cy - icon_size / 2))))
            d = ImageDraw.Draw(canvas)
            # 띠 이름
            ns = self._fit_size(f.name, 50, max(90.0, pitch - 6) if n > 1 else cw, min_size=30)
            self._draw_text_shadow(d, (ix, name_y), f.name, ns, hex_rgba("#FFF6E4"), shadow=(4, 26, 18, 200), off=(2, 3))
            # 상성 칩 (육합 · 삼합 · 내 띠 날)
            rel = self._relation_label(f)
            chip_size = 28
            chip_w = int(self.fonts.text_width(rel, chip_size, bold=True) + 34)
            chip_h = 42
            chip_box = (int(ix - chip_w / 2), int(chip_y - chip_h / 2), int(ix - chip_w / 2) + chip_w, int(chip_y - chip_h / 2) + chip_h)
            d.rounded_rectangle(chip_box, radius=chip_h // 2, fill=(11, 59, 45, 235), outline=hex_rgba(_BANNER_GOLD), width=2)
            self.fonts.draw(d, (ix, chip_y - 1), rel, chip_size, hex_rgba(self.theme.color("gold_light", "#FFF1C9")), bold=True, anchor="mm")

        # 5) 크림색 안내 카드 — "내 띠 있는지 / 바로 확인해 보세요!"
        card_top, card_h = 1180, 286
        card_x, card_w = left, cw
        cradius = 28
        shc = Image.new("RGBA", (card_w + 48, card_h + 48), (0, 0, 0, 0))
        ImageDraw.Draw(shc).rounded_rectangle((24, 34, 24 + card_w, 34 + card_h), radius=cradius, fill=(8, 26, 18, 140))
        canvas.alpha_composite(shc.filter(ImageFilter.GaussianBlur(9)), (card_x - 24, card_top - 24))
        card = _rounded_gradient(card_w, card_h, cradius, "#FFF6E4", "#FFF6E4")
        canvas.alpha_composite(card, (card_x, card_top))
        d = ImageDraw.Draw(canvas)
        d.rounded_rectangle((card_x, card_top, card_x + card_w - 1, card_top + card_h - 1), radius=cradius,
                            outline=hex_rgba(_BANNER_GOLD_DEEP), width=5)
        d.rounded_rectangle((card_x + 10, card_top + 10, card_x + card_w - 11, card_top + card_h - 11), radius=cradius - 7,
                            outline=(243, 210, 124, 130), width=2)
        h1 = self._fit_size(HOOK_HINT1, 70, card_w - 120)
        h2 = self._fit_size(HOOK_HINT2, 70, card_w - 120)
        navy = hex_rgba("#1D2B5C")
        self.fonts.draw(d, (cx, card_top + 94), HOOK_HINT1, h1, navy, bold=True, anchor="mm")
        self.fonts.draw(d, (cx, card_top + 190), HOOK_HINT2, h2, hex_rgba("#C4241B"), bold=True, anchor="mm")

        # 6) 12띠 미니 아이콘 줄 (이어서 보드가 시작됨을 예고)
        strip_y = 1560
        self._draw_text_shadow(d, (cx, strip_y), HOOK_STRIP_LABEL, 34, hex_rgba("#FFF6E4"), shadow=(4, 26, 18, 200), off=(2, 3))
        mini = 76
        nz = len(self.day.fortunes)
        mini_gap = (cw - mini * nz) / max(1, nz - 1)
        mini_y = strip_y + 36
        for i, f in enumerate(self.day.fortunes):
            ix = left + i * (mini + mini_gap)
            is_best = f.icon == "○"
            d.ellipse((ix - 4, mini_y - 4, ix + mini + 4, mini_y + mini + 4),
                      fill=(255, 246, 228, 235), outline=hex_rgba(_BANNER_GOLD if is_best else "#F3D27C"), width=4 if is_best else 2)
            canvas.alpha_composite(zodiac_icon(f.key, mini), (int(ix), int(mini_y)))
        d = ImageDraw.Draw(canvas)
        self._draw_notice(canvas, d, str(self.content.get("notice_text", "오늘과 내 띠의 전통 풀이 · 출생년도는 입춘 이후 기준")), legend=False)
        return canvas.convert("RGB")

    def _build_hook_glow(self) -> None:
        """훅 화면의 배너·아이콘 원 바깥 금빛 글로우를 맥박 단계별(9단계)로 미리 만든다."""
        L = self.layout
        left, right = L.content_left, L.content_right
        cw = right - left
        y0 = 220
        region_h = 780  # y 220..1000 (배너 + 아이콘 원)
        glow = Image.new("RGBA", (self.width, region_h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        top = 262 - y0
        gd.rounded_rectangle((left - 4, top - 4, right + 4, top + 362 + 4), radius=40, outline=(255, 224, 120, 255), width=12)
        gd.rounded_rectangle((left + 2, top + 2, right - 2, top + 362 - 2), radius=36, fill=(255, 196, 96, 90))
        for (ix, cy, diam) in self._hook_icon_centers:
            box = (ix - diam / 2 - 4, cy - y0 - diam / 2 - 4, ix + diam / 2 + 4, cy - y0 + diam / 2 + 4)
            gd.ellipse(box, outline=(255, 224, 120, 255), width=12)
            gd.ellipse((ix - diam / 2 + 8, cy - y0 - diam / 2 + 8, ix + diam / 2 - 8, cy - y0 + diam / 2 - 8),
                       fill=(255, 200, 110, 70))
        glow = glow.filter(ImageFilter.GaussianBlur(11))
        alpha = glow.getchannel("A")
        self._hook_glow_y0 = y0
        self._hook_glow_levels: list[Image.Image] = []
        for lvl in range(9):
            k = lvl / 8.0
            g = glow.copy()
            g.putalpha(alpha.point(lambda v, sc=0.18 + 0.82 * k: int(v * sc)))
            self._hook_glow_levels.append(g)

    # ---- 아웃트로 프레임 (운명당 CTA) --------------------------------------- #
    def _build_outro38_frame(self) -> Image.Image:
        L = self.layout
        canvas = self.bg_layer.convert("RGBA")
        d = ImageDraw.Draw(canvas)
        cx = L.cx
        left, right = L.content_left, L.content_right
        cw = right - left

        # 1) 윗 칩 "무료 사주 · 운명당"
        chip_size = 38
        chip_w = int(self.fonts.text_width(OUTRO_CHIP, chip_size, bold=True) + 84)
        chip_h = 62
        chip_x = int(cx - chip_w / 2)
        chip_y = 190
        chip = _rounded_gradient(chip_w, chip_h, chip_h // 2, _BANNER_LEFT, _BANNER_RIGHT, horizontal=True)
        canvas.alpha_composite(chip, (chip_x, chip_y))
        d = ImageDraw.Draw(canvas)
        d.rounded_rectangle((chip_x, chip_y, chip_x + chip_w - 1, chip_y + chip_h - 1), radius=chip_h // 2,
                            outline=hex_rgba(_BANNER_GOLD), width=3)
        self.fonts.draw(d, (cx, chip_y + chip_h / 2 - 1), OUTRO_CHIP, chip_size, (255, 255, 255, 255), bold=True, anchor="mm")

        # 2) 제목 2줄
        t1 = self._fit_size(OUTRO_TITLE1, 92, cw - 40)
        self._draw_title(d, cx, 288, OUTRO_TITLE1, t1, anchor="mt")
        t2 = self._fit_size(OUTRO_TITLE2, 94, cw - 30)
        self._draw_title(d, cx, 412, OUTRO_TITLE2, t2, anchor="mt")

        # 3) 운명당 안내 카드
        card_top, card_h = 592, 524
        card_x, card_w = left, cw
        cradius = 30
        shc = Image.new("RGBA", (card_w + 48, card_h + 48), (0, 0, 0, 0))
        ImageDraw.Draw(shc).rounded_rectangle((24, 34, 24 + card_w, 34 + card_h), radius=cradius, fill=(8, 26, 18, 140))
        canvas.alpha_composite(shc.filter(ImageFilter.GaussianBlur(9)), (card_x - 24, card_top - 24))
        card = _rounded_gradient(card_w, card_h, cradius, "#FFF6E4", "#FFF6E4")
        canvas.alpha_composite(card, (card_x, card_top))
        d = ImageDraw.Draw(canvas)
        d.rounded_rectangle((card_x, card_top, card_x + card_w - 1, card_top + card_h - 1), radius=cradius,
                            outline=hex_rgba(_BANNER_GOLD_DEEP), width=5)
        d.rounded_rectangle((card_x + 10, card_top + 10, card_x + card_w - 11, card_top + card_h - 11), radius=cradius - 7,
                            outline=(243, 210, 124, 130), width=2)
        # 카드 모서리 반짝이
        for sx, sy, sr in ((card_x + 54, card_top + 56, 18), (card_x + card_w - 58, card_top + 62, 14),
                           (card_x + 62, card_top + card_h - 58, 12), (card_x + card_w - 66, card_top + card_h - 60, 16)):
            self._draw_sparkle(d, sx, sy, sr, hex_rgba("#F3B24A"))

        brand_size = 128
        self.fonts.draw(d, (cx + 4, card_top + 116 + 6), OUTRO_BRAND, brand_size, (243, 210, 124, 190), bold=True, anchor="mm", stroke_extra=2)
        self.fonts.draw(d, (cx, card_top + 116), OUTRO_BRAND, brand_size, hex_rgba("#C4241B"), bold=True, anchor="mm", stroke_extra=2)
        # 구분선
        d.line([(card_x + 130, card_top + 204), (card_x + card_w - 130, card_top + 204)], fill=hex_rgba("#EAD2A2"), width=3)
        self.fonts.draw(d, (cx, card_top + 250), OUTRO_SUB, 46, hex_rgba("#1D2B5C"), bold=True, anchor="mm")
        # 주소 알약
        url_size = self._fit_size(OUTRO_URL, 46, card_w - 190, min_size=26)
        url_w = int(self.fonts.text_width(OUTRO_URL, url_size, bold=True) + 76)
        url_h = 82
        url_x = int(cx - url_w / 2)
        url_y = card_top + 310
        pill = _rounded_gradient(url_w, url_h, url_h // 2, "#0B3B2D", "#06251B")
        canvas.alpha_composite(pill, (url_x, url_y))
        d = ImageDraw.Draw(canvas)
        d.rounded_rectangle((url_x, url_y, url_x + url_w - 1, url_y + url_h - 1), radius=url_h // 2,
                            outline=hex_rgba(_BANNER_GOLD), width=3)
        self.fonts.draw(d, (cx, url_y + url_h / 2 - 1), OUTRO_URL, url_size, (255, 241, 201, 255), bold=True, anchor="mm")
        # 안내 문구
        g_size = self._fit_size(OUTRO_GUIDE, 48, card_w - 80)
        self.fonts.draw(d, (cx, card_top + 452), OUTRO_GUIDE, g_size, hex_rgba("#1D2B5C"), bold=True, anchor="mm")

        # 4) "내일 운세도 놓치지 마세요!"
        t3 = self._fit_size(OUTRO_LINE, 78, cw - 30)
        self._draw_title(d, cx, 1160, OUTRO_LINE, t3, anchor="mt")

        # 5) 정지 CTA 배너 "좋아요 · 구독 · 알림 설정"
        self._draw_cta_banner(canvas, d, 1294, 92, left + 40, right - 40, OUTRO_CTA, "", font_size=46, pouch=False)
        d = ImageDraw.Draw(canvas)

        # 6) 12띠 미니 아이콘 (2줄 × 6)
        self._draw_text_shadow(d, (cx, 1468), OUTRO_STRIP_LABEL, 34, hex_rgba("#FFF6E4"), shadow=(4, 26, 18, 200), off=(2, 3))
        icon_size = 92
        gap_x = 128
        rows = [self.day.fortunes[:6], self.day.fortunes[6:12]]
        base_y = 1524
        for r, row in enumerate(rows):
            for c, fortune in enumerate(row):
                ix = int(cx + (c - (len(row) - 1) / 2) * gap_x - icon_size / 2)
                iy = base_y + r * 104
                best = fortune.icon == "○"
                d.ellipse((ix - 5, iy - 5, ix + icon_size + 5, iy + icon_size + 5),
                          fill=(255, 246, 228, 240), outline=hex_rgba(_BANNER_GOLD if best else "#F3D27C"), width=5 if best else 3)
                canvas.alpha_composite(zodiac_icon(fortune.key, icon_size), (ix, iy))
        d = ImageDraw.Draw(canvas)
        # 하단 안내문 (하단 애니메이션 배너는 frame_at에서 합성)
        self._draw_notice(canvas, d, str(self.content.get("notice_text", "오늘과 내 띠의 전통 풀이 · 출생년도는 입춘 이후 기준")), legend=False)
        return canvas.convert("RGB")

    # ---- 프레임 ---------------------------------------------------------- #
    @staticmethod
    def _punch_zoom(frame: Image.Image, k: float) -> Image.Image:
        W, H = frame.size
        w2, h2 = int(round(W / k)), int(round(H / k))
        x0, y0 = (W - w2) // 2, (H - h2) // 2
        return frame.crop((x0, y0, x0 + w2, y0 + h2)).resize((W, H), Image.BILINEAR)

    def frame_at(self, index: int) -> Image.Image:
        t = index / self.fps
        H, B, O = self.hook_sec, self.board_sec, self.outro_sec
        xf = CROSSFADE_SEC

        if t < H - 1e-9:
            # 훅: 페이드인 + 0.22초 동안 살짝 다가오는 펀치 줌 + 금빛 글로우 맥박
            p_in = min(1.0, t / 0.22)
            frame = self.hook_frame if p_in >= 1.0 else Image.blend(self.hook_dark, self.hook_frame, smoothstep(p_in))
            if t < 0.22:
                frame = self._punch_zoom(frame, 1.0 + 0.06 * (1.0 - smoothstep(t / 0.22)))
            pulse = 0.5 - 0.5 * math.cos(2.0 * math.pi * t / 1.15)
            lvl = max(0, min(8, int(round(pulse * 8))))
            frame = frame.copy()
            frame.paste(self._hook_glow_levels[lvl], (0, self._hook_glow_y0), self._hook_glow_levels[lvl])
            remain = H - t
            if remain < xf:
                a = smoothstep(1.0 - remain / xf)
                frame = Image.blend(frame, self.board_base, a)
            return frame

        if t < H + B - 1e-9:
            tb = t - H
            k = min(self.n_rows - 1, int(tb // self.row_sec))
            local = tb - k * self.row_sec
            if local < self.up_sec:
                inten = smoothstep(local / max(1e-6, self.up_sec))
            elif self.row_sec - local < self.down_sec:
                inten = smoothstep((self.row_sec - local) / max(1e-6, self.down_sec))
            else:
                inten = 1.0
            frame = self.render_board_frame(k, inten)
            remain = B - tb
            if remain < xf:
                a = smoothstep(1.0 - remain / xf)
                frame = Image.blend(frame, self.outro38_frame, a)
            return self._paste_cta_banner(frame, t)

        return self._paste_cta_banner(self.outro38_frame.copy(), t)


__all__ = [
    "Hook38Renderer",
    "HOOK_SEC", "BOARD_SEC", "OUTRO_SEC", "TOTAL_SEC",
    "HOOK_NARRATION", "OUTRO_NARRATION",
]
