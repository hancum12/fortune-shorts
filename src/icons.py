"""12띠 귀여운 동물 얼굴 아이콘을 Pillow 도형만으로 그린다 (외부 이미지/이모지 불필요).

100x100 좌표계로 설계한 뒤 4배 슈퍼샘플링하여 부드럽게 축소한다.
"""
from __future__ import annotations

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
        import math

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
    else:
        raise ValueError(f"알 수 없는 띠 아이콘 종류: {kind}")

    return img.resize((100, 100), Image.LANCZOS) if False else img


@lru_cache(maxsize=128)
def zodiac_icon(kind: str, size: int = 64) -> Image.Image:
    """띠 동물 얼굴 아이콘(RGBA)을 size x size로 반환한다."""
    big = _draw_face(kind)
    return big.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":  # 미리보기용: icons.py 를 직접 실행하면 모든 아이콘 시트를 저장
    sheet = Image.new("RGBA", (6 * 110, 2 * 110), (255, 244, 220, 255))
    kinds = ["rat", "ox", "tiger", "rabbit", "dragon", "snake", "horse", "goat", "monkey", "rooster", "dog", "pig"]
    for i, k in enumerate(kinds):
        sheet.alpha_composite(zodiac_icon(k, 96), (10 + (i % 6) * 110, 6 + (i // 6) * 110))
    sheet.convert("RGB").save("/tmp/zodiac_icons_sheet.png")
    print("saved /tmp/zodiac_icons_sheet.png")
