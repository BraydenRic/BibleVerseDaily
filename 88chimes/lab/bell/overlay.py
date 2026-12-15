"""The rule, on screen from the first frame: a transparent 1080x1920 layer for ffmpeg."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, HGT = 1080, 1920
font = ImageFont.truetype(str(Path(__file__).resolve().parents[3] / "softspots/assets/fonts/Fraunces-Variable.ttf"), 68)
font.set_variation_by_axes([72, 720, 100, 0])
layer = Image.new("RGBA", (W, HGT), (0, 0, 0, 0))
lines = ["this bell gets", "10% softer every hit"]


def draw(colour, dy=0):
    im = Image.new("RGBA", (W, HGT), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, t in enumerate(lines):
        d.text((W / 2, 128 + i * 78 + dy), t, font=font, fill=colour, anchor="ma")
    return im


shadow = draw((4, 30, 42, 170), 3).filter(ImageFilter.GaussianBlur(11))
layer = Image.alpha_composite(Image.alpha_composite(shadow, shadow), draw((255, 246, 228, 255)))
layer.save(sys.argv[1])
