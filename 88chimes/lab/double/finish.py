"""Text, live counter and encode for the doubling balls.

    python3 finish.py <sim.npz> <frames_dir> <sound.wav> <out.mp4> [still_frame out.png]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

d = np.load(sys.argv[1]); frames = Path(sys.argv[2]); wav, out = sys.argv[3], sys.argv[4]
FPS, N, Y = int(d["fps"]), d["n"], d["x"][:, :, 1]
OPEN = float(d["full"]) + float(d["hold"])
files = sorted(frames.glob("f_*.png")); FR = len(files)
W, H = Image.open(files[0]).size
K = W / 1080
FONT = Path("/home/lm1/BibleVerseDaily/softspots/assets/fonts/Fraunces-Variable.ttf")


def font(size, weight=700):
    f = ImageFont.truetype(str(FONT), round(size * K)); f.set_variation_by_axes([72, weight, 100, 0]); return f


count = np.ones(FR, int)
for f in range(FR):
    if f < len(N):
        count[f] = N[f] if f / FPS < OPEN else int((Y[f, :N[f]] > -1.08).sum())
    else:
        count[f] = 1 if f > len(N) + 0.42 * (FR - len(N)) else 0
pop = np.zeros(FR); last = -99                         # a small jump at every power of two
for f in range(1, FR):
    if count[f] > count[f - 1] and int(np.log2(max(1, count[f]))) > int(np.log2(max(1, count[f - 1]))):
        last = f
    pop[f] = np.exp(-(f - last) / 7.0) if f - last < 60 else 0
RULE = "every bounce, it doubles"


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


def frame(f):
    im = Image.open(files[f]).convert("RGBA")
    im.alpha_composite(rule, (0, round(180 * K)))
    if count[f] > 0:
        fn = font(146 * (1 + 0.16 * pop[f]), 760)
        box = Image.new("RGBA", (W, round(230 * K)), (0, 0, 0, 0)); p = (W / 2, 115 * K); s = f"{count[f]:,}"
        box.alpha_composite(glow_text(box.size, lambda dr, c: dr.text(p, s, font=fn, fill=c, anchor="mm"), 12, 1.2))
        ImageDraw.Draw(box).text(p, s, font=fn, fill=(255, 203, 84, 255), anchor="mm")
        im.alpha_composite(box, (0, round(292 * K)))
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
