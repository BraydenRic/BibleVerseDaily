"""Render a "pull back to reveal" Reel through a green portal (never.places, 2026-12-08).

    python -m neverplaces.portal_reveal neverplaces/reels/05 [reveal.json] [--frames 0,90,200 --preview]

The camera starts inside the portal (the inner scene fills the screen) and
pulls back until the whole outer image is in view. The camera move is pure
math (constant direction, smooth ease, about one fixed point), so it can't
wobble or warp the way an AI-generated camera move can. Made for Reel 05: a
storm inside a snow globe.

Reads <folder>/reveal.json:
  "outer"   the outer still (9:16): the portal is its flat #00FF00 area (the
            largest green region; e.g. the inside of a snow globe)
  "inner"   a still image or a video (9:16) shown through the portal; a video
            plays from "inner_start" at "inner_speed" (it should last the Reel)
  "cover"   how far the inner frame overfills the portal circle (1.0 = its
            width equals the circle's diameter)
  "lens"    0..0.4: sphere refraction (magnifies the middle, squeezes the rim)
  "glass"   {"edge": 0.35, "highlight": 0.22}: darker rim inside the glass and a
            soft reflection arc (upper left), so it reads as glass
  "timing"  {"hold_start": s, "pull": s, "hold_end": s}: the pull-back eases in
            and out (smoothstep in log-zoom)
  "start_fill"  0..1: frame 0 is the largest screen-shaped rectangle inside
            the portal circle times this (0.95), so it shows only the inner
            scene; that's ~2x closer than the inner frame's own size, so use a
            4K inner video (Flow: Download → 4K Upscaled)
  "size", "fps", "out"; optional "song", "song_start", "gain_db", "fade_out"
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent


def portal_mask(rgb: np.ndarray) -> tuple[np.ndarray, float, float, float]:
    """Soft alpha of the largest flat-green region, and its centre and radius."""
    r, g, b = (rgb[..., i].astype(np.float32) for i in range(3))
    greenness = g - np.maximum(r, b)
    hard = (g > 120) & (greenness > 60)
    labels, n = ndimage.label(hard)
    if n == 0:
        raise SystemExit("no green portal found in the outer image")
    sizes = ndimage.sum(hard, labels, range(1, n + 1))
    main = labels == (int(np.argmax(sizes)) + 1)
    main = ndimage.binary_fill_holes(main)
    # anti-aliased rim: partial greenness right around the main region counts too
    near = ndimage.binary_dilation(main, iterations=4)
    alpha = np.clip((greenness - 15) / 45, 0, 1) * near
    alpha = np.maximum(alpha, main.astype(np.float32))
    ys, xs = np.nonzero(main)
    cy, cx = ys.mean(), xs.mean()
    radius = float(np.sqrt(main.sum() / np.pi))
    return alpha.astype(np.float32), float(cx), float(cy), radius


def despill(rgb: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    """Remove the green tint from the portal's rim pixels (they stay as glass edge)."""
    out = rgb.astype(np.float32).copy()
    rim = alpha > 0
    cap = np.maximum(out[..., 0], out[..., 2])
    out[..., 1] = np.where(rim, np.minimum(out[..., 1], cap), out[..., 1])
    return out


class Inner:
    """The scene inside the portal: a still, or a video read once into memory."""

    def __init__(self, path: Path, start: float, speed: float):
        self.start, self.speed = start, speed
        if path.suffix.lower() in (".mp4", ".mov", ".webm"):
            info = json.loads(subprocess.run(
                ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                 "stream=width,height,r_frame_rate", "-of", "json", str(path)],
                capture_output=True, text=True, check=True).stdout)["streams"][0]
            num, den = (int(v) for v in info["r_frame_rate"].split("/"))
            self.fps = num / den
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo",
                                  "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
            self.frames = np.frombuffer(raw, np.uint8).reshape(-1, info["height"], info["width"], 3)
        else:
            self.fps = None
            self.frames = np.asarray(Image.open(path).convert("RGB"))[None]
        self.h, self.w = self.frames.shape[1:3]

    def at(self, t: float) -> np.ndarray:
        if self.fps is None:
            return self.frames[0]
        # blend the two nearest frames so slowed-down video doesn't stutter
        pos = min(max((self.start + t * self.speed) * self.fps, 0), len(self.frames) - 1)
        i0 = int(pos)
        i1 = min(i0 + 1, len(self.frames) - 1)
        w = pos - i0
        if w < 1e-3:
            return self.frames[i0]
        return (self.frames[i0].astype(np.float32) * (1 - w) + self.frames[i1].astype(np.float32) * w
                ).astype(np.uint8)


