"""Selective golden-ribbon bloom, live π decimal HUD ("0.00000 -> π = 3.14159 PROVEN!") + ruler labels & encode.

    python3 finish.py <sim.npz> <frames_dir> <sound.wav> <out.mp4> [frame_num out.png]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

d = np.load(sys.argv[1]); frames = Path(sys.argv[2]); wav, out = sys.argv[3], sys.argv[4]
FPS = int(d["fps"])
val_arr = d["val_arr"]
t_roll1 = float(d["t_roll1"])
t_hold1 = float(d["t_hold1"])
TOTAL = len(val_arr)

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


f_rule = font(46, 680)
RULE = "watch a circle unroll to prove PI"
rule = Image.new("RGBA", (W, round(130 * K)), (0, 0, 0, 0))
rpos = (W / 2, 65 * K)
rule.alpha_composite(glow_text(rule.size, lambda dr, c: dr.text(rpos, RULE, font=f_rule, fill=c, anchor="mm"), 10, 1.4))
ImageDraw.Draw(rule).text(rpos, RULE, font=f_rule, fill=(255, 255, 255, 255), anchor="mm")
f_big = font(76, 760)
f_sub = font(36, 640)
f_lbl = font(38, 720)


def frame(i):
    im = Image.open(files[i]).convert("RGB")
    f = int(files[i].stem[2:])
    t = f / FPS
    a = np.asarray(im.resize((W // 4, H // 4), Image.BILINEAR)).astype(np.float32)
    lum = a.max(2, keepdims=True)
    sat = lum - a.min(2, keepdims=True)
    h = np.clip((lum - 134) / 121, 0, 1) * np.clip((sat - 16) / 50, 0, 1)
    h1 = Image.fromarray(np.clip(a * h, 0, 255).astype(np.uint8))
    g = np.asarray(h1.filter(ImageFilter.GaussianBlur(12 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.90
    base = np.asarray(im, dtype=np.float32)
    im = Image.fromarray(np.clip(base + g, 0, 255).astype(np.uint8)).convert("RGBA")

    im.alpha_composite(rule, (0, round(155 * K)))

    val = float(val_arr[f])
    if t < t_roll1:
        big = f"{val:.5f}"
        col = (128, 234, 255, 255) if val < 2.8 else (255, 224, 98, 255)
        sub = "diameter = 1.0 · unrolling 360°..."
        scol = (224, 234, 248, 232)
    elif t < t_hold1:
        big = "PI = 3.14159..."
        col = (255, 228, 92, 255)
        sub = "exact circumference · pure math"
        scol = (146, 252, 214, 248)
    else:
        big = f"{val:.5f}"
        col = (148, 232, 255, 255)
        sub = "rewinding circumference..."
        scol = (220, 232, 248, 224)

    ov = Image.new("RGBA", (W, round(170 * K)), (0, 0, 0, 0))
    bpos = (W / 2, 56 * K)
    spos = (W / 2, 118 * K)
    ov.alpha_composite(glow_text(ov.size, lambda dr, c: dr.text(bpos, big, font=f_big, fill=c, anchor="mm"), 12, 1.5))
    dr = ImageDraw.Draw(ov)
    dr.text(bpos, big, font=f_big, fill=col, anchor="mm")
    dr.text(spos, sub, font=f_sub, fill=scol, anchor="mm")
    im.alpha_composite(ov, (0, round(272 * K)))

    # Crisp projected ruler numbers cleanly below the 5 crystal milestone diamonds (0, 1, 2, 3, π)!
    # World X -> pixel X mapping for 50mm lens at Y=-11.4: scale ~ 256 px/unit at K=1!
    dr_m = ImageDraw.Draw(im)
    y_num = round(1408 * K)
    for lbl, xv, col_l in [
        ("0", -1.6336, (186, 228, 255, 235)),
        ("1", -0.5936, (186, 228, 255, 235)),
        ("2",  0.4464, (186, 228, 255, 235)),
        ("3",  1.4864, (186, 228, 255, 235)),
        ("PI", 1.6336, (255, 228, 96, 255)),
    ]:
        px_x = W * 0.5 + xv * (252.0 * K)
        y_off = round(42 * K) if lbl == "PI" else 0
        dr_m.text((px_x, y_num + y_off), lbl, font=f_lbl, fill=col_l, anchor="mm")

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
