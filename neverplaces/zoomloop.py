"""Render a perfectly looping infinite-zoom Reel (never.places, 2026-12-08).

    python -m neverplaces.zoomloop neverplaces/reels/03 [zoom.json] [--frames 0,60,120] [--preview]

Reads <folder>/zoom.json:
  "levels"   in zoom-in order. Each level is a 9:16 image and says where the
             NEXT level sits inside it ("child"); the last level's child is
             the first level again, which is what makes the loop:
               {"image": "levels/w2.jpg", "child": {"scale": 3}}
                   the next level fills the centered 1/scale rectangle (the
                   outpaint canvas geometry of tools/zoomcanvas.py)
               {"image": "levels/w1.jpg", "child": {"portal": "green"}}
                   the next level shows through the flat green area of this
                   image (a chroma-key portal), filling the 9:16 rectangle
                   that just covers it
               {"image": "worlds/1.jpg", "child": {"hole": [cx, cy, rx, ry], "scale": 3.4}}
                   (2026-12-09, dream flight) the next level shows through an
                   oval opening painted in this image (pixels of the original
                   image): the image is cropped so the opening is dead center,
                   a soft oval mask ("hole_feather", fraction of the radius,
                   default 0.3) lets the next level through, and the next
                   level fills the centered 1/scale rectangle (default: the
                   smallest 9:16 box that covers the oval). Give every level
                   the same "scale" so the speed is the same in each.
                   Better: add "mask": "masks/1.png" from tools/holemask.py,
                   cut along the painted edge (then "hole" is only its rough
                   guess and the mask's box sets the centre and size).
  "level_seconds"  (optional) seconds per level, e.g. the song's cut
             intervals: each level's next one fills the frame exactly on its
             cut. "ramp": {"amount": A, "peak": p} (optional) speeds the camera
             up toward fraction p of each level and slows it after, by
             1 +/- A; with equal levels the speed stays continuous across
             levels and across the loop point.
  "rim_fade"  (optional, fraction of a level) fade out the wall of an opening
             the camera has flown through instead of letting it hang at the
             frame edges (see render_frame).
  "video"   (optional, on a level, 2026-12-09) a Flow clip made from that
             level's image with a locked-off camera (only clouds/water move):
             the level shows the clip instead of the still, looping every
             "loop_seconds" (top level; half the Reel works) with a
             "crossfade" (seconds, default 0.6) from the clip's end into its
             start. The clip must line up with the image (same framing).
             "loop_seam" (seconds of the Reel) puts the loop's restart where
             it is hardest to see, e.g. while that world's wall flies out.
  "visual_lead"  (optional, seconds) run the flight this much ahead of the
             music, so the change you see lands on the beat you hear.
  "motion_blur"  (optional) {"samples": n, "shutter": 0.5}: each frame is the
             average of n renders spread over that part of a frame interval.
  "seconds_per_3x"  zoom speed: time for a 3x zoom (constant all the way, so
                    the loop point has no speed change)
  "seconds"  optional total length instead; overrides seconds_per_3x
  "size"     output [w, h] (default [1080, 1920]), "fps" (default 30)
  "feather"  soft edge of a pasted level, as a fraction of its width (0.025);
             a level's "child" can set its own (wider for plain space, where
             a slightly different shade would show as a box). "match"
             (default on) keeps the outer level's pixels where it painted
             over the inner one from the edge; "match_range" [low, high]
             tunes it, "match_band" (fraction of the width) limits it to a
             thin border: use that when the inner level was regenerated
             AFTER the outer one, or old repaint ghosts show through.
  "song", "song_start", "gain_db"  optional audio (neverplaces/sounds/ or an
             absolute path). With "seconds" from tools/loopfit.py every level
             change lands on a beat; "loop_crossfade" (0.25 s) blends the music
             after the loop's end into its start so the restart is seamless.
             --remux redoes only the audio of an already rendered file.
  "out"      output file (default reel.mp4)

Why it loops: the camera moves at a constant rate in log-zoom. Within level
i it follows the similarity transform that maps level i's full frame onto
its child's rectangle, so when local zoom reaches the child's scale the view
IS the child's full frame. After the last level the view is level 0's full
frame again: frame N equals frame 0 exactly, so the Reel's restart is
invisible.

Quality: every level keeps a mipmap pyramid; each layer is sampled from the
pyramid level within 2x of its on-screen size (bicubic), so far-away inner
levels don't shimmer and near ones stay sharp.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
ANCESTORS = 2          # outer levels drawn behind the current one (see render_frame)


def pyramid(im: Image.Image, smallest: int = 24) -> list[Image.Image]:
    levels = [im]
    while min(levels[-1].size) > smallest * 2:
        w, h = levels[-1].size
        levels.append(levels[-1].resize((w // 2, h // 2), Image.LANCZOS))
    return levels


@dataclass
class Level:
    image: Image.Image                      # RGB, full size
    rect: tuple[float, float, float, float]  # child's rectangle (x, y, w, h) in this image's pixels
    mask: Image.Image                        # L, full size: where the child shows (255) in this image
    mips: list[Image.Image] = field(default_factory=list)
    mask_mips: list[Image.Image] = field(default_factory=list)
    clip: "LoopClip | None" = None          # moving picture instead of the still (see LoopClip)

    @property
    def size(self) -> tuple[int, int]:
        return self.image.size

    @property
    def scale(self) -> float:
        return self.size[0] / self.rect[2]


def green_mask(im: Image.Image) -> np.ndarray:
    """The chroma-key portal: the largest flat-green region, edges softened."""
    a = np.asarray(im.convert("RGB")).astype(np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    hard = (g > 140) & (g - np.maximum(r, b) > 60)
    labels, count = ndimage.label(hard)
    if count == 0:
        raise SystemExit("no green portal found")
    sizes = ndimage.sum(hard, labels, range(1, count + 1))
    portal = labels == (int(np.argmax(sizes)) + 1)
    portal = ndimage.binary_fill_holes(portal)
    portal = ndimage.binary_dilation(portal, iterations=3)       # swallow the green fringe
    soft = ndimage.gaussian_filter(portal.astype(np.float32), 1.2)
    return np.clip(soft * 255, 0, 255).astype(np.uint8)


def center_on_portal(im: Image.Image) -> Image.Image:
    """Crop to the largest same-shape frame centered on the green portal.

    Every outpainted level has its child exactly in the middle, so the zoom
    heads straight for the screen center. A portal that sits off-center (the
    crystal ball was at 57% of the height) makes the camera drift toward it
    during that level and change direction at the level switches: the
    up/down wobble the user saw in v1 (2026-12-08). Centering it removes it.
    """
    w, h = im.size
    ys, xs = np.nonzero(green_mask(im) > 127)
    cx, cy = (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2
    half_h = min(cy, h - cy, min(cx, w - cx) * h / w)
    half_w = half_h * w / h
    box = (round(cx - half_w), round(cy - half_h), round(cx + half_w), round(cy + half_h))
    return im.crop(box)


def rect_mask(size: tuple[int, int], rect: tuple[float, float, float, float], feather: float) -> np.ndarray:
    w, h = size
    x, y, rw, rh = rect
    f = max(1.0, feather * rw)
    xs = np.arange(w) + 0.5
    ys = np.arange(h) + 0.5
    ax = np.clip(np.minimum(xs - x, x + rw - xs) / f, 0, 1)
    ay = np.clip(np.minimum(ys - y, y + rh - ys) / f, 0, 1)
    return (np.outer(ay, ax) * 255).astype(np.uint8)


def overlay_mask(parent: Image.Image, child: Image.Image, rect: tuple[int, int, int, int],
                 low: float, high: float, band: float | None = None) -> np.ndarray:
    """1 where the child should show inside its rectangle, 0 where the parent's repaint must stay.

    Outpainting repaints the center a little; mostly that's harmless (the real
    child image is sharper, so it wins). But sometimes the outer level paints
    something OVER the inner one on purpose: steam drifting in, window bars,
    a rounded frame corner. Those differ strongly from the child and reach the
    rectangle's edge; keeping them (only the parts connected to the edge, so
    no blurry holes open up in the middle) lets them fly past the camera.
    """
    x, y, w, h = rect
    p = np.asarray(parent.crop((x, y, x + w, y + h)), np.float32)
    c = np.asarray(child.resize((w, h), Image.LANCZOS), np.float32)
    p = ndimage.gaussian_filter(p, (2, 2, 0))
    c = ndimage.gaussian_filter(c, (2, 2, 0))
    diff = np.abs(p - c).mean(axis=2)
    keep_parent = diff > low
    labels, count = ndimage.label(keep_parent)
    edge = set(np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))) - {0}
    keep_parent = np.isin(labels, list(edge))
    if band:                                  # only this close to the edge (a frame), never deeper
        yy, xx = np.mgrid[0:h, 0:w]
        near = np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy]) < band * w
        keep_parent &= near
    strength = np.clip((diff - low) / (high - low), 0, 1) * keep_parent
    strength = ndimage.gaussian_filter(strength, 2.0)
    return 1.0 - np.clip(strength, 0, 1)


def center_on_hole(im: Image.Image, hole: list[float]) -> tuple[Image.Image, tuple[float, float, float, float]]:
    """Crop to the largest same-shape frame centered on an oval opening (see center_on_portal)."""
    cx, cy, rx, ry = (float(v) for v in hole)
    w, h = im.size
    half_h = min(cy, h - cy, min(cx, w - cx) * h / w)
    half_w = half_h * w / h
    box = (round(cx - half_w), round(cy - half_h), round(cx + half_w), round(cy + half_h))
    return im.crop(box), (cx - box[0], cy - box[1], rx, ry)


def oval_mask(size: tuple[int, int], hole: tuple[float, float, float, float], feather: float) -> np.ndarray:
    """255 inside the opening, a smooth edge `feather` (fraction of the radius) wide centered on its outline."""
    w, h = size
    cx, cy, rx, ry = hole
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    dist = np.sqrt(((xs - cx) / rx) ** 2 + ((ys - cy) / ry) ** 2)     # 1.0 on the outline
    t = np.clip((1.0 + feather / 2 - dist) / feather, 0, 1)
    return (t * t * (3 - 2 * t) * 255).astype(np.uint8)


def load_levels(folder: Path, spec: dict) -> list[Level]:
    feather = float(spec.get("feather", 0.025))
    entries = spec["levels"]
    images = [Image.open(folder / e["image"]).convert("RGB") for e in entries]
    holes: dict[int, tuple[float, float, float, float]] = {}
    masks: dict[int, np.ndarray] = {}
    boxes: dict[int, tuple] = {}
    for idx, entry in enumerate(entries):
        if "portal" in entry["child"] and entry["child"].get("center", True):
            images[idx] = center_on_portal(images[idx])
        if "hole" in entry["child"]:
            hole = entry["child"]["hole"]
            if "mask" in entry["child"]:                    # cut along the real edge (tools/holemask.py)
                cut = Image.open(folder / entry["child"]["mask"]).convert("L")
                ys, xs = np.nonzero(np.asarray(cut) > 127)
                cx, cy = (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2
                hole = [cx, cy, (xs.max() - xs.min() + 1) / 2, (ys.max() - ys.min() + 1) / 2]
                cut, _ = center_on_hole(cut, hole)
                masks[idx] = np.asarray(cut)
            orig_size = images[idx].size
            images[idx], holes[idx] = center_on_hole(images[idx], hole)
            box = (round(hole[0] - holes[idx][0]), round(hole[1] - holes[idx][1]))
            boxes[idx] = (box[0], box[1], box[0] + images[idx].size[0], box[1] + images[idx].size[1], *orig_size)
    levels = []
    for idx, entry in enumerate(entries):
        im = images[idx]
        w, h = im.size
        child = entry["child"]
        if "hole" in child:
            cx, cy, rx, ry = holes[idx]
            mask = masks[idx] if idx in masks else oval_mask((w, h), holes[idx], float(child.get("hole_feather", 0.3)))
            cover_w = max(2 * rx, 2 * ry * w / h)                  # 9:16 box that just covers the oval
            s = float(child.get("scale", w / cover_w))
            rw, rh = w / s, h / s
            if rw < cover_w * 0.999:
                raise SystemExit(f"level {idx}: scale {s} is too big, the next level would not cover the "
                                 f"opening (at most {w / cover_w:.3f})")
            rect = (cx - rw / 2, cy - rh / 2, rw, rh)
        elif "portal" in child:
            mask = green_mask(im)
            ys, xs = np.nonzero(mask > 127)
            cx, cy = (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2
            if child.get("center", True):
                cx, cy = w / 2, h / 2                            # centered by center_on_portal (within 0.5 px)
            bw, bh = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
            rw = max(bw, bh * w / h) * float(child.get("cover", 1.0))   # 9:16 box that covers the portal
            rh = rw * h / w
            rect = (cx - rw / 2, cy - rh / 2, rw, rh)
        else:
            s = float(child["scale"])
            rw, rh = round(w / s), round(h / s)                      # same rounding as zoomcanvas.inner_box
            rect = ((w - rw) // 2, (h - rh) // 2, rw, rh)
            mask = rect_mask((w, h), rect, float(child.get("feather", feather)))
            if child.get("match", True):
                low, high = child.get("match_range", [28, 60])
                keep = overlay_mask(im, images[(idx + 1) % len(images)], rect, low, high,
                                    child.get("match_band"))
                x, y = rect[0], rect[1]
                region = mask[y:y + rh, x:x + rw].astype(np.float32) * keep
                mask[y:y + rh, x:x + rw] = np.clip(region, 0, 255).astype(np.uint8)
        level = Level(im, tuple(float(v) for v in rect), Image.fromarray(mask, "L"))
        level.mips = pyramid(level.image)
        level.mask_mips = pyramid(level.mask)
        if "video" in entry:
            w0, h0 = boxes[idx][4:] if idx in boxes else im.size
            box = boxes[idx][:4] if idx in boxes else (0, 0, w0, h0)
            level.clip = LoopClip(folder / entry["video"], (w0, h0), box, im.size,
                                  float(spec["loop_seconds"]), float(entry.get("crossfade", 0.6)),
                                  float(entry.get("loop_seam", 0.0)))
        levels.append(level)
    return levels


class LoopClip:
    """A level's moving picture: a clip of the level's own image, played as a seamless loop.

    Frame for time t: the clip at u = t mod period; for u < crossfade it blends
    in the clip at u + period, so the end of the loop runs straight into its
    start (needs clip length >= period + crossfade). Each frame is cropped the
    way the still was (centre on the opening) and scaled to the still's size,
    so the mask and the child's rectangle still fit.
    """

    def __init__(self, path: Path, orig_size, box, size, period: float, crossfade: float, seam: float = 0.0):
        self.path, self.box, self.size, self.seam = path, box, size, seam
        probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                "stream=width,height,r_frame_rate,nb_frames", "-of", "csv=p=0", str(path)],
                               capture_output=True, text=True, check=True).stdout.strip().split(",")
        self.w, self.h = int(probe[0]), int(probe[1])
        num, den = probe[2].split("/")
        self.fps = float(num) / float(den)
        self.count = int(probe[3])
        self.period, self.crossfade = period, crossfade
        if (period + crossfade) * self.fps > self.count:
            raise SystemExit(f"{path}: {self.count / self.fps:.2f} s is too short for a {period} s loop "
                             f"with a {crossfade} s crossfade")
        k = self.w / orig_size[0]                       # clip pixels per still pixel
        self.crop = tuple(round(v * k) for v in box)
        self.frames = self._decode()
        self.cache: dict[float, Image.Image] = {}

    def _decode(self) -> np.ndarray:
        """All frames, cropped (still at clip resolution: ~0.5 GB for an 8 s 1080p clip)."""
        x0, y0, x1, y1 = self.crop
        # (crop in numpy: ffmpeg's crop rounds to even sizes on 4:2:0 video)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(self.path), "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.uint8).reshape(-1, self.h, self.w, 3)[:, y0:y1, x0:x1]

    def _frame(self, u: float) -> np.ndarray:
        i = min(len(self.frames) - 1, int(round(u * self.fps)))
        return self.frames[i].astype(np.float32)

    def at(self, t: float) -> Image.Image:
        u = (t - self.seam) % self.period
        key = round(u * self.fps)
        if key not in self.cache:
            pic = self._frame(u)
            if u < self.crossfade:
                w = u / self.crossfade
                w = w * w * (3 - 2 * w)
                pic = pic * w + self._frame(u + self.period) * (1 - w)
            im = Image.fromarray(np.clip(pic + 0.5, 0, 255).astype(np.uint8)).resize(self.size, Image.BICUBIC)
            self.cache = {key: im}                      # frames come in order: keep only the last
        return self.cache[key]


def sample(mips: list[Image.Image], full_w: int, a: float, bx: float, by: float,
           box: tuple[int, int, int, int]) -> Image.Image:
    """Draw an image placed on screen at screen = a * pixel + (bx, by), for the screen box given."""
    x0, y0, x1, y1 = box
    src_per_screen = 1.0 / a
    k = 0
    while k + 1 < len(mips) and src_per_screen / (2 ** (k + 1)) >= 1.0:
        k += 1
    m = mips[k]
    f = m.size[0] / full_w                                   # this mip's pixels per full-size pixel
    # source(mip) = f * (screen - b) / a
    sx = f / a
    return m.transform((x1 - x0, y1 - y0), Image.AFFINE,
                       (sx, 0, f * (x0 - bx) / a, 0, sx, f * (y0 - by) / a),
                       resample=Image.BICUBIC)


def render_frame(levels: list[Level], depth: float, out_w: int, out_h: int, rim_fade: float = 0.0) -> np.ndarray:
    n = len(levels)
    logs = [math.log(l.scale) for l in levels]
    total = sum(logs)
    depth %= total
    i = 0
    while depth >= logs[i]:
        depth -= logs[i]
        i = (i + 1) % n
    level = levels[i]
    # "rim_fade" (fraction of a level, 2026-12-09 dream flight): once the camera
    # is through an opening, the wall around it (tall frame, round opening)
    # would hang at the top and bottom, blown up and soft, for most of the next
    # level. Fade it out over this much of the level instead; the level it
    # surrounds already covers the whole frame by then.
    through = min(1.0, depth / logs[i] / rim_fade) if rim_fade > 0 else 0.0
    through = through * through * (3 - 2 * through)
    w, h = level.size
    z = math.exp(depth)
    rx, ry, rw, rh = level.rect
    s = level.scale
    px, py = rx * s / (s - 1), ry * s / (s - 1)              # fixed point of the frame -> child map
    vx, vy = px * (1 - 1 / z), py * (1 - 1 / z)
    vw = w / z
    a = out_w / vw                                           # screen px per level px
    bx, by = -vx * a, -vy * a

    # Start two levels further out: whatever of them is still on screen (the
    # study around the crystal ball, a frame's soft edge, steam painted over
    # the inner level) keeps sliding outward instead of vanishing the moment
    # the camera crosses into the next level.
    for _ in range(ANCESTORS):
        j = (i - 1) % n
        parent = levels[j]
        prx, pry, prw, _ = parent.rect
        pa = a * level.size[0] / prw
        bx, by = bx - pa * prx, by - pa * pry
        a, i, level = pa, j, parent

    canvas = np.asarray(sample(level.mips, level.size[0], a, bx, by, (0, 0, out_w, out_h)), np.float32)
    j = i
    step = 0
    while True:
        parent = levels[j]
        prx, pry, prw, prh = parent.rect
        child = levels[(j + 1) % n]
        cw, ch = child.size
        ca = a * prw / cw                                    # child's screen px per child px
        cbx, cby = bx + a * prx, by + a * pry
        if ca * cw < 3:                                      # smaller than a few pixels: done
            break
        x0, y0 = max(0, math.floor(cbx)), max(0, math.floor(cby))
        x1, y1 = min(out_w, math.ceil(cbx + ca * cw)), min(out_h, math.ceil(cby + ca * ch))
        if x1 <= x0 or y1 <= y0:
            break
        box = (x0, y0, x1, y1)
        layer = np.asarray(sample(child.mips, cw, ca, cbx, cby, box), np.float32)
        alpha = np.asarray(sample(parent.mask_mips, parent.size[0], a, bx, by, box), np.float32)[..., None] / 255
        if rim_fade > 0 and step < ANCESTORS:                # an outer wall we've already flown through
            fade = through if step == ANCESTORS - 1 else 1.0
            alpha = alpha + (1 - alpha) * fade
        step += 1
        region = canvas[y0:y1, x0:x1]
        canvas[y0:y1, x0:x1] = region + (layer - region) * alpha
        a, bx, by = ca, cbx, cby
        j = (j + 1) % n
    return np.clip(canvas + 0.5, 0, 255).astype(np.uint8)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder")
    ap.add_argument("spec", nargs="?", default="zoom.json")
    ap.add_argument("--frames", help="only save these frame numbers as PNGs (comma list) for checking")
    ap.add_argument("--preview", action="store_true", help="half size, fast")
    ap.add_argument("--remux", action="store_true",
                    help="keep the already rendered video of the output file, only redo the audio")
    args = ap.parse_args()
    folder = Path(args.folder)
    spec = json.loads((folder / args.spec).read_text())
    levels = load_levels(folder, spec)
    out_w, out_h = spec.get("size", [1080, 1920])
    if args.preview:
        out_w, out_h = out_w // 2, out_h // 2
    fps = int(spec.get("fps", 30))
    total_log = sum(math.log(l.scale) for l in levels)
    if "level_seconds" in spec:
        seconds = sum(float(v) for v in spec["level_seconds"])
    else:
        seconds = float(spec["seconds"]) if "seconds" in spec else \
            total_log / math.log(3) * float(spec.get("seconds_per_3x", 2.0))
    frames = round(seconds * fps)
    depth = depth_schedule(spec, levels, frames, fps)
    blur = dict(spec.get("motion_blur") or {}, rim_fade=spec.get("rim_fade", 0.0), fps=fps)
    print(f"{len(levels)} levels, total zoom {math.exp(total_log):.0f}x, {frames} frames = {frames / fps:.2f} s")
    for k, l in enumerate(levels):
        print(f"  level {k}: scale {l.scale:.3f}, child rect {tuple(round(v, 1) for v in l.rect)}")

    if args.frames:
        for n in (int(v) for v in args.frames.split(",")):
            path = folder / f"frame-{n:04d}.png"
            Image.fromarray(blurred_frame(levels, depth, n, blur, out_w, out_h)).save(path)
            print(path)
        return

    out = folder / spec.get("out", "reel.mp4")
    video_only = out.with_suffix(".video.mp4")
    if args.remux:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-an", "-c:v", "copy", str(video_only)],
                       check=True)
    else:
        render_video(levels, frames, depth, blur, fps, out_w, out_h, video_only)
    finish_audio(spec, out, video_only, seconds, frames, fps)


def depth_schedule(spec: dict, levels: list[Level], frames: int, fps: int):
    """Log-zoom depth at frame position n (a float, so motion blur can sample between frames).

    Default: constant rate, frame `frames` == frame 0. With "level_seconds",
    level k's child fills the frame exactly at the end of its interval (on
    the song's cut), and "ramp" shapes the speed inside each level with
    a periodic surge A cos(2 pi (tau - peak)) on a base speed that glides
    between the levels' own mean speeds (see below).
    """
    logs = [math.log(l.scale) for l in levels]
    total = sum(logs)
    if "level_seconds" not in spec:
        rate = total / frames
        return lambda n: n * rate
    secs = [float(v) for v in spec["level_seconds"]]
    if len(secs) != len(levels):
        raise SystemExit("level_seconds needs one entry per level")
    scale_t = frames / fps / sum(secs)            # whole frames: stretch the cuts by that tiny difference
    starts = np.cumsum([0.0] + secs[:-1]) * scale_t
    durs = [v * scale_t for v in secs]
    log_starts = np.cumsum([0.0] + logs[:-1])
    ramp = spec.get("ramp") or {}
    amp, peak = float(ramp.get("amount", 0.0)), float(ramp.get("peak", 0.5))
    if not 0 <= amp < 1:
        raise SystemExit("ramp amount must be in [0, 1)")
    two_pi = 2 * math.pi

    # Levels can zoom by different amounts in the same time (each opening is
    # its own size), so the mean speed differs per level. The base speed
    # glides from one level's mean to the next (b[k] at each level change,
    # plus a sine bump so each level still covers exactly its own zoom) and
    # the ramp adds the same periodic surge everywhere: speed is continuous at
    # every level change and at the loop point.
    means = [l / d for l, d in zip(logs, durs)]
    m = len(means)
    bounds = [(means[k - 1] + means[k]) / 2 for k in range(m)]          # speed at the start of level k
    bumps = [(means[k] - (bounds[k] + bounds[(k + 1) % m]) / 2) * math.pi / 2 for k in range(m)]
    surge = amp * sum(logs) / sum(durs)

    # "visual_lead" (seconds): show the flight this much earlier than the music.
    # A level's child fills the frame on the cut, but the wall around it fades
    # for a moment after (rim_fade), so the eye sees the change late; the user
    # heard "the beat change and then the transition" (2026-12-09).
    lead = float(spec.get("visual_lead", 0.0))

    def depth(n: float) -> float:
        t = (n / fps + lead) % (frames / fps)
        k = int(np.searchsorted(starts, t, side="right")) - 1
        tau = (t - starts[k]) / durs[k]
        b0, b1, c = bounds[k], bounds[(k + 1) % m], bumps[k]
        base = b0 * (tau - tau * tau / 2) + b1 * tau * tau / 2 + c * (1 - math.cos(math.pi * tau)) / math.pi
        wave = surge / two_pi * (math.sin(two_pi * (tau - peak)) + math.sin(two_pi * peak))
        return float(log_starts[k] + durs[k] * (base + wave))

    return depth


def blurred_frame(levels, depth, n: int, blur: dict, out_w: int, out_h: int) -> np.ndarray:
    samples = int(blur.get("samples", 1))
    rim_fade = float(blur.get("rim_fade", 0.0))
    fps = float(blur.get("fps", 30))
    for level in levels:                               # moving worlds: this frame's picture
        if level.clip is not None:
            level.mips = pyramid(level.clip.at(n / fps))
    if samples <= 1:
        return render_frame(levels, depth(n), out_w, out_h, rim_fade)
    shutter = float(blur.get("shutter", 0.5))
    acc = np.zeros((out_h, out_w, 3), np.float32)
    for j in range(samples):
        acc += render_frame(levels, depth(n + shutter * (j / (samples - 1) - 0.5)), out_w, out_h, rim_fade)
    return np.clip(acc / samples + 0.5, 0, 255).astype(np.uint8)


def render_video(levels, frames, depth, blur, fps, out_w, out_h, video_only):
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{out_w}x{out_h}", "-r", str(fps), "-i", "-",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-maxrate", "22M",
                            "-bufsize", "11M", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                            str(video_only)], stdin=subprocess.PIPE)
    for n in range(frames):
        enc.stdin.write(blurred_frame(levels, depth, n, blur, out_w, out_h).tobytes())
        if n % 60 == 0:
            print(f"  frame {n}/{frames}", flush=True)
    enc.stdin.close()
    enc.wait()


def finish_audio(spec, out, video_only, seconds, frames, fps):
    if "song" not in spec:
        video_only.replace(out)
        print(out)
        return
    song = Path(spec["song"]) if Path(spec["song"]).is_absolute() else HERE / "sounds" / spec["song"]
    start = float(spec.get("song_start", 0.0))
    dur = frames / fps
    # The music loop is `seconds` long (a whole number of beats from tools/loopfit.py);
    # the video is a whole number of frames, so stretch the music by that tiny
    # difference (< 0.2%) to keep every beat on its level change.
    ratio = seconds / dur
    xf = float(spec.get("loop_crossfade", 0.25))
    # Seamless audio loop: the first `xf` seconds fade in over the music that
    # follows the loop's end, so when the Reel restarts, the sound carries on
    # from where it ended instead of jumping back.
    # (Done in numpy: an ffmpeg asplit/amix graph for this stalled and wrote
    # 0.048 s of audio, because the tail branch only starts 12 s in.)
    sr = 48000
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start:.4f}", "-t", f"{seconds + xf + 0.1:.4f}",
                          "-i", str(song), "-af", f"atempo={ratio:.6f}", "-ac", "2", "-ar", str(sr),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    music = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
    n_main, n_xf = round(dur * sr), round(xf * sr)
    if len(music) < n_main + n_xf:
        raise SystemExit(f"song too short: needs {(n_main + n_xf) / sr:.2f} s after song_start")
    loop = music[:n_main].copy()
    if n_xf:
        ramp = np.sin(np.linspace(0, np.pi / 2, n_xf))[:, None]      # equal-power crossfade
        loop[:n_xf] = loop[:n_xf] * ramp + music[n_main:n_main + n_xf] * np.cos(np.linspace(0, np.pi / 2, n_xf))[:, None]
    wav = out.with_suffix(".loop.f32")
    wav.write_bytes(loop.astype(np.float32).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video_only),
                    "-f", "f32le", "-ar", str(sr), "-ac", "2", "-i", str(wav),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-af", f"volume={float(spec.get('gain_db', 0.0)):.2f}dB,alimiter=limit=0.891:level=false",
                    "-c:a", "aac", "-b:a", "192k", "-ar", str(sr), "-t", f"{dur:.4f}", "-movflags", "+faststart",
                    str(out)], check=True)
    wav.unlink()
    video_only.unlink()
    print(out)


if __name__ == "__main__":
    main()
