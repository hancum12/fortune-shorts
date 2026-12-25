#!/usr/bin/env python3
"""Build the 1080x1920 RGBA caption overlay for the v2f (v12 model) lookbook reel.

Same design as make_overlays.py / overlay_caption.png (white rounded box,
burgundy bold Korean 2 lines + colour snowflake), but re-positioned and
slightly tightened so the box sits cleanly above the model's head in ALL
three v12 clips (she walks toward the camera; hair top goes as high as
y~275 in the last frames of LOOK1, y~325 in LOOK2, y~380 in LOOK3).

  BOX_TOP = 108, box bottom = ~266  (hair top min ~275)

LOOK1/2/3 labels (overlay_look1~3.png) are reused unchanged.
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
OUT = "work_lookbook/"

KO_FONT = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

TEXT_COLOR = (104, 28, 31, 255)      # deep burgundy, sampled from the reference reel
BOX_COLOR = (255, 255, 255, 243)
KO_SIZE = 58
STROKE = 3
BOX_TOP = 100
PAD_X, PAD_Y = 36, 13
LINE_GAP = 8
RADIUS = 28


def render_emoji(size: int) -> Image.Image:
    f = ImageFont.truetype(EMOJI_FONT, 109)   # NotoColorEmoji only has the 109px bitmap strike
    tmp = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    ImageDraw.Draw(tmp).text((20, 20), "❄️", font=f, embedded_color=True)
    bb = tmp.getbbox()
    glyph = tmp.crop(bb)
    return glyph.resize((int(glyph.width * size / glyph.height), size), Image.LANCZOS)


def build_caption():
    font = ImageFont.truetype(KO_FONT, KO_SIZE)
    line1 = "POV : 이렇게 입으려고"
    line2 = "겨울만 기다린 나"

    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    b1 = probe.textbbox((0, 0), line1, font=font, stroke_width=STROKE)
    b2 = probe.textbbox((0, 0), line2, font=font, stroke_width=STROKE)
    w1, h1 = b1[2] - b1[0], b1[3] - b1[1]
    w2, h2 = b2[2] - b2[0], b2[3] - b2[1]

    flake_h = 56
    flake = render_emoji(flake_h)
    flake_gap = 8

    l1_w = w1
    l2_w = w2 + flake_gap + flake.width
    text_w = max(l1_w, l2_w)
    box_w = text_w + PAD_X * 2
    box_h = PAD_Y * 2 + h1 + LINE_GAP + h2

    x0 = (W - box_w) // 2
    y0 = BOX_TOP
    x1, y1 = x0 + box_w, y0 + box_h

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 6, x1, y1 + 6), radius=RADIUS, fill=(0, 0, 0, 95))
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    layer = Image.alpha_composite(layer, sh)

    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((x0, y0, x1, y1), radius=RADIUS, fill=BOX_COLOR)

    tx1 = x0 + (box_w - l1_w) // 2
    ty1 = y0 + PAD_Y - b1[1]
    d.text((tx1, ty1), line1, font=font, fill=TEXT_COLOR, stroke_width=STROKE, stroke_fill=TEXT_COLOR)

    tx2 = x0 + (box_w - l2_w) // 2
    ty2 = y0 + PAD_Y + h1 + LINE_GAP - b2[1]
    d.text((tx2, ty2), line2, font=font, fill=TEXT_COLOR, stroke_width=STROKE, stroke_fill=TEXT_COLOR)

    line2_mid = y0 + PAD_Y + h1 + LINE_GAP + h2 / 2
    flake_y = int(round(line2_mid - flake.height / 2)) + 2
    flake_x = tx2 + w2 + flake_gap + 2
    layer.alpha_composite(flake, (flake_x, flake_y))

    layer.save(OUT + "overlay_caption_v2f.png")
    print(f"caption box: x0={x0} y0={y0} w={box_w} h={box_h} (bottom={y1})")


if __name__ == "__main__":
    build_caption()
