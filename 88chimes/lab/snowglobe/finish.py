"""Selective holiday snowglobe bloom, "can you guess the song?" -> "Merry Christmas!" reveal & encode.

    python3 finish.py <sim.npz> <frames_dir> <sound.wav> <out.mp4> [frame_num out.png]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

d = np.load(sys.argv[1]); frames = Path(sys.argv[2]); wav, out = sys.argv[3], sys.argv[4]
FPS = int(d["fps"])
TOTAL = len(d["orb"])

files = sorted(frames.glob("f_*.png"))
if len(sys.argv) <= 6 and len(files) != TOTAL:
    sys.exit(f"ERROR: expected {TOTAL} frames in {frames}, found {len(files)}")
W, H = Image.open(files[0]).size
K = W / 1080
FONT = Path("/home/lm1/BibleVerseDaily/softspots/assets/fonts/Fraunces-Variable.ttf")


def font(size, weight=700):
    f = ImageFont.truetype(str(FONT), round(size * K))
    f.set_variation_by_axes([72, weight, 100, 0])
    return f


def glow_text(size, draw_fn, blur, alpha):
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(im), (2, 3, 12, 255))
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(blur * K)).point(lambda v: min(255, int(v * alpha)))
    im = Image.new("RGBA", size, (2, 3, 12, 0))
    im.putalpha(a)
    return im


f_rule = font(56, 680)
RULE = "can you guess the song?"
rule = Image.new("RGBA", (W, round(130 * K)), (0, 0, 0, 0))
rpos = (W / 2, 65 * K)
rule.alpha_composite(glow_text(rule.size, lambda dr, c: dr.text(rpos, RULE, font=f_rule, fill=c, anchor="mm"), 10, 1.4))
ImageDraw.Draw(rule).text(rpos, RULE, font=f_rule, fill=(255, 255, 255, 255), anchor="mm")
f_rev = font(54, 750)
f_sub = font(34, 620)


def frame(i):
    im = Image.open(files[i]).convert("RGB")
    f = int(files[i].stem[2:])
    t = f / FPS
    a = np.asarray(im.resize((W // 4, H // 4), Image.BILINEAR)).astype(np.float32)
    lum = a.max(2, keepdims=True)
    sat = lum - a.min(2, keepdims=True)
    h = np.clip((lum - 140) / 115, 0, 1) * np.clip((sat - 18) / 52, 0, 1)
    h1 = Image.fromarray(np.clip(a * h, 0, 255).astype(np.uint8))
    g = np.asarray(h1.filter(ImageFilter.GaussianBlur(10 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.78
    base = np.asarray(im, dtype=np.float32)
    im = Image.fromarray(np.clip(base + g, 0, 255).astype(np.uint8)).convert("RGBA")

    im.alpha_composite(rule, (0, round(155 * K)))

    ov = Image.new("RGBA", (W, round(170 * K)), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    if t < 5.6:
        sub = "a timeless holiday wish..."
        spos = (W / 2, 54 * K)
        ov.alpha_composite(glow_text(ov.size, lambda d2, c: d2.text(spos, sub, font=f_sub, fill=c, anchor="mm"), 10, 1.3))
        dr.text(spos, sub, font=f_sub, fill=(166, 240, 206, 245), anchor="mm")
    elif t < 8.8:
        sub = "send this to someone special!"
        spos = (W / 2, 54 * K)
        ov.alpha_composite(glow_text(ov.size, lambda d2, c: d2.text(spos, sub, font=f_sub, fill=c, anchor="mm"), 10, 1.3))
        dr.text(spos, sub, font=f_sub, fill=(255, 224, 128, 250), anchor="mm")
    else:
        title = "We Wish You a Merry Christmas"
        by = "Traditional Carol · Happy Holidays!"
        tpos = (W / 2, 52 * K)
        bpos = (W / 2, 112 * K)
        ov.alpha_composite(glow_text(ov.size, lambda d2, c: d2.text(tpos, title, font=f_rev, fill=c, anchor="mm"), 12, 1.5))
        dr.text(tpos, title, font=f_rev, fill=(255, 224, 102, 255), anchor="mm")
        dr.text(bpos, by, font=f_sub, fill=(162, 248, 206, 245), anchor="mm")

    im.alpha_composite(ov, (0, round(272 * K)))
    return im.convert("RGB")


if len(sys.argv) > 6:
    fnum = int(sys.argv[5])
    idx = next(j for j, p in enumerate(files) if int(p.stem[2:]) == fnum)
    frame(idx).save(sys.argv[6])
    sys.exit(0)

cmd = [
    "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
    "-i", "-", "-i", wav, "-map", "0:v", "-map", "1:a",
    "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-maxrate", "20M", "-bufsize", "24M",
    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", out,
]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for i in range(len(files)):
    p.stdin.write(frame(i).tobytes())
p.stdin.close()
sys.exit(p.wait())
