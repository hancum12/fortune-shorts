"""12띠 귀여운 동물 얼굴 아이콘을 Pillow 도형만으로 그린다 (외부 이미지/이모지 불필요).

100x100 좌표계로 설계한 뒤 4배 슈퍼샘플링하여 부드럽게 축소한다.
"""
from __future__ import annotations

import math
from functools import lru_cache

from PIL import Image, ImageDraw

_S = 4  # 슈퍼샘플 배율 (400x400으로 그린 뒤 축소)
OUT = (58, 40, 32, 255)        # 공통 진한 갈색 외곽선
EYE = (34, 24, 22, 255)
WHITE = (255, 255, 255, 255)
BLUSH = (247, 150, 165, 150)


def _w(width: float) -> int:
    return max(1, int(round(width * _S)))


def _draw_face(kind: str) -> Image.Image:
    img = Image.new("RGBA", (100 * _S, 100 * _S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def ell(cx: float, cy: float, rx: float, ry: float | None = None, fill=None, outline=OUT, width: float = 2.2):
        ry = rx if ry is None else ry
        d.ellipse(
            [(cx - rx) * _S, (cy - ry) * _S, (cx + rx) * _S, (cy + ry) * _S],
            fill=fill,
            outline=outline,
            width=_w(width) if outline is not None else 0,
        )

    def poly(pts, fill=None, outline=OUT, width: float = 2.2):
        scaled = [(x * _S, y * _S) for x, y in pts]
        d.polygon(scaled, fill=fill)
        if outline is not None:
            d.line(scaled + [scaled[0]], fill=outline, width=_w(width), joint="curve")

    def line(pts, fill=OUT, width: float = 2.2):
        d.line([(x * _S, y * _S) for x, y in pts], fill=fill, width=_w(width), joint="curve")

    def arc(cx, cy, rx, ry, start, end, fill=OUT, width: float = 2.0):
        d.arc(
            [(cx - rx) * _S, (cy - ry) * _S, (cx + rx) * _S, (cy + ry) * _S],
            start=start,
            end=end,
            fill=fill,
            width=_w(width),
        )

    def eyes(pts=((37, 51), (63, 51)), r: float = 4.6):
        for ex, ey in pts:
            ell(ex, ey, r, r, fill=EYE, outline=None)
            ell(ex - r * 0.32, ey - r * 0.35, r * 0.32, r * 0.32, fill=WHITE, outline=None)

    def blush(pts=((27, 63), (73, 63)), rx: float = 6.5, ry: float = 3.6):
        for bx, by in pts:
            ell(bx, by, rx, ry, fill=BLUSH, outline=None)

    def smile(cx: float, cy: float, w: float = 7, depth: float = 4):
        arc(cx - w / 2, cy, w / 2, depth, 20, 160, width=1.8)

    # ------------------------------------------------------------------ #
    if kind == "rat":  # 쥐
        for sx in (27, 73):
            ell(sx, 31, 17, fill=(196, 201, 212, 255))
            ell(sx, 32, 9.5, fill=(245, 170, 186, 255), outline=None)
        ell(50, 55, 30, 28, fill=(190, 195, 207, 255))
        blush()
        eyes()
        ell(50, 64, 4.8, 3.8, fill=(240, 140, 160, 255), width=1.3)
        line([(50, 68), (50, 72)])
        arc(45.5, 72, 4.5, 3.5, 10, 170, width=1.6)
        arc(54.5, 72, 4.5, 3.5, 10, 170, width=1.6)
        for sy in (60, 68):
            line([(31, sy + 2), (14, sy - 2)], width=1.3)
            line([(69, sy + 2), (86, sy - 2)], width=1.3)

    elif kind == "ox":  # 소
        # 뿔 (머리 위로 솟은 둥근 뿔)
        poly([(30, 36), (22, 22), (12, 14), (13, 24), (24, 40)], fill=(244, 228, 196, 255))
        poly([(70, 36), (78, 22), (88, 14), (87, 24), (76, 40)], fill=(244, 228, 196, 255))
        ell(17, 46, 10, 6.5, fill=(205, 150, 95, 255))
        ell(83, 46, 10, 6.5, fill=(205, 150, 95, 255))
        ell(50, 56, 30, 29, fill=(222, 165, 108, 255))
        ell(50, 30, 10, 6, fill=(128, 82, 46, 255), outline=None)
        ell(50, 69, 19, 12.5, fill=(250, 234, 214, 255))
        ell(43, 69, 2.4, 3.0, fill=(122, 74, 44, 255), outline=None)
        ell(57, 69, 2.4, 3.0, fill=(122, 74, 44, 255), outline=None)
        arc(50, 75, 6, 3.5, 20, 160, width=1.6)
        blush(((24, 64), (76, 64)), 5.5, 3.2)
        eyes(((37, 52), (63, 52)))

    elif kind == "tiger":  # 호랑이
        for sx in (25, 75):
            ell(sx, 25, 13, fill=(244, 156, 66, 255))
            ell(sx, 25, 6.5, fill=(250, 208, 164, 255), outline=None)
        ell(50, 56, 31, 29, fill=(246, 166, 72, 255))
        # 이마 줄무늬
        line([(43, 29), (46, 40)], width=3.4)
        line([(50, 27), (50, 40)], width=3.4)
        line([(57, 29), (54, 40)], width=3.4)
        # 볼 줄무늬
        line([(19, 52), (31, 54)], width=3.2)
        line([(20, 61), (32, 60)], width=3.2)
        line([(81, 52), (69, 54)], width=3.2)
        line([(80, 61), (68, 60)], width=3.2)
        ell(50, 69, 17, 11.5, fill=(255, 243, 224, 255), outline=None)
        poly([(45, 62), (55, 62), (50, 68)], fill=(126, 60, 46, 255), outline=OUT, width=1.4)
        line([(50, 68), (50, 72)], width=1.8)
        arc(45.5, 72, 4.5, 3.5, 10, 170, width=1.6)
        arc(54.5, 72, 4.5, 3.5, 10, 170, width=1.6)
        blush(((27, 64), (73, 64)), 5.5, 3.2)
        eyes(((37, 52), (63, 52)))

    elif kind == "rabbit":  # 토끼
        for ex in (39, 61):
            ell(ex, 24, 8, 21, fill=(253, 252, 250, 255))
            ell(ex, 25, 4.2, 15, fill=(248, 188, 202, 255), outline=None)
        ell(50, 61, 29, 26, fill=(253, 252, 250, 255))
        blush(((29, 66), (71, 66)), 5.5, 3.2)
        eyes(((38, 58), (62, 58)))
        ell(50, 67, 3.8, 2.8, fill=(240, 140, 160, 255), width=1.3)
        line([(50, 70), (50, 73)], width=1.6)
        arc(45.5, 73, 4.5, 3.2, 10, 170, width=1.5)
        arc(54.5, 73, 4.5, 3.2, 10, 170, width=1.5)

    elif kind == "dragon":  # 용
        # 갈기(금색 가시)
        for gx, gy, gr in ((24, 34, 8.5), (76, 34, 8.5), (18, 54, 8), (82, 54, 8), (25, 73, 7.5), (75, 73, 7.5)):
            ell(gx, gy, gr, fill=(236, 200, 116, 255))
        # 뿔
        poly([(35, 30), (32, 8), (46, 25)], fill=(226, 180, 96, 255))
        poly([(65, 30), (68, 8), (54, 25)], fill=(226, 180, 96, 255))
        ell(50, 56, 30, 28, fill=(126, 198, 124, 255))
        # 이마 비늘
        arc(50, 32, 9, 6, 200, 340, fill=(76, 140, 78, 255), width=1.8)
        arc(50, 40, 12, 7, 200, 340, fill=(76, 140, 78, 255), width=1.8)
        ell(50, 69, 16, 11, fill=(184, 230, 170, 255))
        ell(44, 68, 2.2, 2.6, fill=(60, 110, 62, 255), outline=None)
        ell(56, 68, 2.2, 2.6, fill=(60, 110, 62, 255), outline=None)
        arc(50, 75, 6, 3.2, 20, 160, width=1.6)
        # 콧수염
        line([(35, 68), (16, 62)], fill=(226, 180, 96, 255), width=2.0)
        line([(35, 74), (16, 78)], fill=(226, 180, 96, 255), width=2.0)
        line([(65, 68), (84, 62)], fill=(226, 180, 96, 255), width=2.0)
        line([(65, 74), (84, 78)], fill=(226, 180, 96, 255), width=2.0)
        blush(((28, 60), (72, 60)), 5, 3)
        eyes(((37, 51), (63, 51)))

    elif kind == "snake":  # 뱀
        ell(50, 84, 27, 10, fill=(146, 198, 98, 255))
        ell(50, 50, 29, 25, fill=(168, 214, 118, 255))
        # 머리 무늬
        ell(40, 32, 3.2, 2.4, fill=(200, 232, 158, 255), outline=None)
        ell(50, 28, 3.6, 2.6, fill=(200, 232, 158, 255), outline=None)
        ell(60, 32, 3.2, 2.4, fill=(200, 232, 158, 255), outline=None)
        blush(((29, 59), (71, 59)), 5, 3)
        eyes(((37, 49), (63, 49)))
        ell(43, 59, 1.8, 2.2, fill=(58, 100, 52, 255), outline=None)
        ell(57, 59, 1.8, 2.2, fill=(58, 100, 52, 255), outline=None)
        # 혀
        line([(50, 65), (50, 76)], fill=(224, 82, 78, 255), width=2.4)
        line([(50, 76), (45, 83)], fill=(224, 82, 78, 255), width=2.0)
        line([(50, 76), (55, 83)], fill=(224, 82, 78, 255), width=2.0)

    elif kind == "horse":  # 말
        poly([(29, 24), (31, 6), (43, 20)], fill=(180, 126, 86, 255))
        poly([(71, 24), (69, 6), (57, 20)], fill=(180, 126, 86, 255))
        ell(50, 20, 19, 12, fill=(94, 60, 38, 255))
        ell(50, 56, 28, 30, fill=(186, 132, 92, 255))
        ell(50, 31, 11, 7, fill=(94, 60, 38, 255), outline=None)
        ell(50, 75, 16, 12, fill=(232, 196, 164, 255))
        ell(45, 75, 2.2, 2.8, fill=(100, 66, 42, 255), outline=None)
        ell(55, 75, 2.2, 2.8, fill=(100, 66, 42, 255), outline=None)
        arc(50, 81, 6, 3.2, 20, 160, width=1.6)
        blush(((27, 64), (73, 64)), 5.5, 3.2)
        eyes(((37, 51), (63, 51)))

    elif kind == "goat":  # 양
        # 구름 같은 털
        bumps = []
        for i in range(12):
            ang = i * (360 / 12)
            bumps.append((50 + 27 * math.cos(math.radians(ang)), 48 + 24 * math.sin(math.radians(ang))))
        for bx, by in bumps:
            ell(bx, by, 11.5, fill=(255, 255, 255, 255))
        for bx, by in bumps:
            ell(bx, by, 9.6, fill=(255, 255, 255, 255), outline=None)
        ell(50, 48, 26, 24, fill=(255, 255, 255, 255), outline=None)
        # 얼굴
        ell(25, 57, 7, 4.5, fill=(248, 218, 204, 255))
        ell(75, 57, 7, 4.5, fill=(248, 218, 204, 255))
        ell(50, 62, 19, 17, fill=(248, 218, 204, 255))
        ell(50, 70, 9, 6, fill=(255, 236, 226, 255), outline=None)
        blush(((37, 67), (63, 67)), 4.2, 2.6)
        eyes(((41, 59), (59, 59)), r=4.0)
        arc(50, 74, 5, 3, 20, 160, width=1.6)

    elif kind == "monkey":  # 원숭이
        for sx in (17, 83):
            ell(sx, 53, 11.5, fill=(170, 114, 76, 255))
            ell(sx, 53, 6.2, fill=(236, 196, 162, 255), outline=None)
        ell(50, 53, 28, 28, fill=(170, 114, 76, 255))
        ell(50, 47, 20, 15, fill=(242, 208, 174, 255), outline=None)
        ell(50, 64, 17, 15, fill=(242, 208, 174, 255), outline=None)
        ell(48, 32, 4, 3, fill=(140, 90, 56, 255), outline=None)
        ell(54, 30, 3, 2.5, fill=(140, 90, 56, 255), outline=None)
        blush(((29, 64), (71, 64)), 5, 3)
        eyes(((40, 52), (60, 52)), r=4.2)
        ell(47, 63, 1.5, 2.0, fill=(110, 70, 44, 255), outline=None)
        ell(53, 63, 1.5, 2.0, fill=(110, 70, 44, 255), outline=None)
        arc(50, 69, 6.5, 3.8, 20, 160, width=1.7)

    elif kind == "rooster":  # 닭
        # 벼슬
        ell(40, 24, 8, fill=(226, 78, 66, 255))
        ell(50, 18, 9.5, fill=(226, 78, 66, 255))
        ell(60, 24, 8, fill=(226, 78, 66, 255))
        ell(50, 76, 5.5, 7.5, fill=(226, 78, 66, 255))
        ell(50, 55, 26, 27, fill=(255, 252, 244, 255))
        blush(((29, 62), (71, 62)), 5, 3)
        eyes(((38, 51), (62, 51)), r=4.2)
        poly([(43, 60), (57, 60), (50, 71)], fill=(244, 170, 66, 255))
        line([(43, 60), (57, 60)], width=1.8)
        ell(50, 66, 4, 2, fill=(255, 236, 200, 255), outline=None)

    elif kind == "dog":  # 개
        ell(21, 48, 10.5, 18, fill=(140, 92, 62, 255))
        ell(79, 48, 10.5, 18, fill=(140, 92, 62, 255))
        ell(50, 55, 28, 28, fill=(222, 168, 116, 255))
        ell(38, 50, 10, 9, fill=(190, 132, 86, 255), outline=None)
        ell(50, 69, 16, 12, fill=(246, 226, 206, 255))
        ell(50, 64, 5.2, 4.2, fill=(58, 40, 34, 255), outline=None)
        line([(50, 68), (50, 72)], width=1.8)
        arc(45.5, 73, 4.5, 3.5, 10, 170, width=1.6)
        arc(54.5, 73, 4.5, 3.5, 10, 170, width=1.6)
        blush(((27, 63), (73, 63)), 5, 3)
        eyes(((63, 51),))  # 한쪽 눈은 반점 위
        ell(38, 51, 4.6, 4.6, fill=EYE, outline=None)
        ell(36.5, 49.4, 1.5, 1.5, fill=WHITE, outline=None)

    elif kind == "pig":  # 돼지
        poly([(22, 27), (38, 17), (37, 40)], fill=(247, 186, 198, 255))
        poly([(78, 27), (62, 17), (63, 40)], fill=(247, 186, 198, 255))
        ell(50, 55, 30, 28, fill=(248, 188, 200, 255))
        ell(50, 64, 13.5, 10.5, fill=(243, 150, 170, 255))
        ell(45.5, 64, 2.2, 3.2, fill=(182, 92, 116, 255), outline=None)
        ell(54.5, 64, 2.2, 3.2, fill=(182, 92, 116, 255), outline=None)
        blush(((26, 60), (74, 60)), 5.5, 3.4)
        eyes(((36, 47), (64, 47)), r=4.2)

    # ================================================================== #
    # 🇺🇸 미국 12별자리 (Western Zodiac) — 웹 Canvas(drawZodiacIcon)와 같은 좌표/색
    # ================================================================== #
    elif kind == "aries":  # 양 — 둥글게 말린 뿔
        arc(22, 46, 15, 17, 60, 300, fill=(216, 170, 92, 255), width=7.5)
        arc(78, 46, 15, 17, 240, 480, fill=(216, 170, 92, 255), width=7.5)
        arc(22, 46, 7, 8, 70, 290, fill=(176, 128, 58, 255), width=2.4)
        arc(78, 46, 7, 8, 250, 470, fill=(176, 128, 58, 255), width=2.4)
        ell(27, 60, 8, 5, fill=(250, 222, 200, 255))
        ell(73, 60, 8, 5, fill=(250, 222, 200, 255))
        ell(50, 58, 21, 20, fill=(255, 238, 220, 255))
        for wx, wy, wr in ((38, 40, 9), (62, 40, 9), (50, 35, 10), (44, 44, 8.5), (56, 44, 8.5)):
            ell(wx, wy, wr, fill=(252, 248, 240, 255), width=2.0)
        ell(50, 43, 14, 7.5, fill=(252, 248, 240, 255), outline=None)
        eyes(((42, 60), (58, 60)))
        ell(50, 68, 4.2, 3.2, fill=(240, 150, 165, 255), width=1.2)
        line([(50, 71), (50, 73)], width=1.5)
        arc(46, 74, 4, 3, 10, 170, width=1.5)
        arc(54, 74, 4, 3, 10, 170, width=1.5)
        blush(((31, 68), (69, 68)), 5, 3)

    elif kind == "taurus":  # 황소 — 뿔과 금빛 코링
        poly([(30, 32), (20, 18), (8, 10), (12, 24), (26, 40)], fill=(244, 228, 196, 255))
        poly([(70, 32), (80, 18), (92, 10), (88, 24), (74, 40)], fill=(244, 228, 196, 255))
        ell(16, 50, 9, 6, fill=(206, 150, 110, 255))
        ell(84, 50, 9, 6, fill=(206, 150, 110, 255))
        ell(50, 56, 29, 28, fill=(186, 132, 90, 255))
        ell(50, 30, 9, 5.5, fill=(120, 78, 46, 255), outline=None)
        ell(50, 68, 19, 12.5, fill=(250, 236, 218, 255))
        ell(43, 67, 2.5, 3.1, fill=(122, 74, 44, 255), outline=None)
        ell(57, 67, 2.5, 3.1, fill=(122, 74, 44, 255), outline=None)
        arc(50, 73, 6, 3.2, 20, 160, width=1.6)
        ell(50, 83, 6.5, 6.5, fill=None, outline=(244, 200, 105, 255), width=2.4)
        blush(((25, 62), (75, 62)), 5.4, 3.1)
        eyes(((37, 54), (63, 54)))

    elif kind == "gemini":  # 쌍둥이 — 두 얼굴
        for cx_, hair in ((33, (146, 190, 232, 255)), (67, (244, 172, 188, 255))):
            ell(cx_, 52, 21, 22, fill=(255, 240, 226, 255))
            arc(cx_, 50, 21, 22, 180, 360, fill=hair, width=9)
            ell(cx_, 56, 3.4, 4.0, fill=EYE, outline=None)
            ell(cx_ - 1.1, 54.6, 1.1, 1.1, fill=WHITE, outline=None)
            arc(cx_, 63, 5, 3, 20, 160, width=1.7)
            ell(cx_ - 11, 63, 4, 2.4, fill=BLUSH, outline=None)
            ell(cx_ + 11, 63, 4, 2.4, fill=BLUSH, outline=None)
        poly([(50, 12), (55, 21), (50, 30), (45, 21)], fill=(244, 200, 105, 255))

    elif kind == "cancer":  # 게 — 집게발과 눈두덩
        for sx in (-1, 1):
            for x0_, y0_, x1_, y1_ in ((36, 72, 24, 84), (43, 76, 36, 90)):
                line([(50 + sx * (x0_ - 50), y0_), (50 + sx * (x1_ - 50), y1_)], fill=(206, 92, 70, 255), width=3.0)
        for sx in (-1, 1):
            line([(50 + sx * 17, 52), (50 + sx * 26, 40)], fill=(206, 92, 70, 255), width=4.5)
            ell(50 + sx * 30, 34, 10, 12, fill=(240, 120, 96, 255))
            poly([(50 + sx * 35, 24), (50 + sx * 43, 30), (50 + sx * 37, 37)], fill=(240, 120, 96, 255), width=2.0)
            poly([(50 + sx * 28, 24), (50 + sx * 21, 30), (50 + sx * 27, 36)], fill=(240, 120, 96, 255), width=2.0)
        ell(50, 60, 23, 17, fill=(240, 120, 96, 255))
        for sx in (-1, 1):
            line([(50 + sx * 8, 48), (50 + sx * 8, 40)], fill=(206, 92, 70, 255), width=3.0)
            ell(50 + sx * 8, 36, 6.2, 6.2, fill=WHITE)
            ell(50 + sx * 8 + sx * 0.6, 37, 2.6, 2.8, fill=EYE, outline=None)
        arc(50, 64, 8, 4, 20, 160, width=1.8)
        blush(((36, 67), (64, 67)), 4.5, 2.6)

    elif kind == "leo":  # 사자 — 황금 갈기
        for i in range(12):
            ang = i * 30
            bx = 50 + 30 * math.cos(math.radians(ang))
            by = 50 + 30 * math.sin(math.radians(ang))
            ell(bx, by, 12, fill=(234, 148, 56, 255), width=2.0)
        ell(50, 50, 29, 29, fill=(234, 148, 56, 255))
        for sx in (-1, 1):
            ell(50 + sx * 17, 36, 7.5, fill=(250, 208, 120, 255))
            ell(50 + sx * 17, 36, 3.8, fill=(240, 150, 130, 255), outline=None)
        ell(50, 54, 20, 19, fill=(250, 204, 118, 255))
        ell(50, 64, 11, 8, fill=(255, 240, 214, 255), outline=None)
        poly([(46, 60), (54, 60), (50, 66)], fill=(140, 74, 46, 255), outline=OUT, width=1.3)
        line([(50, 66), (50, 70)], width=1.7)
        arc(46, 71, 4, 3, 10, 170, width=1.5)
        arc(54, 71, 4, 3, 10, 170, width=1.5)
        eyes(((41, 52), (59, 52)), r=4.2)
        for sx in (-1, 1):
            line([(50 + sx * 15, 66), (50 + sx * 27, 63)], width=1.2)
            line([(50 + sx * 15, 69), (50 + sx * 27, 72)], width=1.2)

    elif kind == "virgo":  # 처녀 — 초록 머리와 밀 이삭
        ell(50, 55, 27, 29, fill=(124, 176, 142, 255))
        ell(50, 56, 19, 20, fill=(255, 238, 220, 255))
        ell(50, 40, 20, 11, fill=(124, 176, 142, 255))
        ell(38, 47, 6, 10, fill=(124, 176, 142, 255), outline=None)
        ell(62, 47, 6, 10, fill=(124, 176, 142, 255), outline=None)
        eyes(((42, 57), (58, 57)), r=4.2)
        for sx in (-1, 1):
            line([(50 + sx * 8 - 3, 53), (50 + sx * 8 - 4.5, 51)], width=1.3)
            line([(50 + sx * 8 + 3, 53), (50 + sx * 8 + 4.5, 51)], width=1.3)
        ell(50, 65, 3.6, 2.8, fill=(240, 150, 165, 255), width=1.2)
        arc(50, 71, 5, 3, 20, 160, width=1.6)
        blush(((33, 65), (67, 65)), 5, 3)
        line([(83, 84), (77, 44)], fill=(176, 140, 62, 255), width=2.4)
        for gy in (52, 60, 68):
            ell(73.5, gy, 4.4, 2.6, fill=(238, 198, 104, 255), width=1.4)
            ell(80.5, gy, 4.4, 2.6, fill=(238, 198, 104, 255), width=1.4)
        ell(77, 43, 4.2, 3.2, fill=(238, 198, 104, 255), width=1.4)

    elif kind == "libra":  # 천칭 — 황금 저울
        ell(50, 86, 20, 5.5, fill=(238, 198, 104, 255))
        line([(50, 86), (50, 30)], fill=(196, 148, 62, 255), width=6.0)
        line([(50, 86), (50, 30)], fill=(244, 202, 112, 255), width=3.4)
        ell(50, 25, 6.5, 6.5, fill=(244, 202, 112, 255))
        line([(17, 32), (83, 32)], fill=(196, 148, 62, 255), width=6.0)
        line([(17, 32), (83, 32)], fill=(244, 202, 112, 255), width=3.4)
        for sx in (-1, 1):
            px = 50 + sx * 33
            for dx in (-9, 9):
                line([(px, 33), (px + dx, 52)], fill=(176, 128, 58, 255), width=1.8)
            ell(px, 55, 15, 6.5, fill=(248, 214, 132, 255), width=2.0)
            arc(px, 54, 13, 5, 0, 180, fill=(176, 128, 58, 255), width=1.6)

    elif kind == "scorpio":  # 전갈 — 보라빛 몸통과 말린 꼬리
        body = (148, 108, 188, 255)
        dark = (104, 72, 142, 255)
        for sx in (-1, 1):
            for y0_, x1_, y1_ in ((54, 24, 62), (62, 20, 72), (70, 24, 82)):
                line([(50 + sx * 12, y0_), (50 + sx * x1_, y1_)], fill=dark, width=2.6)
        for sx in (-1, 1):
            line([(50 + sx * 10, 46), (50 + sx * 24, 34)], fill=dark, width=4.6)
            ell(50 + sx * 29, 29, 9, 8.5, fill=body)
            poly([(50 + sx * 36, 22), (50 + sx * 42, 30), (50 + sx * 33, 30)], fill=body, width=2.0)
        ell(50, 78, 8, 7.5, fill=body)
        ell(50, 66, 11, 10, fill=body)
        ell(50, 52, 14, 12.5, fill=body)
        line([(57, 78), (74, 80), (84, 68), (80, 54)], fill=dark, width=7.0)
        line([(57, 78), (74, 80), (84, 68), (80, 54)], fill=body, width=4.2)
        poly([(80, 54), (74, 44), (86, 48)], fill=(232, 96, 84, 255), width=1.8)
        ell(45, 49, 2.2, 2.6, fill=EYE, outline=None)
        ell(55, 49, 2.2, 2.6, fill=EYE, outline=None)
        arc(50, 55, 5, 2.8, 20, 160, width=1.5)

    elif kind == "sagittarius":  # 사수 — 활과 화살
        arc(42, 50, 26, 36, 295, 65, fill=(176, 120, 66, 255), width=7.0)
        arc(42, 50, 26, 36, 295, 65, fill=(224, 170, 96, 255), width=3.6)
        line([(53, 17), (53, 83)], fill=(120, 84, 52, 255), width=1.8)
        line([(18, 82), (82, 28)], fill=(196, 148, 62, 255), width=5.0)
        line([(18, 82), (82, 28)], fill=(244, 202, 112, 255), width=2.6)
        poly([(86, 24), (72, 26), (80, 36), (84, 30)], fill=(232, 96, 84, 255))
        poly([(16, 84), (30, 80), (24, 70), (14, 76)], fill=(232, 96, 84, 255))

    elif kind == "capricorn":  # 염소자리 — 염소 머리와 물고기 꼬리
        ell(46, 78, 24, 12, fill=(96, 168, 204, 255))
        poly([(66, 78), (88, 66), (84, 90)], fill=(96, 168, 204, 255))
        arc(42, 78, 8, 5, 200, 340, fill=(196, 232, 246, 255), width=1.6)
        arc(52, 80, 8, 5, 200, 340, fill=(196, 232, 246, 255), width=1.6)
        arc(37, 22, 11, 11, 160, 420, fill=(204, 168, 112, 255), width=5.2)
        arc(63, 22, 11, 11, 120, 380, fill=(204, 168, 112, 255), width=5.2)
        ell(24, 42, 9, 5.5, fill=(244, 232, 214, 255))
        ell(76, 42, 9, 5.5, fill=(244, 232, 214, 255))
        ell(50, 42, 21, 20, fill=(250, 242, 228, 255))
        poly([(45, 58), (55, 58), (50, 72)], fill=(212, 204, 190, 255), width=1.8)
        ell(45, 50, 2.4, 2.8, fill=EYE, outline=None)
        ell(55, 50, 2.4, 2.8, fill=EYE, outline=None)
        ell(50, 55, 4.0, 3.0, fill=(240, 160, 170, 255), width=1.2)
        arc(46, 60, 4, 2.8, 10, 170, width=1.5)
        arc(54, 60, 4, 2.8, 10, 170, width=1.5)
        blush(((30, 52), (70, 52)), 4.8, 2.8)

    elif kind == "aquarius":  # 물병자리 — 물을 붓는 항아리와 물결
        blue = (110, 174, 222, 255)
        dark = (62, 118, 172, 255)
        arc(28, 42, 10, 12, 90, 270, fill=dark, width=4.4)
        arc(72, 42, 10, 12, 270, 450, fill=dark, width=4.4)
        ell(50, 52, 21, 23, fill=blue)
        d.rounded_rectangle((41 * _S, 24 * _S, 59 * _S, 36 * _S), radius=4 * _S, fill=blue, outline=OUT, width=_w(2.2))
        ell(50, 23, 12, 4.5, fill=(196, 228, 248, 255))
        arc(44, 48, 8, 5, 190, 350, fill=(206, 234, 250, 255), width=1.8)
        arc(56, 56, 8, 5, 190, 350, fill=(206, 234, 250, 255), width=1.8)
        arc(44, 64, 8, 5, 190, 350, fill=(206, 234, 250, 255), width=1.8)
        for wy in (82, 90):
            for wx0 in (20, 44, 68):
                arc(wx0, wy - 3, 12, 5, 20, 160, fill=(110, 174, 222, 255), width=3.2)
        for dx_, dy_, dr in ((84, 60, 3.4), (88, 72, 2.4), (14, 68, 2.8)):
            ell(dx_, dy_, dr, fill=(110, 174, 222, 255), outline=None)

    elif kind == "pisces":  # 물고기자리 — 마주 보는 두 물고기
        poly([(12, 34), (28, 24), (28, 44)], fill=(110, 174, 222, 255))
        ell(42, 34, 19, 11, fill=(110, 174, 222, 255))
        ell(54, 32, 2.6, 2.6, fill=EYE, outline=None)
        ell(53.3, 31.1, 0.9, 0.9, fill=WHITE, outline=None)
        arc(42, 34, 7, 5, 30, 150, fill=(206, 234, 250, 255), width=1.6)
        poly([(88, 66), (72, 56), (72, 76)], fill=(244, 166, 188, 255))
        ell(58, 66, 19, 11, fill=(244, 166, 188, 255))
        ell(46, 64, 2.6, 2.6, fill=EYE, outline=None)
        ell(45.3, 63.1, 0.9, 0.9, fill=WHITE, outline=None)
        arc(58, 66, 7, 5, 30, 150, fill=(255, 224, 232, 255), width=1.6)
        ell(76, 34, 3.2, 3.2, fill=None, outline=(110, 174, 222, 255), width=1.6)
        ell(82, 44, 2.2, 2.2, fill=None, outline=(110, 174, 222, 255), width=1.6)
        ell(22, 62, 2.8, 2.8, fill=None, outline=(244, 166, 188, 255), width=1.6)
    else:
        raise ValueError(f"알 수 없는 띠 아이콘 종류: {kind}")

    return img.resize((100, 100), Image.LANCZOS) if False else img


@lru_cache(maxsize=128)
def zodiac_icon(kind: str, size: int = 64) -> Image.Image:
    """띠 동물 얼굴 아이콘(RGBA)을 size x size로 반환한다."""
    big = _draw_face(kind)
    return big.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":  # 미리보기용: icons.py 를 직접 실행하면 모든 아이콘 시트를 저장
    sheet = Image.new("RGBA", (6 * 110, 4 * 110), (255, 244, 220, 255))
    kinds = [
        "rat", "ox", "tiger", "rabbit", "dragon", "snake",
        "horse", "goat", "monkey", "rooster", "dog", "pig",
        "aries", "taurus", "gemini", "cancer", "leo", "virgo",
        "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces",
    ]
    for i, k in enumerate(kinds):
        sheet.alpha_composite(zodiac_icon(k, 96), (10 + (i % 6) * 110, 6 + (i // 6) * 110))
    sheet.convert("RGB").save("/tmp/zodiac_icons_sheet.png")
    print("saved /tmp/zodiac_icons_sheet.png")
