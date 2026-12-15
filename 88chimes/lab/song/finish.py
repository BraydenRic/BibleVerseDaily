"""Selective bloom, "can you guess the song?" prompt + reveal banner & encode for song/.

    python3 finish.py <sim.npz> <frames_dir> <sound.wav> <out.mp4> [frame_num out.png]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

d = np.load(sys.argv[1]); frames = Path(sys.argv[2]); wav, out = sys.argv[3], sys.argv[4]
FPS = int(d["fps"])
DUR = float(d["dur"])
CUR_NOTE = d["cur_note"]
N_NOTES = int(d["n_notes"])
TOTAL = len(CUR_NOTE)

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
    draw_fn(ImageDraw.Draw(im), (4, 3, 15, 255))
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(blur * K)).point(lambda v: min(255, int(v * alpha)))
    im = Image.new("RGBA", size, (4, 3, 15, 0))
    im.putalpha(a)
    return im


f_rule = font(64, 680)
RULE = "can you guess the song?"
rule = Image.new("RGBA", (W, round(130 * K)), (0, 0, 0, 0))
rpos = (W / 2, 65 * K)
rule.alpha_composite(glow_text(rule.size, lambda dr, c: dr.text(rpos, RULE, font=f_rule, fill=c, anchor="mm"), 10, 1.4))
ImageDraw.Draw(rule).text(rpos, RULE, font=f_rule, fill=(255, 255, 255, 255), anchor="mm")
f_sub = font(46, 660)
f_rev = font(74, 760)
f_comp = font(38, 600)

# Velvety top gradient mask so scrolled crystal bars fade gracefully behind the header text!
VIG_H = round(500 * K)
vig_arr = np.zeros((VIG_H, W, 4), np.uint8)
vig_arr[:, :, 0] = 10
vig_arr[:, :, 1] = 8
vig_arr[:, :, 2] = 26
u_v = np.linspace(0.0, 1.0, VIG_H)
vig_arr[:, :, 3] = np.clip(235.0 * ((1.0 - u_v) ** 1.45), 0, 235).astype(np.uint8)[:, None]
TOP_VIG = Image.fromarray(vig_arr, "RGBA")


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

    im.alpha_composite(TOP_VIG, (0, 0))
    im.alpha_composite(rule, (0, round(182 * K)))
    box = Image.new("RGBA", (W, round(200 * K)), (0, 0, 0, 0))
    if t < 3.6:
        sub = "listen closely..."
        p = (W / 2, 72 * K)
        box.alpha_composite(glow_text(box.size, lambda dr, c: dr.text(p, sub, font=f_sub, fill=c, anchor="mm"), 10, 1.3))
        ImageDraw.Draw(box).text(p, sub, font=f_sub, fill=(255, 214, 118, 240), anchor="mm")
    elif t < 8.4:
        sub = "comment when you hear it!"
        p = (W / 2, 72 * K)
        box.alpha_composite(glow_text(box.size, lambda dr, c: dr.text(p, sub, font=f_sub, fill=c, anchor="mm"), 10, 1.3))
        ImageDraw.Draw(box).text(p, sub, font=f_sub, fill=(140, 238, 255, 245), anchor="mm")
    else:
        dt = t - 8.4
        pop = np.exp(-dt / 0.16)
        fn = font(74 * (1 + 0.14 * pop), 760)
        p1, p2 = (W / 2, 68 * K), (W / 2, 138 * K)
        t1, t2 = "Für Elise", "Beethoven · 1810"
        box.alpha_composite(glow_text(box.size, lambda dr, c: (
            dr.text(p1, t1, font=fn, fill=c, anchor="mm"),
            dr.text(p2, t2, font=f_comp, fill=c, anchor="mm")), 12, 1.35))
        dr = ImageDraw.Draw(box)
        dr.text(p1, t1, font=fn, fill=(255, 212, 102, 255), anchor="mm")
        dr.text(p2, t2, font=f_comp, fill=(235, 232, 255, 235), anchor="mm")
    im.alpha_composite(box, (0, round(296 * K)))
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
