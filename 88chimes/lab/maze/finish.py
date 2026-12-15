"""Selective neon crystal bloom, live BFS progress + "SOLVED!" HUD & encode for maze/.

    python3 finish.py <sim.npz> <frames_dir> <sound.wav> <out.mp4> [frame_num out.png]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

d = np.load(sys.argv[1]); frames = Path(sys.argv[2]); wav, out = sys.argv[3], sys.argv[4]
FPS = int(d["fps"])
wave_step_f = d["wave_step_f"]
d_goal = int(d["d_goal"])
n_path = int(d["n_path"])
t_found = float(d["t_found"])
t_gold1 = float(d["t_gold1"])
t_clear0 = float(d["t_clear0"])
TOTAL = len(wave_step_f)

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


f_rule = font(55, 680)
RULE = "watch light solve a crystal maze"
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
    h = np.clip((lum - 152) / 103, 0, 1) * np.clip((sat - 26) / 55, 0, 1)
    h1 = Image.fromarray(np.clip(a * h, 0, 255).astype(np.uint8))
    g = np.asarray(h1.filter(ImageFilter.GaussianBlur(8 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.76
    g += np.asarray(h1.filter(ImageFilter.GaussianBlur(28 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.88
    x = np.asarray(im).astype(np.float32)
    im = Image.fromarray((255 - (255 - x) * (1 - np.clip(g, 0, 255) / 255)).astype(np.uint8)).convert("RGBA")

    im.alpha_composite(rule, (0, round(170 * K)))
    box = Image.new("RGBA", (W, round(180 * K)), (0, 0, 0, 0))

    if t < t_found:
        st = int(round(float(wave_step_f[f])))
        lbl = f"searching · step {st}"
        fn = font(50, 700)
        p = (W / 2, 62 * K)
        box.alpha_composite(glow_text(box.size, lambda dr, c: dr.text(p, lbl, font=fn, fill=c, anchor="mm"), 10, 1.35))
        ImageDraw.Draw(box).text(p, lbl, font=fn, fill=(105, 238, 255, 245), anchor="mm")
    elif t < t_gold1:
        lbl = "EXIT FOUND · TRACING PATH..."
        fn = font(48, 740)
        p = (W / 2, 62 * K)
        box.alpha_composite(glow_text(box.size, lambda dr, c: dr.text(p, lbl, font=fn, fill=c, anchor="mm"), 10, 1.35))
        ImageDraw.Draw(box).text(p, lbl, font=fn, fill=(255, 224, 128, 255), anchor="mm")
    else:
        dt = t - t_gold1
        pop = np.exp(-dt / 0.16)
        fade = 1.0 if t < t_clear0 else max(0.0, 1.0 - (t - t_clear0) / 0.70)
        alpha = int(255 * fade)
        if alpha > 5:
            fn = font(64 * (1 + 0.14 * pop), 760)
            p1, p2 = (W / 2, 58 * K), (W / 2, 126 * K)
            t1, t2 = "SOLVED!", f"shortest path · {n_path} steps"
            if alpha > 60:
                box.alpha_composite(glow_text(box.size, lambda dr, c: (
                    dr.text(p1, t1, font=fn, fill=c, anchor="mm"),
                    dr.text(p2, t2, font=f_sub, fill=c, anchor="mm")), 12, 1.35 * fade))
            dr = ImageDraw.Draw(box)
            dr.text(p1, t1, font=fn, fill=(255, 226, 118, alpha), anchor="mm")
            dr.text(p2, t2, font=f_sub, fill=(140, 240, 255, int(240 * fade)), anchor="mm")

    im.alpha_composite(box, (0, round(282 * K)))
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