def smoothstep(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def build(folder: Path, spec_name: str = "reveal.json", frames: list[int] | None = None,
          preview: bool = False) -> Path:
    spec = json.loads((folder / spec_name).read_text())
    size = tuple(spec.get("size", [1080, 1920]))
    fps = int(spec.get("fps", 30))
    timing = spec["timing"]
    hold_a, pull, hold_b = (float(timing[k]) for k in ("hold_start", "pull", "hold_end"))
    total = hold_a + pull + hold_b
    n_frames = round(total * fps)

    outer = np.asarray(Image.open(folder / spec["outer"]).convert("RGB"))
    H2, W2 = outer.shape[:2]
    alpha, cx, cy, radius = portal_mask(outer)
    outer_f = despill(outer, alpha)
    print(f"portal: centre ({cx:.0f}, {cy:.0f}), radius {radius:.0f} px of {W2}x{H2}")

    inner = Inner(folder / spec["inner"], float(spec.get("inner_start", 0.0)),
                  float(spec.get("inner_speed", 1.0)))
    # the inner frame in OUTER pixel coordinates: centred on the portal, its
    # width = circle diameter x cover, its aspect its own
    cover = float(spec.get("cover", 1.1))
    in_w = 2 * radius * cover
    in_h = in_w * inner.h / inner.w
    in_x0, in_y0 = cx - in_w / 2, cy - in_h / 2

    # view rectangles (outer coords, the screen's aspect). Start: the inner
    # frame fills the screen (divided by start_zoom); end: the whole outer
    # image (its own 9:16 frame). One fixed point P maps start to end, so
    # the move is a pure zoom about P: no sideways drift or change of direction.
    aspect = size[1] / size[0]
    # start: the largest screen-shaped rectangle that fits INSIDE the portal
    # circle (times start_fill < 1 for a margin), so frame 0 is only the inner
    # scene; the inner video must be sharp enough for that (4K for a globe)
    start_fill = float(spec.get("start_fill", 0.95))
    s_w = 2 * radius / np.sqrt(1 + aspect * aspect) * start_fill
    s_h = s_w * aspect
    S = np.array([cx - s_w / 2, cy - s_h / 2])
    e_w = W2 if H2 / W2 >= aspect else H2 / aspect
    e_h = e_w * aspect
    E = np.array([(W2 - e_w) / 2, (H2 - e_h) / 2])
    k = e_w / s_w
    P = (E - k * S) / (1 - k)
    print(f"pull-back {k:.2f}x about ({P[0]:.0f}, {P[1]:.0f})")

    lens = float(spec.get("lens", 0.15))
    glass = spec.get("glass", {})
    edge_dark = float(glass.get("edge", 0.35))
    highlight = float(glass.get("highlight", 0.22))

    # glass look, precomputed in OUTER coordinates (normalised radius rho)
    yy, xx = np.mgrid[0:H2, 0:W2].astype(np.float32)
    dx, dy = (xx - cx) / radius, (yy - cy) / radius
    rho = np.sqrt(dx * dx + dy * dy)
    shade = 1 - edge_dark * np.clip((rho - 0.7) / 0.3, 0, 1) ** 1.6
    # reflection arc: a soft band along the upper-left of the sphere
    ang = np.arctan2(dy, dx)
    arc = np.exp(-((rho - 0.80) / 0.07) ** 2) * np.clip(np.cos(ang + 2.3), 0, 1) ** 3
    shine = highlight * 255 * arc
    del yy, xx, ang, arc

    out = folder / (spec.get("out", "reel.mp4") if not preview else "test/preview-reveal.mp4")
    out.parent.mkdir(parents=True, exist_ok=True)
    sel = frames if frames is not None else list(range(n_frames))
    with tempfile.TemporaryDirectory() as tmp:
        video = Path(tmp) / "video.mp4"
        enc = None
        if frames is None:
            enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                    "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-", "-c:v",
                                    "libx264", "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p",
                                    str(video)], stdin=subprocess.PIPE)
        sy, sx = np.mgrid[0:size[1], 0:size[0]].astype(np.float32)
        for f in sel:
            t = f / fps
            u = smoothstep((t - hold_a) / pull) if pull > 0 else 1.0
            z = k ** u                               # log-zoom eased in and out
            V0 = P + (S - P) * z                     # view's top-left in outer coords
            vw = s_w * z
            scale = vw / size[0]                     # outer px per screen px
            ox = V0[0] + (sx + 0.5) * scale - 0.5    # outer coords of every screen pixel
            oy = V0[1] + (sy + 0.5) * scale - 0.5
            # outer layer (smooth when magnified; prefilter when shrunk)
            src = outer_f
            src_alpha, src_shade, src_shine = alpha, shade, shine
            order = 3 if scale < 1 else 1
            if scale > 1.5:
                fac = scale / 1.2
                src = ndimage.zoom(outer_f, (1 / fac, 1 / fac, 1), order=1, prefilter=False)
                src_alpha = ndimage.zoom(alpha, 1 / fac, order=1, prefilter=False)
                src_shade = ndimage.zoom(shade, 1 / fac, order=1, prefilter=False)
                src_shine = ndimage.zoom(shine, 1 / fac, order=1, prefilter=False)
                cx_, cy_ = ox / fac, oy / fac
            else:
                fac, cx_, cy_ = 1.0, ox, oy
            coords = [cy_, cx_]
            o_rgb = np.stack([ndimage.map_coordinates(src[..., c], coords, order=order, mode="nearest")
                              for c in range(3)], -1)
            a = ndimage.map_coordinates(src_alpha, coords, order=1, mode="constant")[..., None]
            sh = ndimage.map_coordinates(src_shade, coords, order=1, mode="nearest")[..., None]
            sn = ndimage.map_coordinates(src_shine, coords, order=1, mode="constant")[..., None]

            # inner layer through the portal, with sphere refraction
            frame = Image.fromarray(inner.at(t))
            on_screen_w = in_w / scale               # the inner frame's width on screen, px
            target = max(64, min(inner.w, int(on_screen_w * 1.25)))
            if target < inner.w:
                frame = frame.resize((target, round(target * inner.h / inner.w)), Image.LANCZOS)
            fr = np.asarray(frame, np.float32)
            fh, fw = fr.shape[:2]
            ddx, ddy = (ox - cx) / radius, (oy - cy) / radius
            rr = np.sqrt(ddx * ddx + ddy * ddy)
            bend = (1 - lens) + lens * np.clip(rr, 0, 1) ** 2   # <1 in the middle: magnified
            ix = cx + ddx * bend * radius
            iy = cy + ddy * bend * radius
            px = (ix - in_x0) / in_w * fw - 0.5
            py = (iy - in_y0) / in_h * fh - 0.5
            i_rgb = np.stack([ndimage.map_coordinates(fr[..., c], [py, px], order=1, mode="nearest")
                              for c in range(3)], -1)
            i_rgb = i_rgb * sh + sn
            img = i_rgb * a + o_rgb * (1 - a)
            img = np.clip(img + 0.5, 0, 255).astype(np.uint8)
            if frames is not None:
                Image.fromarray(img).save(folder / f"test/reveal-frame-{f:04d}.jpg", quality=92)
                print(f"frame {f}: zoom {z:.2f}")
            else:
                enc.stdin.write(img.tobytes())
                if f % 30 == 0:
                    print(f"frame {f}/{n_frames}", flush=True)
        if enc is None:
            return folder / "test"
        enc.stdin.close()
        enc.wait()
        _mux(spec, video, out, total)
    print(out)
    return out


def _mux(spec: dict, video: Path, out: Path, total: float) -> None:
    if not spec.get("song"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-c", "copy", str(out)], check=True)
        return
    song = Path(spec["song"])
    if not song.is_absolute():
        song = HERE / "sounds" / song
    fade = float(spec.get("fade_out", 1.0))
    af = f"volume={float(spec.get('gain_db', 0.0))}dB,afade=t=out:st={total - fade:.3f}:d={fade:.3f}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-ss", str(spec.get("song_start", 0.0)),
                    "-i", str(song), "-t", f"{total:.3f}", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-af", af, "-c:a", "aac", "-b:a", "192k", str(out)], check=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("folder")
    parser.add_argument("spec", nargs="?", default="reveal.json")
    parser.add_argument("--frames", help="comma-separated frame numbers: save stills to test/ instead")
    parser.add_argument("--preview", action="store_true", help="write test/preview-reveal.mp4")
    args = parser.parse_args()
    frames = [int(f) for f in args.frames.split(",")] if args.frames else None
    build(Path(args.folder), args.spec, frames, args.preview)


if __name__ == "__main__":
    sys.exit(main())
