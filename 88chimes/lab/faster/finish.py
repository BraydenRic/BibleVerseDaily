"""Glow, text, live counter and encode for the ball that gets faster until it sings.

    python3 finish.py <m.npz> <frames_dir> <sound.wav> <out.mp4> [still_frame out.png]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

d = np.load(sys.argv[1]); frames = Path(sys.argv[2]); wav, out = sys.argv[3], sys.argv[4]
FPS, RATE, NOTE = int(d["fps"]), d["rate"], d["note"]
files = sorted(frames.glob("f_*.png")); FR = len(files)
W, H = Image.open(files[0]).size
K = W / 1080
FONT = Path("/home/lm1/BibleVerseDaily/softspots/assets/fonts/Fraunces-Variable.ttf")


def font(size, weight=700):
    f = ImageFont.truetype(str(FONT), round(size * K)); f.set_variation_by_axes([72, weight, 100, 0]); return f


RULE = "every lap, it goes faster"


def glow_text(size, draw_fn, blur, alpha):
    im = Image.new("RGBA", size, (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(im), (3, 4, 16, 255))
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(blur * K)).point(lambda v: min(255, int(v * alpha)))
    im = Image.new("RGBA", size, (3, 4, 16, 0)); im.putalpha(a)
    return im


f_rule = font(74, 680)
rule = Image.new("RGBA", (W, round(150 * K)), (0, 0, 0, 0))
pos = (W / 2, 75 * K)
rule.alpha_composite(glow_text(rule.size, lambda dr, c: dr.text(pos, RULE, font=f_rule, fill=c, anchor="mm"), 10, 1.4))
ImageDraw.Draw(rule).text(pos, RULE, font=f_rule, fill=(255, 255, 255, 255), anchor="mm")


f_small = font(42, 600)


def frame(f):
    im = Image.open(files[f]).convert("RGB")
    # bloom: only what is brighter than the gold's highlights spreads
    a = np.asarray(im.resize((W // 4, H // 4), Image.BILINEAR)).astype(np.float32)
    lum = a.max(2, keepdims=True); sat = lum - a.min(2, keepdims=True)
    hot = a * np.clip((lum - 175) / 60, 0, 1) * np.clip((sat - 40) / 80, 0, 1)
    h1 = Image.fromarray(hot.astype(np.uint8))
    g = np.asarray(h1.filter(ImageFilter.GaussianBlur(9 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.75
    g += np.asarray(h1.filter(ImageFilter.GaussianBlur(30 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.9
    x = np.asarray(im).astype(np.float32)
    im = Image.fromarray((255 - (255 - x) * (1 - np.clip(g, 0, 255) / 255)).astype(np.uint8)).convert("RGBA")
    im.alpha_composite(rule, (0, round(250 * K)))
    fn = font(150, 760); cy = round(0.5205 * H)
    box = Image.new("RGBA", (W, round(330 * K)), (0, 0, 0, 0)); p = (W / 2, 130 * K); s = f"{RATE[f]:.0f}"
    box.alpha_composite(glow_text(box.size, lambda dr, c: (dr.text(p, s, font=fn, fill=c, anchor="mm"), dr.text((W / 2, 245 * K), "hits per second", font=f_small, fill=c, anchor="mm")), 12, 1.2))
    dr = ImageDraw.Draw(box)
    dr.text(p, s, font=fn, fill=(255, 203, 84, 255), anchor="mm")
    dr.text((W / 2, 245 * K), "hits per second", font=f_small, fill=(255, 255, 255, 235), anchor="mm")
    im.alpha_composite(box, (0, cy - round(165 * K)))
    return im.convert("RGB")


if len(sys.argv) > 6:
    frame(int(sys.argv[5])).save(sys.argv[6]); sys.exit()
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                        "-i", "-", "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "15",
                        "-profile:v", "high", "-pix_fmt", "yuv420p", "-maxrate", "22M", "-bufsize", "11M", "-c:a", "aac",
                        "-b:a", "256k", "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
for f in range(FR):
    enc.stdin.write(frame(f).tobytes())
enc.stdin.close(); sys.exit(enc.wait())
