"""Render 1080x1920 child-friendly subtitle/title/badge overlays for the Sullivan 90s block-toy short."""
import json, os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
ROOT = "/workspace/work_sullivan_block"
FONT_PATH = f"{ROOT}/fonts/Jua-Regular.ttf"
OUT = f"{ROOT}/overlays"
os.makedirs(OUT, exist_ok=True)

IVORY = (255, 250, 238, 255)
YELLOW = (255, 214, 102, 255)
MINT = (140, 242, 200, 255)
DARK = (26, 18, 10, 210)
SUB_CY = 1632
REVEAL_CY = 1588

tl = json.load(open(f"{ROOT}/timeline.json"))
LINES = {L["key"]: L for L in tl["lines"]}

# (key, off0, off1, lines, highlights_per_line, style)
CARDS = [
    ("s1a", 0.00, 3.16, ["반짝반짝,", "장난감 같은 작은 마을."], [[("반짝반짝", YELLOW)], [("장난감 같은", YELLOW)]], "sub"),
    ("s1b", 0.00, 1.72, ["이 소녀는 누구일까요?"], [[("누구", YELLOW)]], "sub"),
    ("s2a", 0.00, 4.28, ["1876년, 엄마를 잃고", "아빠와 헤어진 열 살 애니는"], [[("1876년", MINT)], [("열 살 애니", YELLOW)]], "sub"),
    ("s2a", 4.28, 7.31, ["동생 지미와 벽돌집에 왔어요."], [[("지미", MINT), ("벽돌집", YELLOW)]], "sub"),
    ("s2b", 0.00, 2.07, ["하지만 지미마저", "하늘나라로 떠나고,"], [[("지미", MINT)], [("하늘나라", YELLOW)]], "sub"),
    ("s2b", 2.55, 5.09, ["애니는 혼자 남았어요."], [[("혼자", YELLOW)]], "sub"),
    ("s3a", 0.00, 3.79, ["그때, 다정한 매기 이모가", "애니를 꼬옥 안아 주었어요."], [[("매기 이모", MINT)], [("꼬옥", YELLOW)]], "sub"),
    ("s3b", 0.00, 2.85, ["작은 도서관에서 친구들이", "책을 읽어 주자,"], [[("도서관", YELLOW)], []], "sub"),
    ("s3b", 2.85, 4.92, ["애니의 눈이 반짝였어요."], [[("반짝", YELLOW)]], "sub"),
    ("s4a", 0.00, 3.46, ["어느 날, 앞이 보이지 않는", "친구가 속삭였어요."], [[], [("속삭였어요", YELLOW)]], "sub"),
    ("s4F", 0.00, 2.53, ["“눈이 안 보여도 공부할 수 있는", "학교가 있대!”"], [[], [("학교", MINT)]], "dialog"),
    ("s4b", 0.00, 2.09, ["그 순간, 애니 머릿속에 반짝!"], [[("반짝", YELLOW)]], "sub"),
    ("s4b", 2.09, 3.97, ["노란 별이 떠올랐어요."], [[("노란 별", YELLOW)]], "sub"),
    ("s5a", 0.00, 4.91, ["1880년, 양복 입은 아저씨들이", "집을 둘러보러 왔어요."], [[("1880년", MINT)], []], "sub"),
    ("s5b", 0.00, 3.17, ["돌아가려는 순간,", "열네 살 애니가 용기를 냈어요."], [[], [("용기", YELLOW)]], "sub"),
    ("s6a", 0.00, 1.12, ["문이 닫히기 직전!"], [[("직전", YELLOW)]], "sub"),
    ("s6a", 1.12, 4.14, ["애니가 손을 번쩍 들고", "외쳤습니다!"], [[("번쩍", YELLOW)], []], "sub"),
    ("s6A", 0.00, 1.98, ["“저, 학교에 가고 싶습니다!”"], [[("학교", MINT)]], "dialog_big"),
    ("s6b", 0.00, 3.47, ["깜짝 놀란 아저씨들은,", "이내 따뜻하게 웃어 주었어요."], [[], [("따뜻하게", YELLOW)]], "sub"),
    ("s7a", 0.00, 2.30, ["꿈에 그리던 퍼킨스 맹학교에", "들어간 애니는,"], [[("퍼킨스 맹학교", MINT)], []], "sub"),
    ("s7a", 2.30, 4.65, ["누구보다 열심히 공부했어요!"], [[("열심히", YELLOW)]], "sub"),
    ("s7b", 0.00, 3.29, ["스무 살, 졸업 모자를 쓰고", "수석으로 졸업!"], [[], [("수석", YELLOW)]], "sub"),
    ("s8a", 0.00, 5.17, ["1887년, 편지 한 통을 받은 애니는", "마당으로 걸어갔어요."], [[("1887년", MINT)], [("마당", YELLOW)]], "sub"),
    ("s8b", 0.00, 2.28, ["일곱 살 아이의 손을", "잡아 주었지요."], [[("일곱 살 아이", YELLOW)], []], "sub"),
    ("s8c", 0.00, 3.68, ["시원한 물이 손에 닿자,", "아이가 환하게 웃었어요!"], [[("시원한 물", MINT)], [("환하게", YELLOW)]], "sub"),
    ("s8d", 0.00, 4.35, ["그 아이는 헬렌 켈러,", "이 소녀는 앤 설리번 선생님이었습니다!"], [[("헬렌 켈러", YELLOW)], [("앤 설리번", MINT)]], "reveal"),
]
STYLE_BASE = {"sub": 68, "dialog": 68, "dialog_big": 80, "reveal": 68}
STYLE_MAXW = {"sub": 960, "dialog": 960, "dialog_big": 980, "reveal": 930}
MAX_GAP = {"sub": 0.10, "dialog": 0.16, "dialog_big": 0.18, "reveal": 0.18}


