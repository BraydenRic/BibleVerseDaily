"""Selective bloom, rule text, live 4-color race tracker + winner banner & encode for race/.

    python3 finish.py <sim.npz> <frames_dir> <sound.wav> <out.mp4> [frame_num out.png]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

d = np.load(sys.argv[1]); frames = Path(sys.argv[2]); wav, out = sys.argv[3], sys.argv[4]
FPS = int(d["fps"])
N_RINGS = int(d["n_rings"])
RIDX = d["ridx"]
T_WIN = float(d["t_win"])
WINNER = int(d["winner"])
RET_START = int(d["ret_start"])
ORB_RGB = d["orb_rgb"]
NAMES = ["GOLD", "ROSE", "CYAN", "MINT"]
TOTAL = len(RIDX)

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
    draw_fn(ImageDraw.Draw(im), (4, 3, 14, 255))
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(blur * K)).point(lambda v: min(255, int(v * alpha)))
    im = Image.new("RGBA", size, (4, 3, 14, 0))
    im.putalpha(a)
    return im


f_rule = font(58, 680)
RULE = "pick your color before it starts"
rule = Image.new("RGBA", (W, round(130 * K)), (0, 0, 0, 0))
rpos = (W / 2, 65 * K)
rule.alpha_composite(glow_text(rule.size, lambda dr, c: dr.text(rpos, RULE, font=f_rule, fill=c, anchor="mm"), 10, 1.4))
ImageDraw.Draw(rule).text(rpos, RULE, font=f_rule, fill=(255, 255, 255, 255), anchor="mm")

f_pill = font(29, 720)
f_sub = font(42, 620)
WIN_RGB = tuple(int(round(c * 255)) for c in ORB_RGB[WINNER])


def frame(i):
    im = Image.open(files[i]).convert("RGB")
    f = int(files[i].stem[2:])
    t = f / FPS
    # Selective highlight bloom
    a = np.asarray(im.resize((W // 4, H // 4), Image.BILINEAR)).astype(np.float32)
    lum = a.max(2, keepdims=True)
    sat = lum - a.min(2, keepdims=True)
    h = np.clip((lum - 165) / 90, 0, 1) * np.clip((sat - 35) / 55, 0, 1)
    h1 = Image.fromarray(np.clip(a * h, 0, 255).astype(np.uint8))
    g = np.asarray(h1.filter(ImageFilter.GaussianBlur(7 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.72
    g += np.asarray(h1.filter(ImageFilter.GaussianBlur(26 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.84
    x = np.asarray(im).astype(np.float32)
    im = Image.fromarray((255 - (255 - x) * (1 - np.clip(g, 0, 255) / 255)).astype(np.uint8)).convert("RGBA")

    im.alpha_composite(rule, (0, round(182 * K)))

    # Between T_WIN and RET_START + 25: triumphant winner pop banner!
    if T_WIN <= t and f < RET_START + 30:
        dt = t - T_WIN
        pop = np.exp(-dt / 0.16)
        fn = font(118 * (1 + 0.18 * pop), 780)
        box = Image.new("RGBA", (W, round(240 * K)), (0, 0, 0, 0))
        title = f"{NAMES[WINNER]} WINS!"
        sub = "send this to whoever lost"
        p1, p2 = (W / 2, 85 * K), (W / 2, 178 * K)
        box.alpha_composite(glow_text(box.size, lambda dr, c: (
            dr.text(p1, title, font=fn, fill=c, anchor="mm"),
            dr.text(p2, sub, font=f_sub, fill=c, anchor="mm")), 12, 1.35))
        dr = ImageDraw.Draw(box)
        dr.text(p1, title, font=fn, fill=(*WIN_RGB, 255), anchor="mm")
        dr.text(p2, sub, font=f_sub, fill=(242, 240, 255, 240), anchor="mm")
        im.alpha_composite(box, (0, round(308 * K)))
    else:
        # Clean 4-pill live race progress strip (each jewel color + current ring 1/6..6/6)
        bar = Image.new("RGBA", (W, round(110 * K)), (0, 0, 0, 0))
        dr = ImageDraw.Draw(bar)
        r_vals = RIDX[f]
        mx = int(r_vals.max())
        centers = [W * 0.16, W * 0.385, W * 0.615, W * 0.84]
        for k in range(4):
            cx, cy = centers[k], 54 * K
            rgb = tuple(int(round(c * 255)) for c in ORB_RGB[k])
            is_lead = (int(r_vals[k]) == mx) and (mx > 0)
            pw, ph = 108 * K, 34 * K
            bg_a = 155 if is_lead else 95
            bd_a = 255 if is_lead else 145
            dr.rounded_rectangle([cx - pw, cy - ph, cx + pw, cy + ph], radius=round(22 * K),
                                 fill=(18, 15, 28, bg_a), outline=(*rgb, bd_a), width=max(2, round((3.2 if is_lead else 2.0) * K)))
            # Glowing jewel dot cleanly separated from label
            dr.ellipse([cx - pw + 14 * K, cy - 10 * K, cx - pw + 34 * K, cy + 10 * K], fill=(*rgb, 255))
            ring_disp = min(N_RINGS, int(r_vals[k]) + 1)
            lbl = f"{NAMES[k]} {ring_disp}/{N_RINGS}"
            dr.text((cx + 18 * K, cy), lbl, font=f_pill, fill=(255, 255, 255, 245), anchor="mm")
        im.alpha_composite(bar, (0, round(315 * K)))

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
