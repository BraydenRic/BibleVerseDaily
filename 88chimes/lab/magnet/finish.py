"""Selective bloom, rule text, live power-of-2 magnet counter (1x -> 512x) and encode for magnet/.

    python3 finish.py <sim.npz> <frames_dir> <sound.wav> <out.mp4> [frame_num out.png]
"""
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

d = np.load(sys.argv[1]); frames = Path(sys.argv[2]); wav, out = sys.argv[3], sys.argv[4]
FPS = int(d["fps"])
MULT = d["mult"]
T_LOCK = float(d["t_lock"])
T_BURST = float(d["t_burst"])
TOTAL = len(MULT)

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
    draw_fn(ImageDraw.Draw(im), (4, 4, 16, 255))
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(blur * K)).point(lambda v: min(255, int(v * alpha)))
    im = Image.new("RGBA", size, (4, 4, 16, 0))
    im.putalpha(a)
    return im


f_rule = font(60, 680)
RULE = "the magnet doubles every second"
rule = Image.new("RGBA", (W, round(130 * K)), (0, 0, 0, 0))
rpos = (W / 2, 65 * K)
rule.alpha_composite(glow_text(rule.size, lambda dr, c: dr.text(rpos, RULE, font=f_rule, fill=c, anchor="mm"), 10, 1.4))
ImageDraw.Draw(rule).text(rpos, RULE, font=f_rule, fill=(255, 255, 255, 255), anchor="mm")
f_sub = font(42, 620)


def frame(i):
    im = Image.open(files[i]).convert("RGB")
    f = int(files[i].stem[2:])
    t = f / FPS
    a = np.asarray(im.resize((W // 4, H // 4), Image.BILINEAR)).astype(np.float32)
    lum = a.max(2, keepdims=True)
    sat = lum - a.min(2, keepdims=True)
    h = np.clip((lum - 165) / 90, 0, 1) * np.clip((sat - 35) / 55, 0, 1)
    h1 = Image.fromarray(np.clip(a * h, 0, 255).astype(np.uint8))
    g = np.asarray(h1.filter(ImageFilter.GaussianBlur(7 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.72
    g += np.asarray(h1.filter(ImageFilter.GaussianBlur(26 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.85
    x = np.asarray(im).astype(np.float32)
    im = Image.fromarray((255 - (255 - x) * (1 - np.clip(g, 0, 255) / 255)).astype(np.uint8)).convert("RGBA")

    im.alpha_composite(rule, (0, round(182 * K)))
    mv = int(round(float(MULT[f])))
    dt_s = t - math.floor(t) if t < T_LOCK + 0.5 else 9.0
    pop = np.exp(-dt_s / 0.12) if (1.0 <= t <= T_LOCK + 0.5) else (np.exp(-(t - T_BURST) / 0.16) if T_BURST <= t < T_BURST + 0.9 else 0.0)
    fn = font(142 * (1 + 0.18 * pop), 760)
    box = Image.new("RGBA", (W, round(240 * K)), (0, 0, 0, 0))
    if T_BURST <= t < T_BURST + 0.85:
        s = "MAX!"
        sub = "SUPERNOVA"
        col = (120, 245, 255, 255)
    else:
        s = f"{mv}x"
        sub = "magnet pull" if mv < 512 else "CRITICAL MASS"
        col = (255, 165, 90, 255) if mv >= 256 else (255, 214, 102, 255)
    p1, p2 = (W / 2, 88 * K), (W / 2, 182 * K)
    box.alpha_composite(glow_text(box.size, lambda dr, c: (
        dr.text(p1, s, font=fn, fill=c, anchor="mm"),
        dr.text(p2, sub, font=f_sub, fill=c, anchor="mm")), 12, 1.25))
    dr = ImageDraw.Draw(box)
    dr.text(p1, s, font=fn, fill=col, anchor="mm")
    dr.text(p2, sub, font=f_sub, fill=(235, 242, 255, 235), anchor="mm")
    im.alpha_composite(box, (0, round(292 * K)))
    return im.convert("RGB")


if len(sys.argv) > 6:
    target_f = int(sys.argv[5])
    idx = next((j for j, p in enumerate(files) if int(p.stem[2:]) == target_f), 0)
    frame(idx).save(sys.argv[6])
    sys.exit()

enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                        "-i", "-", "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "15",
                        "-profile:v", "high", "-pix_fmt", "yuv420p", "-maxrate", "22M", "-bufsize", "11M", "-c:a", "aac",
                        "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
for i in range(len(files)):
    enc.stdin.write(frame(i).tobytes())
enc.stdin.close()
sys.exit(enc.wait())
