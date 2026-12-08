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


def load_levels(folder: Path, spec: dict) -> list[Level]:
    feather = float(spec.get("feather", 0.025))
    entries = spec["levels"]
    images = [Image.open(folder / e["image"]).convert("RGB") for e in entries]
    for idx, entry in enumerate(entries):
        if "portal" in entry["child"] and entry["child"].get("center", True):
            images[idx] = center_on_portal(images[idx])
    levels = []
    for idx, entry in enumerate(entries):
        im = images[idx]
        w, h = im.size
        child = entry["child"]
        if "portal" in child:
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
        levels.append(level)
    return levels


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


def render_frame(levels: list[Level], depth: float, out_w: int, out_h: int) -> np.ndarray:
    n = len(levels)
    logs = [math.log(l.scale) for l in levels]
    total = sum(logs)
    depth %= total
    i = 0
    while depth >= logs[i]:
        depth -= logs[i]
        i = (i + 1) % n
    level = levels[i]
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
    seconds = float(spec["seconds"]) if "seconds" in spec else \
        total_log / math.log(3) * float(spec.get("seconds_per_3x", 2.0))
    frames = round(seconds * fps)
    rate = total_log / frames                                # log-zoom per frame: frame `frames` == frame 0
    print(f"{len(levels)} levels, total zoom {math.exp(total_log):.0f}x, {frames} frames = {frames / fps:.2f} s")
    for k, l in enumerate(levels):
        print(f"  level {k}: scale {l.scale:.3f}, child rect {tuple(round(v, 1) for v in l.rect)}")

    if args.frames:
        for n in (int(v) for v in args.frames.split(",")):
            path = folder / f"frame-{n:04d}.png"
            Image.fromarray(render_frame(levels, n * rate, out_w, out_h)).save(path)
            print(path)
        return

    out = folder / spec.get("out", "reel.mp4")
    video_only = out.with_suffix(".video.mp4")
    if args.remux:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-an", "-c:v", "copy", str(video_only)],
                       check=True)
    else:
        render_video(levels, frames, rate, fps, out_w, out_h, video_only)
    finish_audio(spec, out, video_only, seconds, frames, fps)


def render_video(levels, frames, rate, fps, out_w, out_h, video_only):
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{out_w}x{out_h}", "-r", str(fps), "-i", "-",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-maxrate", "22M",
                            "-bufsize", "11M", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                            str(video_only)], stdin=subprocess.PIPE)
    for n in range(frames):
        enc.stdin.write(render_frame(levels, n * rate, out_w, out_h).tobytes())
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
