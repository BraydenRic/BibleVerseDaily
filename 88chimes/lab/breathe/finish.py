"""Selective zen lotus bloom, guided "INHALE / HOLD / EXHALE" pacing HUD & encode for breathe/.

    python3 finish.py <sim.npz> <frames_dir> <sound.wav> <out.mp4> [frame_num out.png]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

d = np.load(sys.argv[1]); frames = Path(sys.argv[2]); wav, out = sys.argv[3], sys.argv[4]
FPS = int(d["fps"])
phase_id = d["phase_id"]
phase_u = d["phase_u"]
TOTAL = len(phase_id)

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
    draw_fn(ImageDraw.Draw(im), (2, 5, 16, 255))
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(blur * K)).point(lambda v: min(255, int(v * alpha)))
    im = Image.new("RGBA", size, (2, 5, 16, 0))
    im.putalpha(a)
    return im


f_rule = font(52, 660)
RULE = "stop scrolling · breathe with this"
rule = Image.new("RGBA", (W, round(130 * K)), (0, 0, 0, 0))
rpos = (W / 2, 65 * K)
rule.alpha_composite(glow_text(rule.size, lambda dr, c: dr.text(rpos, RULE, font=f_rule, fill=c, anchor="mm"), 10, 1.4))
ImageDraw.Draw(rule).text(rpos, RULE, font=f_rule, fill=(255, 255, 255, 250), anchor="mm")
f_sub = font(38, 600)

PHASES = {
    0: ("INHALE", "slowly through your nose...", (148, 232, 255)),
    1: ("HOLD", "feel the stillness...", (255, 226, 138)),
    2: ("EXHALE", "let your shoulders drop...", (255, 186, 218)),
    3: ("REST", "stay for one more breath", (185, 222, 255)),
}


def frame(i):
    im = Image.open(files[i]).convert("RGB")
    f = int(files[i].stem[2:])
    a = np.asarray(im.resize((W // 4, H // 4), Image.BILINEAR)).astype(np.float32)
    lum = a.max(2, keepdims=True)
    sat = lum - a.min(2, keepdims=True)
    h = np.clip((lum - 148) / 105, 0, 1) * np.clip((sat - 22) / 55, 0, 1)
    h1 = Image.fromarray(np.clip(a * h, 0, 255).astype(np.uint8))
    g = np.asarray(h1.filter(ImageFilter.GaussianBlur(10 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.78
    g += np.asarray(h1.filter(ImageFilter.GaussianBlur(30 * K)).resize((W, H), Image.BICUBIC)).astype(np.float32) * 0.90
    x = np.asarray(im).astype(np.float32)
    im = Image.fromarray((255 - (255 - x) * (1 - np.clip(g, 0, 255) / 255)).astype(np.uint8)).convert("RGBA")

    im.alpha_composite(rule, (0, round(170 * K)))
    box = Image.new("RGBA", (W, round(195 * K)), (0, 0, 0, 0))
    pid = int(phase_id[f])
    u = float(phase_u[f])
    t1, t2, rgb = PHASES[pid]
    # Gentle smooth fade-in / fade-out at phase boundaries so text breathes calmly!
    alpha_f = min(1.0, u / 0.14) * min(1.0, (1.0 - u) / 0.14)
    alpha = int(250 * max(0.15, alpha_f))
    fn = font(68, 740)
    p1, p2 = (W / 2, 62 * K), (W / 2, 134 * K)
    box.alpha_composite(glow_text(box.size, lambda dr, c: (
        dr.text(p1, t1, font=fn, fill=c, anchor="mm"),
        dr.text(p2, t2, font=f_sub, fill=c, anchor="mm")), 12, 1.3 * (alpha / 255.0)))
    dr = ImageDraw.Draw(box)
    dr.text(p1, t1, font=fn, fill=(*rgb, alpha), anchor="mm")
    dr.text(p2, t2, font=f_sub, fill=(220, 232, 248, int(alpha * 0.92)), anchor="mm")
    im.alpha_composite(box, (0, round(285 * K)))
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
