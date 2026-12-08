"""Put a green-screen walker into a world image (never.places trip walker, 2026-12-08).

    python neverplaces/tools/walkercomp.py <walker.jpg> <world.jpg> <out.jpg> [--head 0.42] [--grade 0.5]

Keys out the flat #00FF00 background (soft matte + green spill removal),
scales the walker so the top of the head sits at `head` of the frame height
and the cut-off hips sit on the bottom edge (the framing of the viral "how
was your trip?" Reels), centers it, then blends it into the world:
- grade: moves the walker's average colour part of the way toward the
  world's lower-middle area (0 = none, 1 = full), so a gold world warms her
  and an ice world cools her;
- light wrap: the world's light bleeds a few pixels over her outline, the
  way a real back-lit person looks, instead of a cut-out edge.
The same functions work per video frame for the walk clips later.
"""
from __future__ import annotations

import argparse

import numpy as np
from PIL import Image
from scipy import ndimage


def key(walker: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return (rgb with green spill removed, alpha 0..1)."""
    rgb = walker.astype(np.float32)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    greenness = g - np.maximum(r, b)                 # ~150+ on the screen, ~0 on skin/hair/cloth
    # 10 -> opaque, 55 -> clear. (A looser 30..90 kept the backlit flyaway
    # hairs half-transparent and lime-tinted: a yellow-green halo.)
    alpha = np.clip((55.0 - greenness) / 45.0, 0, 1)
    # keep only the walker (largest solid region), fill holes, soften the edge
    solid = alpha > 0.5
    labels, count = ndimage.label(solid)
    if count:
        sizes = ndimage.sum(solid, labels, range(1, count + 1))
        main = ndimage.binary_fill_holes(labels == int(np.argmax(sizes)) + 1)
        alpha = np.where(ndimage.binary_dilation(main, iterations=2), alpha, 0)
        alpha = np.maximum(alpha, main.astype(np.float32) * (alpha > 0.15))
    alpha = np.clip(ndimage.gaussian_filter(alpha, 0.8), 0, 1)
    # Edge pixels are a mix of hair and screen: take the screen's share out
    # (colour = a*fg + (1-a)*screen), otherwise a gold rim light + green
    # screen leaves a yellow-green halo (first test, 2026-12-08).
    screen = np.median(rgb[alpha < 0.02], axis=0) if (alpha < 0.02).any() else np.array([0, 255, 0], np.float32)
    a3 = np.maximum(alpha, 0.08)[..., None]
    fg = np.clip((rgb - (1 - a3) * screen) / a3, 0, 255)
    fg = np.where(alpha[..., None] > 0.98, rgb, fg)
    r, g, b = fg[..., 0], fg[..., 1], fg[..., 2]
    fg[..., 1] = np.minimum(g, np.maximum(r, b) + 8)          # then no pixel greener than its red/blue
    # Warm pixels (red >= blue) are never greener than red: gold light is
    # r > g > b. Nano Banana paints a gold rim light on a green screen as a
    # yellow-green glow; this turns it back to gold. Cyan/blue light (b > r)
    # is left alone.
    warm = fg[..., 0] >= fg[..., 2]
    fg[..., 1] = np.where(warm, np.minimum(fg[..., 1], fg[..., 0] * 0.96), fg[..., 1])
    # Green bounce from the screen soaks into the hair and white cloth, not
    # just the edges (brown hair came out olive, a white scarf mint, Reel 04
    # set 2026-12-08). No outfit is green, so cap green at the average of red
    # and blue everywhere ("average despill").
    fg[..., 1] = np.minimum(fg[..., 1], (fg[..., 0] + fg[..., 2]) / 2 + 6)
    # thin, see-through edge pixels: half their saturation (the over-bright
    # unmixed colour of a stray hair otherwise reads as a coloured fringe)
    edge = np.clip(1 - alpha, 0, 1)[..., None] * (alpha > 0)[..., None]
    lum = fg.mean(axis=2, keepdims=True)
    fg = fg + (lum - fg) * edge * 0.5
    return fg, alpha


def composite(walker_img: Image.Image, world_img: Image.Image, size=(1920, 1080),
              head: float = 0.42, grade: float = 0.5, wrap: float = 0.6, fit: dict | None = None,
              world: np.ndarray | None = None, area: float | None = None):
    """Composite one walker image. `area` (e.g. 0.30): scale her so the square
    root of her visible area is that share of the frame height, instead of
    placing her head at `head`. Returns the image; with `fit` given (from the
    first video frame) the walker keeps that exact scale, position and colour
    grade, so only her own movement shows. Pass `world` (float array at `size`)
    to use an already zoomed world frame."""
    out_w, out_h = size
    if world is None:
        world = np.asarray(world_img.convert("RGB").resize(size, Image.LANCZOS), np.float32)
    rgb, alpha = key(np.asarray(walker_img.convert("RGB")))
    if fit is None:
        ys, xs = np.nonzero(alpha > 0.5)
        top, bottom = ys.min(), alpha.shape[0]
        if area is not None:
            # same on-screen body size in every world, whatever the framing of
            # the walker image (knees-up vs hips-up made her smaller or bigger)
            scale = area * out_h / np.sqrt((alpha > 0.5).sum())
        else:
            scale = out_h * (1 - head) / (bottom - top)
        fit = {"cx": (xs.min() + xs.max()) / 2, "scale": scale}
    cx, scale = fit["cx"], fit["scale"]
    new_w, new_h = round(alpha.shape[1] * scale), round(alpha.shape[0] * scale)
    rgb_s = np.asarray(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).resize((new_w, new_h), Image.LANCZOS),
                       np.float32)
    a_s = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).resize((new_w, new_h), Image.LANCZOS),
                     np.float32) / 255
    # place: head top at head*H, bottom edge on the frame's bottom, centered
    x0 = round(out_w / 2 - cx * scale)
    y0 = out_h - new_h
    layer = np.zeros_like(world)
    mask = np.zeros(world.shape[:2], np.float32)
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    w = min(new_w - sx0, out_w - dx0)
    h = min(new_h - sy0, out_h - dy0)
    layer[dy0:dy0 + h, dx0:dx0 + w] = rgb_s[sy0:sy0 + h, sx0:sx0 + w]
    mask[dy0:dy0 + h, dx0:dx0 + w] = a_s[sy0:sy0 + h, sx0:sx0 + w]

    # grade toward the world's lower-middle colour (where she stands)
    if "gain" not in fit:
        region = world[int(out_h * 0.45):, int(out_w * 0.3):int(out_w * 0.7)].reshape(-1, 3).mean(axis=0)
        her = layer[mask > 0.5].mean(axis=0)
        gain = (region / np.maximum(her, 1)) ** grade
        gain[1] = min(gain[1], (gain[0] + gain[2]) / 2)   # the world's light may never turn her green
        fit["gain"] = gain / gain.mean() * (region.mean() / max(her.mean(), 1)) ** (grade * 0.5)  # hue + exposure
    layer = np.clip(layer * fit["gain"], 0, 255)

    # light wrap: blurred world light over her outline
    edge = np.clip(ndimage.gaussian_filter(1 - mask, 6) * mask, 0, 1)[..., None]
    glow = ndimage.gaussian_filter(world, (10, 10, 0))
    layer = layer + (np.maximum(glow, layer) - layer) * edge * wrap * 1.5

    out = world * (1 - mask[..., None]) + layer * mask[..., None]
    composite.last_fit = fit
    return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8))


def zoomed(world_img: Image.Image, size: tuple[int, int], z: float) -> np.ndarray:
    """The world pushed in by z around its center (the path's vanishing point)."""
    w, h = world_img.size
    cw, ch = w / z, h / z
    box = ((w - cw) / 2, (h - ch) / 2, (w + cw) / 2, (h + ch) / 2)
    return np.asarray(world_img.resize(size, Image.BICUBIC, box=box), np.float32)


def walk_video(walk: str, world_path: str, out: str, size=(1920, 1080), push: float = 1.08,
               parallax: bool = False, near: float = 0.30, far: float = 0.03, **kw) -> None:
    """Every frame of a green-screen walk clip over a world that pushes in by
    `push` over the clip (constant rate), at the clip's own frame rate.
    parallax=True moves the camera through the world with depth instead
    (tools/parallax.py): near things stream past, far things barely move."""
    import json, subprocess
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                      "stream=width,height,r_frame_rate", "-of", "json", walk],
                                     capture_output=True, text=True, check=True).stdout)["streams"][0]
    w, h = info["width"], info["height"]
    num, den = (int(v) for v in info["r_frame_rate"].split("/"))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", walk, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
    world_img = Image.open(world_path).convert("RGB")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                            f"{size[0]}x{size[1]}", "-r", f"{num}/{den}", "-i", "-", "-c:v", "libx264", "-crf", "16",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    fit = None
    n = len(frames)
    dolly = None
    if parallax:
        import sys
        sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
        from parallax import Dolly
        dolly = Dolly(world_path, size, near=near, far=far)
    for i, f in enumerate(frames):
        t = i / max(n - 1, 1)
        world = dolly.frame(t) if dolly else zoomed(world_img, size, push ** t)
        img = composite(Image.fromarray(f), None, size=size, fit=fit, world=world, **kw)
        fit = composite.last_fit
        enc.stdin.write(np.asarray(img).tobytes())
    enc.stdin.close()
    enc.wait()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("walker", help="walker image, or a green-screen walk clip (.mp4)")
    ap.add_argument("world")
    ap.add_argument("out")
    ap.add_argument("--push", type=float, default=1.08, help="video: world push-in over the clip")
    ap.add_argument("--parallax", action="store_true", help="video: depth dolly instead of a flat zoom")
    ap.add_argument("--near", type=float, default=0.30)
    ap.add_argument("--far", type=float, default=0.03)
    ap.add_argument("--size", default="1920x1080", help="output WxH, e.g. 1080x1920 for vertical")
    ap.add_argument("--head", type=float, default=0.42)
    ap.add_argument("--grade", type=float, default=0.5)
    ap.add_argument("--wrap", type=float, default=0.6)
    args = ap.parse_args()
    size = tuple(int(v) for v in args.size.split("x"))
    if args.walker.endswith(".mp4"):
        walk_video(args.walker, args.world, args.out, size=size, push=args.push, parallax=args.parallax,
                   near=args.near, far=args.far, head=args.head, grade=args.grade, wrap=args.wrap)
    else:
        composite(Image.open(args.walker), Image.open(args.world), head=args.head, grade=args.grade,
                  wrap=args.wrap).save(args.out, quality=95)
    print(args.out)


if __name__ == "__main__":
    main()
