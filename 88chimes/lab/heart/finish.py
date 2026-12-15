"""Selective rose-gold aurora bloom, "send this to your favorite person" HUD & encode for heart/.

    python3 finish.py <sim.npz> <frames_dir> <sound.wav> <out.mp4> [frame_num out.png]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

d = np.load(sys.argv[1]); frames = Path(sys.argv[2]); wav, out = sys.argv[3], sys.argv[4]
FPS = int(d["fps"])
t_draw0 = float(d["t_draw0"])
t_meet = float(d["t_meet"])
t_unfurl = float(d["t_unfurl"])
TOTAL = len(d["orb_r"])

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
    draw_fn(ImageDraw.Draw(im), (10, 2, 12, 255))
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(blur * K)).point(lambda v: min(255, int(v * alpha)))
    im = Image.new("RGBA", size, (10, 2, 12, 0))
    im.putalpha(a)
    return im


f_rule = font(56, 680)
RULE = "send this to your favorite person"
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
    h = np.clip((lum - 148) / 105, 0, 1) * np.clip((sat - 26) / 55, 0, 1)
    h1 = Image.fromarray(np.clip(a * h, 0, 255).astype(np.uint8))
    g = np.asarray(h1.filter(ImageFilter.GaussianBlur(9 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.78
    g += np.asarray(h1.filter(ImageFilter.GaussianBlur(30 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.92
    x = np.asarray(im).astype(np.float32)
    im = Image.fromarray((255 - (255 - x) * (1 - np.clip(g, 0, 255) / 255)).astype(np.uint8)).convert("RGBA")

    im.alpha_composite(rule, (0, round(180 * K)))
    box = Image.new("RGBA", (W, round(170 * K)), (0, 0, 0, 0))

    if t < t_draw0:
        sub = "two separate worlds..."
        p = (W / 2, 66 * K)
        box.alpha_composite(glow_text(box.size, lambda dr, c: dr.text(p, sub, font=f_sub, fill=c, anchor="mm"), 10, 1.3))
        ImageDraw.Draw(box).text(p, sub, font=f_sub, fill=(255, 195, 218, 232), anchor="mm")
    elif t < t_meet:
        sub = "until their paths crossed"
        p = (W / 2, 66 * K)
        box.alpha_composite(glow_text(box.size, lambda dr, c: dr.text(p, sub, font=f_sub, fill=c, anchor="mm"), 10, 1.3))
        ImageDraw.Draw(box).text(p, sub, font=f_sub, fill=(255, 224, 158, 244), anchor="mm")
    else:
        dt = t - t_meet
        pop = np.exp(-dt / 0.18)
        fade = 1.0 if t < t_unfurl else max(0.0, 1.0 - (t - t_unfurl) / 0.85)
        alpha = int(255 * fade)
        if alpha > 5:
            fn = font(52 * (1 + 0.11 * pop), 740)
            p1 = (W / 2, 66 * K)
            t1 = "some orbits were meant to meet"
            if alpha > 60:
                box.alpha_composite(glow_text(box.size, lambda dr, c: dr.text(p1, t1, font=fn, fill=c, anchor="mm"), 12, 1.35 * fade))
            ImageDraw.Draw(box).text(p1, t1, font=fn, fill=(255, 218, 170, alpha), anchor="mm")

    im.alpha_composite(box, (0, round(290 * K)))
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
