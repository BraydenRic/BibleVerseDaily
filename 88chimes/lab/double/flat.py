"""Quick flat contact sheet of a simulation: python3 flat.py sim.npz out.png [n_tiles]"""
import sys
import numpy as np
from PIL import Image, ImageDraw
d = np.load(sys.argv[1]); X, R, G, N = d["x"], d["r"], d["gen"], d["n"]
k = int(sys.argv[3]) if len(sys.argv) > 3 else 16
idx = np.linspace(0, len(N) - 1, k).astype(int)
import colorsys
S, H = 330, 560
sh = Image.new("RGB", (S * (k // 2), H * 2))
for q, f in enumerate(idx):
    im = Image.new("RGB", (S * 2, H * 2), (14, 14, 30)); dr = ImageDraw.Draw(im); c = (S, 330); s = 290
    dr.ellipse((c[0] - s, c[1] - s, c[0] + s, c[1] + s), outline=(230, 190, 90), width=8)
    for i in range(N[f]):
        x, y = c[0] + X[f, i, 0] * s, c[1] - X[f, i, 1] * s; r = R[f, i] * s
        col = tuple(int(255 * v) for v in colorsys.hsv_to_rgb((0.12 - G[f, i] * 0.065) % 1, .75, 1))
        dr.ellipse((x - r, y - r, x + r, y + r), fill=col)
    dr.text((10, 10), f"{f / 60:.2f}s  {N[f]}", fill="white")
    sh.paste(im.resize((S, H), Image.LANCZOS), ((q % (k // 2)) * S, (q // (k // 2)) * H))
sh.save(sys.argv[2])
