"""Cut the opening out of a dream-flight world image along its real edge (2026-12-09).

    python neverplaces/tools/holemask.py IMAGE OUT.png cx cy rx ry [--grow 1.25]

The oval (cx, cy, rx, ry, original image pixels) is a rough guess of the
opening. GrabCut separates the opening (sky / landscape seen through it)
from the rock, snow or cloud rim around it: inside 0.6x the oval is surely
opening, outside `grow`x is surely rim, in between it decides. The result is
the biggest connected region touching the oval's centre, holes filled,
edges smoothed, saved as an 8-bit mask (255 = opening).

Why: a feathered oval (zoomloop's default "hole") lets the next world show
over the rim in a wide see-through ring and looks like a round sticker;
the user found the zoom "weird" (2026-12-09). A mask that follows the
painted edge keeps the rim solid, so the camera really flies through it.
"""
from __future__ import annotations

import argparse

import cv2
import numpy as np
from scipy import ndimage


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("image")
    ap.add_argument("out")
    ap.add_argument("cx", type=float)
    ap.add_argument("cy", type=float)
    ap.add_argument("rx", type=float)
    ap.add_argument("ry", type=float)
    ap.add_argument("--grow", type=float, default=1.25, help="beyond this many radii it is surely rim")
    ap.add_argument("--sure", type=float, default=0.6, help="within this many radii it is surely opening")
    args = ap.parse_args()

    img = cv2.imread(args.image)
    h, w = img.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    dist = np.sqrt(((xs - args.cx) / args.rx) ** 2 + ((ys - args.cy) / args.ry) ** 2)
    init = np.full((h, w), cv2.GC_BGD, np.uint8)
    init[dist < args.grow] = cv2.GC_PR_BGD
    init[dist < 1.0] = cv2.GC_PR_FGD
    init[dist < args.sure] = cv2.GC_FGD
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(img, init, None, bgd, fgd, 8, cv2.GC_INIT_WITH_MASK)
    opening = (init == cv2.GC_FGD) | (init == cv2.GC_PR_FGD)

    labels, _ = ndimage.label(opening)
    keep = labels[int(args.cy), int(args.cx)]
    opening = ndimage.binary_fill_holes(labels == keep)
    opening = ndimage.binary_opening(opening, iterations=4)       # drop thin wisps
    soft = ndimage.gaussian_filter(opening.astype(np.float32), 2.0)
    cv2.imwrite(args.out, np.clip(soft * 255, 0, 255).astype(np.uint8))
    yy, xx = np.nonzero(opening)
    print(f"{args.out}: bbox x {xx.min()}..{xx.max()}, y {yy.min()}..{yy.max()}, "
          f"area {opening.mean() * 100:.1f}% of the image")


if __name__ == "__main__":
    main()
