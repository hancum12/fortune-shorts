"""Render 1080x1920 subtitle/overlay PNGs for the Christmas Gift 1-1 short."""
import json, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
SANS = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
SERIF = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf"
IVORY = (255, 247, 232, 255)
AMBER = (255, 214, 138, 255)
OUT = "work_xmas_ghibli/overlays"
os.makedirs(OUT, exist_ok=True)

tl = json.load(open("work_xmas_ghibli/timeline_scaled.json"))
lines = {L["key"]: L for L in tl["lines"]}

# subtitle line breaks + amber highlight (substring inside the joined line text)
SUBS = {
    "s1a": (["12월 24일,", "눈이 쌓인 차가운 거리."], "차가운 거리"),
    "s1b": (["누구도 봐주지 않는 겨울이었다."], "겨울"),
    "s2a": (["“작년엔 93이었는데,", "올해는 91입니다.”"], "91"),
    "s2b": (["“이대로면 내년 봄까진", "힘들 것 같습니다.”"], "힘들 것 같습니다"),
    "s2c": (["병원비는 한 달에 300."], "한 달에 300"),
    "s2d": (["우빈은 조용히 말했다."], None),
    "s2e": (["“진통제만 좀 더 넣어 주세요.”"], "진통제"),
    "s3a": (["수납 12만 4천 원."], "12만 4천 원"),
    "s3b": (["카드가 한 번 뱉어 냈다가", "다시 찍혔다."], "한 번 뱉어 냈다가"),
    "s3c": (["휴대폰엔 남은 돈 8,420원."], "8,420원"),
    "s3d": (["“이제 정말 바닥이네.”"], "바닥"),
    "s4a": (["열일곱 번째 계단에서", "숨이 찼다."], "숨이 찼다"),
    "s4b": (["5평 반지하,", "다음 달 고지서와 약봉지 다섯 개."], "약봉지 다섯 개"),
    "s4c": (["2년 전 현장에서 한 사람을", "끌어내고 남은 건,"], "한 사람"),
    "s4d": (["왼쪽 뺨의 흉터뿐이었다."], "흉터"),
    "s5a": (["밤 11시. 위층에서", "캐럴이 흘러내려왔다."], "밤 11시"),
    "s5b": (["방을 다 치우고,", "신발장 위에 짧은 쪽지를 남겼다."], "쪽지"),
    "s6a": (["마지막 봉투를 들고 문을 열자,"], "문을 열자"),
    "s6b": (["바람 소리 같지 않은", "규칙적인 소리가 들렸다."], "규칙적인 소리"),
    "s6c": (["계단 아래, 내 문 앞이었다."], "내 문 앞"),
}


DIALOGUE = {"s2a", "s2b", "s2e", "s3d"}  # 의사·우빈 대사: 따옴표 + 앰버(#FFD68A), 강조어는 아이보리


def text_w(font, s, spacing=0):
    return font.getlength(s) + spacing * max(0, len(s) - 1)


