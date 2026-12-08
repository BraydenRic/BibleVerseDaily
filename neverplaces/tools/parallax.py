"""Fake a forward camera move through a still world image, with real parallax.

Used by tools/walkercomp.py for the trip-walker Reels (user, 2026-12-08: a
plain zoom "looks weird cuz the background isn't moving": a uniform zoom
moves the near bridge rail and the far islands at the same rate).

1. Depth: Depth Anything V2 Small (Hugging Face "depth-anything/
   Depth-Anything-V2-Small-hf", run with transformers + CPU torch; not in
   the repo requirements, see trip-walker.md). Cached next to the image as
   <name>.depth.png (bright = near).
2. Motion: the camera moves forward toward the vanishing point `center`. A
   point with nearness d (0 far .. 1 near) at time t (0..1 of the shot) is
   magnified by 1 / (1 - t * (far + (near - far) * d)) around the center,
   so the path at her feet streams past while the horizon barely moves.
   Rendered by backward warping with a few fixed-point steps (the source
   pixel's own depth decides how far it moved).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage


def depth_map(image_path: str | Path) -> np.ndarray:
    """Nearness 0..1 (1 = closest), same size as the image; cached."""
    path = Path(image_path)
    cache = path.with_suffix(".depth.png")
    if not cache.exists():
        from transformers import pipeline
        pipe = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf", device="cpu")
        pipe(Image.open(path).convert("RGB"))["depth"].save(cache)
    d = np.asarray(Image.open(cache).convert("L"), np.float32) / 255
    d = ndimage.gaussian_filter(d, 2)                 # soft depth edges warp without tearing
    return (d - d.min()) / max(d.max() - d.min(), 1e-6)


class Dolly:
    def __init__(self, image_path: str | Path, size: tuple[int, int], crop: str = "center",
                 center: tuple[float, float] = (0.5, 0.5), far: float = 0.03, near: float = 0.30):
        """size = output (w, h); the image is cropped to that aspect (crop="center")
        and scaled to it. far/near = how much the farthest/nearest things are
        magnified by the end of the shot (as 1/(1-x))."""
        img = Image.open(image_path).convert("RGB")
        depth = Image.fromarray((depth_map(image_path) * 255).astype(np.uint8))
        w, h = img.size
        out_w, out_h = size
        if w / h > out_w / out_h:                      # too wide: crop the sides
            cw = round(h * out_w / out_h)
            box = ((w - cw) // 2, 0, (w - cw) // 2 + cw, h)
        else:
            ch = round(w * out_h / out_w)
            box = (0, (h - ch) // 2, w, (h - ch) // 2 + ch)
        # work at 1.25x the output so the magnified middle stays sharp
        self.ws = (round(out_w * 1.25), round(out_h * 1.25))
        self.img = np.asarray(img.crop(box).resize(self.ws, Image.LANCZOS), np.float32)
        self.depth = np.asarray(depth.crop(box).resize(self.ws, Image.BILINEAR), np.float32) / 255
        self.size = size
        self.center = (center[0] * self.ws[0], center[1] * self.ws[1])
        self.far, self.near = far, near
        yy, xx = np.mgrid[0:self.ws[1], 0:self.ws[0]].astype(np.float32)
        self.xx, self.yy = xx, yy

    def frame(self, t: float) -> np.ndarray:
        """The world at shot time t (0..1), float RGB at the output size."""
        cx, cy = self.center
        px, py = self.xx, self.yy
        for _ in range(4):                             # source pixel whose own depth maps it here
            d = ndimage.map_coordinates(self.depth, [py, px], order=1, mode="nearest")
            mag = 1.0 / (1.0 - t * (self.far + (self.near - self.far) * d))
            px = cx + (self.xx - cx) / mag
            py = cy + (self.yy - cy) / mag
        out = np.stack([ndimage.map_coordinates(self.img[..., c], [py, px], order=1, mode="nearest")
                        for c in range(3)], axis=-1)
        return np.asarray(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize(self.size, Image.LANCZOS),
                          np.float32)
