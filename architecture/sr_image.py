"""Upscale still images with Real-ESRGAN (realesr-general-x4v3), in place.

Why: when Nano Banana 3 hits its daily limit we fall back to Nano Banana 2.1
(or Pro), which only outputs 768x1376. Beat-cut stills render at 1440x2560,
so a plain resize would look soft next to NB3's native 1530x2720. Same model
and weights as sr_upscale.py (the clip upscaler): x4, then an area downscale
to 2720 px tall (NB3's height), which averages away model noise.

Only images narrower than --min-width are touched, so NB3 files pass through.
The 768-wide original is kept next to it as NAME.768.jpg (not committed).
Run with the RIFE venv: ~/rifeenv/bin/python architecture/sr_image.py DIR_OR_FILES...
"""
import argparse
import os
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch.nn import functional as F

sys.path.insert(0, os.path.dirname(__file__))
from sr_upscale import WEIGHTS, SRVGGNetCompact  # noqa: E402

TARGET_HEIGHT = 2720


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--min-width", type=int, default=1200, help="skip images at least this wide")
    args = ap.parse_args()

    files = []
    for p in map(Path, args.paths):
        files += sorted(p.rglob("*.jpg")) if p.is_dir() else [p]
    files = [f for f in files if not f.name.endswith(".768.jpg")]

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    net = SRVGGNetCompact().to(device).eval()
    state = torch.load(WEIGHTS, map_location=device, weights_only=True)
    net.load_state_dict(state.get("params", state))
    if device.type == "cuda":
        net = net.half()

    done = 0
    with torch.no_grad():
        for f in files:
            img = Image.open(f).convert("RGB")
            if img.width >= args.min_width:
                continue
            out_w = round(img.width * TARGET_HEIGHT / img.height)
            x = torch.from_numpy(np.asarray(img).copy()).to(device).permute(2, 0, 1)[None].float() / 255.0
            if device.type == "cuda":
                x = x.half()
            y = net(x).float().clamp(0, 1)
            y = F.interpolate(y, size=(TARGET_HEIGHT, out_w), mode="area")
            img.save(f.with_suffix(".768.jpg"), quality=95)
            Image.fromarray((y[0].permute(1, 2, 0) * 255).round().byte().cpu().numpy()).save(f, quality=95)
            done += 1
    print(f"upscaled {done} of {len(files)} images to {TARGET_HEIGHT} px tall")


if __name__ == "__main__":
    main()
