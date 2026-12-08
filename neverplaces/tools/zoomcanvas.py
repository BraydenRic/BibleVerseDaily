"""Outpaint canvas for an infinite-zoom level (never.places, 2026-12-08).

    python neverplaces/tools/zoomcanvas.py <inner.jpg> <out.png> [scale]

Puts the inner level, shrunk by `scale` (default 3), in the exact center of
a 1536x2752 (9:16) canvas filled with flat mid-gray. Upload it to Flow as an
ingredient and ask Nano Banana Pro to paint the bigger world around it; the
renderer later pastes the real inner image back over that same center
rectangle, so the canvas geometry here and in zoomrender.py must match.
"""
import sys

from PIL import Image

W, H = 1536, 2752


def inner_box(scale: float) -> tuple[int, int, int, int]:
    """Left, top, right, bottom of the inner level inside its container."""
    w, h = round(W / scale), round(H / scale)
    left, top = (W - w) // 2, (H - h) // 2
    return left, top, left + w, top + h


def main(inner: str, out: str, scale: float = 3.0) -> None:
    canvas = Image.new("RGB", (W, H), (128, 128, 128))
    box = inner_box(scale)
    im = Image.open(inner).convert("RGB").resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS)
    canvas.paste(im, box[:2])
    canvas.save(out)
    print(out, box)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 3.0)
