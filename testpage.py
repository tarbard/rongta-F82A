#!/usr/bin/env python3
"""Write a short F82A test strip to stdout: text plus a full-width ruler."""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps
import f82a

W, H = 1600, 260
img = Image.new("L", (W, H), 255)
d = ImageDraw.Draw(img)
d.rectangle((0, 0, W - 1, H - 1), outline=0, width=4)
d.text((40, 30), "F82A LINUX TEST OK", fill=0, font=ImageFont.load_default(70))
for x in range(0, W, 50):
    d.line((x, H - 1, x, H - (60 if x % 100 == 0 else 30)), fill=0, width=3)
    if x % 100 == 0:
        d.text((x + 6, H - 100), str(x), fill=0, font=ImageFont.load_default(30))
bits = ImageOps.invert(img).point(lambda v: 255 if v > 127 else 0).convert("1").tobytes()
sys.stdout.buffer.write(f82a.settings() + f82a.image(bits, W // 8) + f82a.feed())
