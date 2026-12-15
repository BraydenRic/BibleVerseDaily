"""Selective rose-gold bloom, live BPM HUD & H.264 encode for heartbeat/.

    python3 finish.py <sim.npz> <frames_dir> <sound.wav> <out.mp4> [frame_num out.png]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

d = np.load(sys.argv[1]); frames = Path(sys.argv[2]); wav, out = sys.argv[3], sys.argv[4]
FPS = int(d["fps"])
bpm_arr = d["bpm_arr"]
t_walk = float(d["t_walk"])
t_fast = float(d["t_fast"])
t_hold_end = float(d["t_hold_end"])
TOTAL = len(bpm_arr)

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
    draw_fn(ImageDraw.Draw(im), (4, 2, 6, 255))
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(blur * K)).point(lambda v: min(255, int(v * alpha)))
    im = Image.new("RGBA", size, (4, 2, 6, 0))
    im.putalpha(a)
    return im


f_rule = font(40, 660)
RULE = "send this to who makes your heart beat faster"
rule = Image.new("RGBA", (W, round(130 * K)), (0, 0, 0, 0))
rpos = (W / 2, 65 * K)
rule.alpha_composite(glow_text(rule.size, lambda dr, c: dr.text(rpos, RULE, font=f_rule, fill=c, anchor="mm"), 10, 1.4))
ImageDraw.Draw(rule).text(rpos, RULE, font=f_rule, fill=(255, 255, 255, 255), anchor="mm")
f_big = font(74, 760)
f_sub = font(36, 640)


def frame(i):
    im = Image.open(files[i]).convert("RGB")
    f = int(files[i].stem[2:])
    t = f / FPS
    a = np.asarray(im.resize((W // 4, H // 4), Image.BILINEAR)).astype(np.float32)
    lum = a.max(2, keepdims=True)
    sat = lum - a.min(2, keepdims=True)
    h = np.clip((lum - 115) / 140, 0, 1) * np.clip((sat - 16) / 48, 0, 1)
    h1 = Image.fromarray(np.clip(a * h, 0, 255).astype(np.uint8))
    g = np.asarray(h1.filter(ImageFilter.GaussianBlur(13 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.98
    base = np.asarray(im, dtype=np.float32)
    im = Image.fromarray(np.clip(base + g, 0, 255).astype(np.uint8)).convert("RGBA")

    im.alpha_composite(rule, (0, round(155 * K)))

    bpm = int(round(float(bpm_arr[f])))
    if t < t_walk:
        big = f"{bpm} BPM"
        col = (255, 162, 194, 255)
        sub = "ordinary quiet day..."
        scol = (224, 206, 224, 230)
    elif t < t_fast:
        big = f"{bpm} BPM"
        col = (255, 196, 152, 255)
        sub = "then you walked in..."
        scol = (242, 224, 212, 240)
    elif t < t_hold_end:
        big = f"{bpm} BPM"
        col = (255, 226, 98, 255)
        sub = "every single time I see you"
        scol = (255, 214, 226, 252)
    else:
        big = f"{bpm} BPM"
        col = (255, 184, 198, 246)
        sub = "still skipping a beat..."
        scol = (228, 212, 224, 226)

    ov = Image.new("RGBA", (W, round(165 * K)), (0, 0, 0, 0))
    bpos = (W / 2, 54 * K)
    spos = (W / 2, 114 * K)
    ov.alpha_composite(glow_text(ov.size, lambda dr, c: dr.text(bpos, big, font=f_big, fill=c, anchor="mm"), 12, 1.5))
    dr = ImageDraw.Draw(ov)
    dr.text(bpos, big, font=f_big, fill=col, anchor="mm")
    dr.text(spos, sub, font=f_sub, fill=scol, anchor="mm")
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
