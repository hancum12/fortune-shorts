#!/usr/bin/env python3
"""Build the 20%-smaller-head composite guide used to create the v19 master.

Input : downloads/ai_lookbook_v17_v12face_v16fit.png  (756x1344)
Output: work_lookbook/v19_head_shrink_guide.png       (756x1344, saved q=95)

Steps
  1. Paint out the original head/hair-top box with a left-right wall gradient
     sampled from the clean concrete background.
  2. Crop the head + upper hair box and shrink it to 80% (20% smaller).
  3. Paste it back with a soft feathered oval mask, centred over the neck and
     sitting slightly lower so the neck still reads long and graceful.

The guide is then fed to the image model with --edit and a prompt that asks it
to blend ONLY the chin / neck / jawline / hair-on-shoulder transition, which
produced downloads/ai_lookbook_v19_smallhead_true.png.

Run from the workspace root (the folder that contains downloads/ and work_lookbook/).
"""
from PIL import Image, ImageDraw, ImageFilter

SRC = 'downloads/ai_lookbook_v17_v12face_v16fit.png'
OUT = 'work_lookbook/v19_head_shrink_guide.png'

im = Image.open(SRC).convert('RGBA')
w, h = im.size
print('size:', w, h)

# Background patch from clean wall area directly above head
work = im.copy()

# Sample clean left & right vertical gradient to fill behind smaller head cleanly
for y in range(int(h * 0.05), int(h * 0.23)):
    lc = im.getpixel((int(w * 0.25), y))[:3]
    rc = im.getpixel((int(w * 0.75), y))[:3]
    for x in range(int(w * 0.33), int(w * 0.65)):
        t = (x - w * 0.33) / (w * 0.32)
        c = tuple(int(lc[i] * (1 - t) + rc[i] * t) for i in range(3))
        work.putpixel((x, y), c + (255,))

# Crop head + upper hair cleanly and shrink to 80% (20% smaller)
x0, y0, x1, y1 = int(w * 0.35), int(h * 0.06), int(w * 0.64), int(h * 0.235)
head = im.crop((x0, y0, x1, y1))
nw, nh = int(head.width * 0.80), int(head.height * 0.80)
head_small = head.resize((nw, nh), Image.LANCZOS)

# Soft feathered oval mask
mask = Image.new('L', (nw, nh), 0)
md = ImageDraw.Draw(mask)
md.ellipse((int(nw * 0.05), int(nh * 0.03), int(nw * 0.95), int(nh * 0.97)), fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(10))

# Place centred horizontally over her neck, slightly LOWER so neck length stays graceful
px = int((x0 + x1) / 2 - nw / 2)
py = int(y1 - nh - h * 0.008)
work.paste(head_small, (px, py), mask)

work.convert('RGB').save(OUT, quality=95)
print('saved guide, head shrunk from', head.size, 'to', (nw, nh), 'at', (px, py))
