"""Selective jewel bloom, live ball counter + "PERFECT BELL CURVE!" HUD & encode for plinko/.

    python3 finish.py <sim.npz> <frames_dir> <sound.wav> <out.mp4> [frame_num out.png]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

d = np.load(sys.argv[1]); frames = Path(sys.argv[2]); wav, out = sys.argv[3], sys.argv[4]
FPS = int(d["fps"])
landed_count = d["landed_count"]
t_complete = float(d["t_complete"])
t_open = float(d["t_open"])
TOTAL = len(landed_count)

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
    draw_fn(ImageDraw.Draw(im), (2, 4, 14, 255))
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(blur * K)).point(lambda v: min(255, int(v * alpha)))
    im = Image.new("RGBA", size, (2, 4, 14, 0))
    im.putalpha(a)
    return im


f_rule = font(56, 680)
RULE = "128 balls vs the golden pyramid"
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
    h = np.clip((lum - 155) / 100, 0, 1) * np.clip((sat - 24) / 55, 0, 1)
    h1 = Image.fromarray(np.clip(a * h, 0, 255).astype(np.uint8))
    g = np.asarray(h1.filter(ImageFilter.GaussianBlur(8 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.72
    g += np.asarray(h1.filter(ImageFilter.GaussianBlur(28 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.85
    x = np.asarray(im).astype(np.float32)
    im = Image.fromarray((255 - (255 - x) * (1 - np.clip(g, 0, 255) / 255)).astype(np.uint8)).convert("RGBA")

    im.alpha_composite(rule, (0, round(135 * K)))
    box = Image.new("RGBA", (W, round(170 * K)), (0, 0, 0, 0))
    cnt = int(landed_count[f])

    if t < t_complete:
        label = f"{cnt} / 128"
        fn = font(64, 740)
        p = (W / 2, 62 * K)
        box.alpha_composite(glow_text(box.size, lambda dr, c: dr.text(p, label, font=fn, fill=c, anchor="mm"), 10, 1.35))
        ImageDraw.Draw(box).text(p, label, font=fn, fill=(255, 224, 138, 250), anchor="mm")
    elif t < t_open:
        dt = t - t_complete
        pop = np.exp(-dt / 0.16)
        fn = font(62 * (1 + 0.14 * pop), 760)
        p1, p2 = (W / 2, 56 * K), (W / 2, 122 * K)
        t1, t2 = "PERFECT BELL CURVE!", "128 / 128"
        box.alpha_composite(glow_text(box.size, lambda dr, c: (
            dr.text(p1, t1, font=fn, fill=c, anchor="mm"),
            dr.text(p2, t2, font=f_sub, fill=c, anchor="mm")), 12, 1.35))
        dr = ImageDraw.Draw(box)
        dr.text(p1, t1, font=fn, fill=(255, 228, 125, 255), anchor="mm")
        dr.text(p2, t2, font=f_sub, fill=(140, 238, 255, 240), anchor="mm")
    else:
        u_fade = max(0.0, 1.0 - (t - t_open) / 0.45)
        alpha = int(255 * u_fade)
        if alpha > 5:
            fn = font(56, 700)
            p = (W / 2, 62 * K)
            ImageDraw.Draw(box).text(p, "PERFECT BELL CURVE!", font=fn, fill=(255, 228, 125, alpha), anchor="mm")

    im.alpha_composite(box, (0, round(235 * K)))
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