def draw_rich(d, x, y, text, hl, font, base_fill, hl_fill, spacing=0, stroke=0, stroke_fill=None):
    """Draw text left-to-right; chars inside `hl` (substring) use hl_fill."""
    hl_start = text.find(hl) if hl else -1
    hl_end = hl_start + len(hl) if hl_start >= 0 else -1
    cx = x
    for i, ch in enumerate(text):
        fill = hl_fill if (hl_start >= 0 and hl_start <= i < hl_end) else base_fill
        d.text((cx, y), ch, font=font, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
        cx += font.getlength(ch) + spacing
    return cx


def subtitle_png(key):
    lh_lines, hl = SUBS[key]
    size = 58
    while size >= 44:
        font = ImageFont.truetype(SANS, size)
        widths = [text_w(font, t, 1) for t in lh_lines]
        if max(widths) <= 930:
            break
        size -= 2
    font = ImageFont.truetype(SANS, size)
    line_h = int(size * 1.36)
    total_h = line_h * len(lh_lines)
    widths = [text_w(font, t, 1) for t in lh_lines]
    pad_x, pad_y = 34, 20
    box_w = int(max(widths) + pad_x * 2)
    box_h = total_h + pad_y * 2 - int(size * 0.14)
    cx, cy = W // 2, 1688  # vertical centre of subtitle block
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # shadow layer
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([cx - box_w // 2, cy - box_h // 2 + 6, cx + box_w // 2, cy + box_h // 2 + 6],
                         radius=22, fill=(0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    img.alpha_composite(sh)
    # translucent bar
    d.rounded_rectangle([cx - box_w // 2, cy - box_h // 2, cx + box_w // 2, cy + box_h // 2],
                        radius=22, fill=(12, 14, 20, 118), outline=(255, 255, 255, 26), width=2)
    y0 = cy - total_h // 2 + int(size * 0.06)
    is_dlg = key in DIALOGUE
    base_fill = AMBER if is_dlg else IVORY
    hl_fill = IVORY if is_dlg else AMBER
    for i, t in enumerate(lh_lines):
        x = cx - widths[i] / 2
        draw_rich(d, x, y0 + i * line_h, t, hl, font, base_fill, hl_fill, spacing=1,
                  stroke=3, stroke_fill=(22, 16, 10, 150))
    img.save(f"{OUT}/sub_{key}.png")
    return (key, size, [int(w) for w in widths])


def add_shadow_text(img, xy, text, font, fill, spacing=0, stroke=0, stroke_fill=None, shadow_blur=8, shadow_off=(0, 4), shadow_alpha=170):
    """Draw text with a soft drop shadow onto RGBA img (centered at xy)."""
    w = text_w(font, text, spacing)
    x = xy[0] - w / 2
    y = xy[1]
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    cx = x + shadow_off[0]
    for ch in text:
        sd.text((cx, y + shadow_off[1]), ch, font=font, fill=(0, 0, 0, shadow_alpha), stroke_width=max(stroke, 2), stroke_fill=(0, 0, 0, shadow_alpha))
        cx += font.getlength(ch) + spacing
    sh = sh.filter(ImageFilter.GaussianBlur(shadow_blur))
    img.alpha_composite(sh)
    d = ImageDraw.Draw(img)
    cx = x
    for ch in text:
        d.text((cx, y), ch, font=font, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
        cx += font.getlength(ch) + spacing


def star_poly(cx, cy, r, inner=0.45, rot=-90):
    import math
    pts = []
    for i in range(10):
        ang = math.radians(rot + i * 36)
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    return pts


# ---------- 1) Title overlay (top, scene 1) ----------
def title_png():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(SERIF, 46)
    text = "크리스마스 선물 · 1-1화"
    y = 178
    add_shadow_text(img, (W // 2, y), text, f, (255, 244, 224, 250), spacing=5,
                    stroke=2, stroke_fill=(20, 14, 8, 120), shadow_blur=10, shadow_off=(0, 3))
    tw = text_w(f, text, 5)
    # small red star + thin lines either side
    star_c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(star_c)
    sx = W // 2 - tw / 2 - 46
    sd.polygon(star_poly(sx, y + 30, 13), fill=(214, 74, 62, 235))
    sx2 = W // 2 + tw / 2 + 46
    sd.polygon(star_poly(sx2, y + 30, 13), fill=(214, 74, 62, 235))
    sd.line([W // 2 - tw / 2 - 20, y + 68, W // 2 + tw / 2 + 20, y + 68], fill=(255, 236, 200, 120), width=2)
    img.alpha_composite(star_c)
    img.save(f"{OUT}/title.png")

# ---------- 2) Balance notification card (scene 3 lobby) ----------
def balance_card_png():
    cw, ch = 600, 196
    card = Image.new("RGBA", (cw + 60, ch + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", card.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([30, 34, cw + 30, ch + 34], radius=34, fill=(0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    card.alpha_composite(sh)
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([30, 30, cw + 30, ch + 30], radius=34, fill=(16, 21, 30, 165), outline=(255, 255, 255, 42), width=2)
    # small phone/bank-chip icon: rounded square with a coin
    icx, icy = 30 + 74, 30 + ch // 2
    d.rounded_rectangle([icx - 30, icy - 40, icx + 30, icy + 40], radius=14, fill=(255, 214, 138, 40), outline=(255, 214, 138, 200), width=3)
    d.line([icx - 12, icy + 14, icx + 12, icy + 14], fill=(255, 214, 138, 220), width=4)
    d.ellipse([icx - 9, icy - 24, icx + 9, icy - 6], outline=(255, 214, 138, 220), width=3)
    f_small = ImageFont.truetype(SANS, 36)
    f_big = ImageFont.truetype(SANS, 70)
    d.text((30 + 134, 30 + 32), "남은 잔액", font=f_small, fill=(214, 222, 234, 235), stroke_width=1, stroke_fill=(0, 0, 0, 90))
    d.text((30 + 132, 30 + 78), "8,420원", font=f_big, fill=(255, 214, 138, 255), stroke_width=2, stroke_fill=(45, 28, 8, 130))
    # place on full frame: centre-top area
    full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    full.alpha_composite(card, (W // 2 - card.size[0] // 2, 318))
    full.save(f"{OUT}/balance_card.png")

# ---------- 3) Note paper card (scene 5) ----------
def note_card_png():
    cw, ch = 800, 320
    paper = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(paper)
    d.rounded_rectangle([4, 4, cw - 4, ch - 4], radius=14, fill=(243, 233, 213, 246), outline=(198, 178, 146, 255), width=3)
    # ruled lines + red margin line like a memo sheet
    for yy in range(96, ch - 40, 64):
        d.line([40, yy, cw - 40, yy], fill=(214, 200, 176, 150), width=2)
    f = ImageFont.truetype(SERIF, 58)
    t1, t2 = "열쇠는 우유 바구니 안에", "있습니다."
    w1 = text_w(f, t1, 2)
    d.text(((cw - w1) / 2, 58), t1, font=f, fill=(60, 44, 30, 255), spacing=2)
    w2 = text_w(f, t2, 2)
    d.text(((cw - w2) / 2 - 110, 138), t2, font=f, fill=(60, 44, 30, 255))
    d.polygon(star_poly(cw - 108, 196, 20), fill=(201, 70, 56, 230))
    # shadow + slight rotation
    sh = Image.new("RGBA", (cw + 80, ch + 80), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([40, 46, cw + 40, ch + 46], radius=14, fill=(0, 0, 0, 165))
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    sh.alpha_composite(paper, (40, 40))
    rot = sh.rotate(-2.2, resample=Image.BICUBIC, expand=True)
    full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    full.alpha_composite(rot, (W // 2 - rot.size[0] // 2, 392))
    full.save(f"{OUT}/note_card.png")

# ---------- 4) Ending next-episode caption ----------
def next_caption_png():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    f = ImageFont.truetype(SANS, 44)
    text = "다음 편 · 문 앞에 놓인 젖은 담요"
    y = 1618
    add_shadow_text(img, (W // 2, y), text, f, (255, 240, 214, 245), spacing=2,
                    stroke=2, stroke_fill=(18, 12, 8, 120), shadow_blur=9, shadow_off=(0, 3))
    d = ImageDraw.Draw(img)
    tw = text_w(f, text, 2)
    d.line([W // 2 - tw / 2, y + 62, W // 2 + tw / 2, y + 62], fill=(255, 224, 170, 130), width=2)
    img.save(f"{OUT}/next_caption.png")


if __name__ == "__main__":
    info = []
    for k in SUBS:
        info.append(subtitle_png(k))
    title_png(); balance_card_png(); note_card_png(); next_caption_png()
    for i in info:
        print("sub", i)
    # timing manifest
    manifest = []
    for k, L in lines.items():
        manifest.append({"type": "sub", "key": k, "file": f"sub_{k}.png",
                         "t0": round(max(0, L["start"] - 0.08), 3), "t1": round(L["end"] + 0.12, 3)})
    manifest.append({"type": "title", "file": "title.png", "t0": 0.35, "t1": 5.45})
    manifest.append({"type": "card", "file": "balance_card.png", "t0": 25.0, "t1": 29.72})
    manifest.append({"type": "card", "file": "note_card.png", "t0": 46.35, "t1": 49.9})
    manifest.append({"type": "card", "file": "next_caption.png", "t0": 57.95, "t1": 59.62})
    json.dump(manifest, open(f"{OUT}/manifest.json", "w"), ensure_ascii=False, indent=1)
    print("overlays done:", len(manifest))
