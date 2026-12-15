"""Selective bloom, rule text, live percentage counter (1% -> 100%) and encode for 88chimes/lab/grow.

    python3 finish.py <sim.npz> <frames_dir> <sound.wav> <out.mp4> [frame_num out.png]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

d = np.load(sys.argv[1]); frames = Path(sys.argv[2]); wav, out = sys.argv[3], sys.argv[4]
FPS, PCT, HITS = int(d["fps"]), d["pct"], d["hits"]
T_BURST = float(d["t_burst"])
TOTAL = len(PCT)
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


f_rule = font(74, 680)
RULE = "every bounce, it grows"
rule = Image.new("RGBA", (W, round(150 * K)), (0, 0, 0, 0))
pos = (W / 2, 75 * K)
rule.alpha_composite(glow_text(rule.size, lambda dr, c: dr.text(pos, RULE, font=f_rule, fill=c, anchor="mm"), 10, 1.4))
ImageDraw.Draw(rule).text(pos, RULE, font=f_rule, fill=(255, 255, 255, 255), anchor="mm")
HIT_T = HITS[:, 0] if len(HITS) else np.zeros(0)


def frame(i):
    im = Image.open(files[i]).convert("RGB")
    f = int(files[i].stem[2:])
    t = f / FPS
    # Selective neon/prism bloom
    a = np.asarray(im.resize((W // 4, H // 4), Image.BILINEAR)).astype(np.float32)
    lum = a.max(2, keepdims=True)
    sat = lum - a.min(2, keepdims=True)
    h = np.clip((lum - 175) / 80, 0, 1) * np.clip((sat - 35) / 55, 0, 1)
    h1 = Image.fromarray(np.clip(a * h, 0, 255).astype(np.uint8))
    g = np.asarray(h1.filter(ImageFilter.GaussianBlur(8 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.72
    g += np.asarray(h1.filter(ImageFilter.GaussianBlur(28 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.85
    x = np.asarray(im).astype(np.float32)
    im = Image.fromarray((255 - (255 - x) * (1 - np.clip(g, 0, 255) / 255)).astype(np.uint8)).convert("RGBA")

    im.alpha_composite(rule, (0, round(180 * K)))
    p_val = int(round(float(PCT[f])))
    k = int(np.searchsorted(HIT_T, t, side="right")) - 1
    dt_h = (t - float(HIT_T[k])) if k >= 0 else 9.0
    pop = np.exp(-dt_h / 0.08) if (0 <= dt_h < 0.4 and t < T_BURST) else 0.0
    if t >= T_BURST and t - T_BURST < 0.5:
        pop = 1.4 * np.exp(-(t - T_BURST) / 0.14)
    fn = font(150 * (1 + 0.13 * pop), 760)
    box = Image.new("RGBA", (W, round(240 * K)), (0, 0, 0, 0))
    p_num = (W / 2, 120 * K)
    s = f"{p_val}%"
    box.alpha_composite(glow_text(box.size, lambda dr, c: dr.text(p_num, s, font=fn, fill=c, anchor="mm"), 12, 1.25))
    col = (255, 245, 195, 255) if p_val == 100 else (255, 205, 86, 255)
    ImageDraw.Draw(box).text(p_num, s, font=fn, fill=col, anchor="mm")
    im.alpha_composite(box, (0, round(288 * K)))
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
