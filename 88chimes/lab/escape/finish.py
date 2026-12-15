"""Selective neon bloom, rule text, live ring countdown and encode for 88chimes/lab/escape.

    python3 finish.py <sim.npz> <frames_dir> <sound.wav> <out.mp4> [frame_num out.png]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

d = np.load(sys.argv[1]); frames = Path(sys.argv[2]); wav, out = sys.argv[3], sys.argv[4]
FPS, N_RINGS = int(d["fps"]), int(d["n_rings"])
ACT, BREAK_T = d["active"], d["break_t"]
TOTAL = len(ACT)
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
    draw_fn(ImageDraw.Draw(im), (3, 4, 16, 255))
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(blur * K)).point(lambda v: min(255, int(v * alpha)))
    im = Image.new("RGBA", size, (3, 4, 16, 0))
    im.putalpha(a)
    return im


f_rule = font(56, 680)
RULE = "every ring it breaks, it gets faster"
rule = Image.new("RGBA", (W, round(130 * K)), (0, 0, 0, 0))
pos = (W / 2, 65 * K)
rule.alpha_composite(glow_text(rule.size, lambda dr, c: dr.text(pos, RULE, font=f_rule, fill=c, anchor="mm"), 10, 1.4))
ImageDraw.Draw(rule).text(pos, RULE, font=f_rule, fill=(255, 255, 255, 255), anchor="mm")
f_sub = font(40, 620)

# Countdown pop curve on every ring break + seamless reset back to 10 in final 0.5s
t_bloom0 = (TOTAL - int(0.55 * FPS)) / FPS


def frame(i):
    im = Image.open(files[i]).convert("RGB")
    f = int(files[i].stem[2:])
    t = f / FPS
    # Selective neon/spark bloom (only bright saturated glow blooms; keeps gold razor sharp)
    a = np.asarray(im.resize((W // 4, H // 4), Image.BILINEAR)).astype(np.float32)
    lum = a.max(2, keepdims=True)
    sat = lum - a.min(2, keepdims=True)
    h = np.clip((lum - 175) / 80, 0, 1) * np.clip((sat - 35) / 55, 0, 1)
    h1 = Image.fromarray(np.clip(a * h, 0, 255).astype(np.uint8))
    g = np.asarray(h1.filter(ImageFilter.GaussianBlur(8 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.72
    g += np.asarray(h1.filter(ImageFilter.GaussianBlur(26 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.85
    x = np.asarray(im).astype(np.float32)
    im = Image.fromarray((255 - (255 - x) * (1 - np.clip(g, 0, 255) / 255)).astype(np.uint8)).convert("RGBA")

    im.alpha_composite(rule, (0, round(170 * K)))
    left = N_RINGS if t >= t_bloom0 else (N_RINGS - int(ACT[f]))
    # pop on break
    kb = int(np.searchsorted(BREAK_T, t, side="right")) - 1
    dt_b = (t - float(BREAK_T[kb])) if kb >= 0 else 9.0
    pop = np.exp(-dt_b / 0.12) if 0 <= dt_b < 0.8 else 0.0
    if t >= t_bloom0:
        pop = np.exp(-(t - t_bloom0) / 0.12)
    fn = font(136 * (1 + 0.16 * pop), 760)
    box = Image.new("RGBA", (W, round(240 * K)), (0, 0, 0, 0))
    s = str(left)
    sub = "rings left" if left != 1 else "ring left"
    if left == 0:
        s, sub = "0", "escaped!"
    p_num = (W / 2, 86 * K)
    p_sub = (W / 2, 178 * K)
    box.alpha_composite(glow_text(box.size, lambda dr, c: (
        dr.text(p_num, s, font=fn, fill=c, anchor="mm"),
        dr.text(p_sub, sub, font=f_sub, fill=c, anchor="mm")), 12, 1.25))
    dr = ImageDraw.Draw(box)
    num_col = (120, 255, 210, 255) if left == 0 else (255, 205, 86, 255)
    dr.text(p_num, s, font=fn, fill=num_col, anchor="mm")
    dr.text(p_sub, sub, font=f_sub, fill=(235, 240, 255, 235), anchor="mm")
    im.alpha_composite(box, (0, round(272 * K)))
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