def text_w(font, s, spacing=0):
    return font.getlength(s) + spacing * max(0, len(s) - 1)


def rich_colors(text, spans, base):
    cols = [base] * len(text)
    for sub, col in spans:
        start = 0
        while True:
            j = text.find(sub, start)
            if j < 0:
                break
            for k in range(j, j + len(sub)):
                cols[k] = col
            start = j + len(sub)
    return cols


def draw_rich(d, x, y, text, spans, font, base_fill, spacing=0, stroke=3, stroke_fill=DARK):
    cols = rich_colors(text, spans, base_fill)
    cx = x
    for ch, c in zip(text, cols):
        d.text((cx, y), ch, font=font, fill=c, stroke_width=stroke, stroke_fill=stroke_fill)
        cx += font.getlength(ch) + spacing


def build_card(idx, key, off0, off1, lines, hls, style):
    size = STYLE_BASE[style]
    maxw = STYLE_MAXW[style]
    while size > 42:
        font = ImageFont.truetype(FONT_PATH, size)
        if max(text_w(font, t, -1) for t in lines) <= maxw:
            break
        size -= 2
    font = ImageFont.truetype(FONT_PATH, size)
    spacing = -1 if size >= 60 else 0
    line_h = int(size * 1.24)
    total_h = line_h * len(lines)
    widths = [text_w(font, t, spacing) for t in lines]
    pad_x, pad_y = 40, 20
    box_w = int(max(widths) + pad_x * 2)
    box_h = int(total_h + pad_y * 2 - size * 0.18)
    cx = W // 2
    cy = REVEAL_CY if style == "reveal" else SUB_CY

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # shadow
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([cx - box_w // 2, cy - box_h // 2 + 8, cx + box_w // 2, cy + box_h // 2 + 8],
                         radius=34, fill=(0, 0, 0, 160))
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    img.alpha_composite(sh)

    d = ImageDraw.Draw(img)
    if style == "reveal":
        fill = (24, 15, 8, 182)
        outline = (255, 214, 102, 225)
        ow = 4
    else:
        fill = (18, 14, 10, 138)
        outline = (255, 255, 255, 40)
        ow = 2
    d.rounded_rectangle([cx - box_w // 2, cy - box_h // 2, cx + box_w // 2, cy + box_h // 2],
                        radius=34, fill=fill, outline=outline, width=ow)

    if style in ("dialog", "dialog_big"):
        base_fill = YELLOW
        stroke_fill = (48, 26, 6, 220)
    else:
        base_fill = IVORY
        stroke_fill = DARK

    y0 = cy - total_h // 2 + int(size * 0.05)
    for i, t in enumerate(lines):
        x = cx - widths[i] / 2
        draw_rich(d, x, y0 + i * line_h, t, hls[i], font, base_fill, spacing=spacing,
                  stroke=3 if size < 72 else 4, stroke_fill=stroke_fill)

    if style == "reveal":
        # little twinkling stars at both corners of the box
        for (sx, sy, r) in [(cx - box_w // 2 - 8, cy - box_h // 2 - 2, 16), (cx + box_w // 2 + 8, cy + box_h // 2 + 4, 14),
                            (cx - box_w // 2 + 6, cy + box_h // 2 + 2, 11), (cx + box_w // 2 - 4, cy - box_h // 2 - 4, 12)]:
            d.polygon(star_poly(sx, sy, r), fill=(255, 224, 130, 240))

    fn = f"sub_{idx:02d}.png"
    img.save(f"{OUT}/{fn}")
    return fn, size, [int(w) for w in widths], (int(box_w), int(box_h))


def star_poly(cx, cy, r, inner=0.45, rot=-90):
    pts = []
    for i in range(10):
        ang = math.radians(rot + i * 36)
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    return pts


def add_shadow_text(img, xy, text, font, fill, spacing=0, stroke=0, stroke_fill=None, shadow_blur=10, shadow_off=(0, 5),
                    shadow_alpha=190):
    w = text_w(font, text, spacing)
    x = xy[0] - w / 2
    y = xy[1]
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    cxx = x + shadow_off[0]
    for ch in text:
        sd.text((cxx, y + shadow_off[1]), ch, font=font, fill=(0, 0, 0, shadow_alpha), stroke_width=max(stroke, 2),
                stroke_fill=(0, 0, 0, shadow_alpha))
        cxx += font.getlength(ch) + spacing
    sh = sh.filter(ImageFilter.GaussianBlur(shadow_blur))
    img.alpha_composite(sh)
    d = ImageDraw.Draw(img)
    cxx = x
    for ch in text:
        d.text((cxx, y), ch, font=font, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
        cxx += font.getlength(ch) + spacing


def title_png():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # top small yellow pill: 반전 실화!
    f1 = ImageFont.truetype(FONT_PATH, 62)
    t1 = "반전 실화!"
    w1 = text_w(f1, t1, 1)
    pill_w, pill_h = int(w1 + 96), 96
    px0, py0 = W // 2 - pill_w // 2, 150
    # shadow
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([px0, py0 + 6, px0 + pill_w, py0 + pill_h + 6], radius=48, fill=(0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(12))
    img.alpha_composite(sh)
    d.rounded_rectangle([px0, py0, px0 + pill_w, py0 + pill_h], radius=48, fill=(255, 214, 102, 250),
                        outline=(255, 246, 214, 255), width=4)
    # little star on each side inside the pill
    d.polygon(star_poly(px0 + 38, py0 + pill_h // 2, 19), fill=(96, 60, 16, 255))
    d.polygon(star_poly(px0 + pill_w - 38, py0 + pill_h // 2, 19), fill=(96, 60, 16, 255))
    d.text((W // 2 - w1 / 2, py0 + 10), t1, font=f1, fill=(84, 50, 12, 255), spacing=1)

    # main line
    f2 = ImageFont.truetype(FONT_PATH, 108)
    t2 = "이 소녀는 누구?"
    add_shadow_text(img, (W // 2, py0 + pill_h + 26), t2, f2, (255, 251, 240, 255), spacing=1, stroke=7,
                    stroke_fill=(62, 36, 10, 235), shadow_blur=12, shadow_off=(0, 6), shadow_alpha=200)
    img.save(f"{OUT}/title.png")


def badge_png(text, fname):
    f = ImageFont.truetype(FONT_PATH, 56)
    tw = text_w(f, text, 1)
    bw = int(tw + 92 + 56)  # word + star + paddings
    bh = 92
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    x0, y0 = 54, 168
    sd.rounded_rectangle([x0, y0 + 6, x0 + bw, y0 + bh + 6], radius=46, fill=(0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(12))
    img.alpha_composite(sh)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=46, fill=(255, 220, 126, 248),
                        outline=(255, 248, 222, 255), width=4)
    d.polygon(star_poly(x0 + 50, y0 + bh // 2, 20), fill=(120, 72, 18, 255))
    d.text((x0 + 84, y0 + 8), text, font=f, fill=(78, 46, 12, 255), spacing=1)
    img.save(f"{OUT}/{fname}")


def main():
    manifest = []
    last_card_for = {}
    rendered = []
    for idx, (key, off0, off1, lines, hls, style) in enumerate(CARDS):
        L = LINES[key]
        fn, size, widths, box = build_card(idx, key, off0, off1, lines, hls, style)
        rendered.append((key, size, widths, box, style))
        t0 = L["start"] + off0 - (0.06 if off0 == 0 else 0.0)
        t1 = L["start"] + off1 + MAX_GAP[style]
        manifest.append({"type": style, "key": key, "file": fn, "t0": round(max(0, t0), 3), "t1": round(t1, 3)})
    # tidy transitions: a card that ends after next card's t0 -> clip; reveal holds to 89.6
    for i, m in enumerate(manifest):
        if m["type"] == "reveal":
            m["t1"] = 89.65
        if i + 1 < len(manifest):
            nxt = manifest[i + 1]
            if m["t1"] > nxt["t0"] and nxt["type"] != "reveal":
                # same-line split: next starts exactly at this end
                if nxt["t0"] < m["t1"]:
                    nxt["t0"] = m["t1"]
    # title & badges
    title_png()
    manifest.append({"type": "title", "key": "title", "file": "title.png", "t0": 0.30, "t1": 6.15})
    for text, fname, t0, t1 in [("1876년", "badge_1876.png", 7.15, 20.05),
                                ("1880년", "badge_1880.png", 41.02, 49.58),
                                ("1887년", "badge_1887.png", 69.75, 89.55)]:
        badge_png(text, fname)
        manifest.append({"type": "badge", "key": fname, "file": fname, "t0": t0, "t1": t1})
    manifest.sort(key=lambda m: m["t0"])
    json.dump(manifest, open(f"{OUT}/manifest.json", "w"), ensure_ascii=False, indent=1)
    for r in rendered:
        print("card", r[0], "size", r[1], "box", r[3], r[4])
    print("manifest entries", len(manifest))


if __name__ == "__main__":
    main()
