"""Render a "pull back to reveal" Reel through a green portal (never.places, 2026-12-08).

    python -m neverplaces.portal_reveal neverplaces/experiments/05-snowglobe [reveal.json] [--frames 0,90,200 --preview]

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
  "shape"   "sphere" (snow globe, default) or "cylinder" (an upright jar: the
            portal's bounding box, sideways-only refraction, vertical reflections)
  "lens"    0..0.4: refraction (magnifies the middle, squeezes the rim)
  "glass"   {"edge": 0.35, "highlight": 0.22}: darker rim inside the glass and a
            soft reflection arc (upper left), so it reads as glass
  "timing"  {"hold_start": s, "pull": s, "hold_end": s}: the pull-back eases in
            and out (smoothstep in log-zoom)
  "end_zoom" (>= 1), "end_center_x" / "end_center_y" (0..1): end on a tighter crop of the
            outer image instead of all of it
  "start_fill"  0..1: frame 0 is the largest screen-shaped rectangle inside
            the portal circle times this (0.95), so it shows only the inner
            scene; that's ~2x closer than the inner frame's own size, so use a
            4K inner video (Flow: Download → 4K Upscaled)
  "outer_clip"  optional locked-camera clip of the outer image (made from it in
            Flow); only its moving parts are used (cinemagraph), from
            "outer_clip_start" (Reel seconds, default = when the pull starts)
            at "outer_clip_speed"; "outer_clip_region" {"above": 0.635,
            "circles": [[x, y, r]], "feather"} picks the parts (else a motion map)
  "inner_detail" {"image": sharp still of the inner scene (the clip's start
            frame), "rects": [[x0,y0,x1,y1]], "ellipses": [[cx,cy,rx,ry]] (inner-frame
            fractions: the parts that never move), "strength"}: adds the still's
            fine texture there while the clip is shown enlarged
  "inner_sharpen" [radius, percent]: unsharp mask on the inner clip when it's
            shown enlarged (use the 720p ORIGINAL download, not Flow's 1080p
            upscale); "grain": film grain (std, 0-255) over the whole frame
  "glass": {"glint": [angle_deg, rho, size]} adds a warm light reflection (sphere)
  "outer_clip_region": {"still_pad": [top, bottom, side]} (fractions of the
            portal size) keeps the glass object itself from the sharp still
  "size", "fps", "out"; optional "song", "song_start", "gain_db", "fade_out",
  "song_at" (Reel s, the song starts there), "song_fade_in" (s),
  "lufs" (-16), "sound": {"inner_db", "muffled_db", "muffle_hz", "outer_db",
            "song_start_db"}: the inner clip's sound is loud, then muffled (low
            pass) as the camera pulls out; room sound and the song rise with it
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

HERE = Path(__file__).resolve().parent


def portal_mask(rgb: np.ndarray) -> tuple[np.ndarray, float, float, float]:
    """Soft alpha of the largest flat-green region, its centre, radius, and the hard mask."""
    r, g, b = (rgb[..., i].astype(np.float32) for i in range(3))
    greenness = g - np.maximum(r, b)
    hard = (g > 120) & (greenness > 60)
    labels, n = ndimage.label(hard)
    if n == 0:
        raise SystemExit("no green portal found in the outer image")
    sizes = ndimage.sum(hard, labels, range(1, n + 1))
    main = labels == (int(np.argmax(sizes)) + 1)
    # also take green pieces split off by a thin glass feature (the band under a
    # jar's lid, cut off by the neck ring): any green inside the main region's
    # box grown by 15%
    ys, xs = np.nonzero(main)
    py, px = 0.15 * (ys.max() - ys.min()), 0.15 * (xs.max() - xs.min())
    box = np.zeros_like(main)
    box[max(0, int(ys.min() - py)):int(ys.max() + py) + 1, max(0, int(xs.min() - px)):int(xs.max() + px) + 1] = True
    main = ndimage.binary_fill_holes(main | (hard & box))
    # anti-aliased rim: partial greenness right around the main region counts too
    near = ndimage.binary_dilation(main, iterations=4)
    alpha = np.clip((greenness - 15) / 45, 0, 1) * near
    alpha = np.maximum(alpha, main.astype(np.float32))
    ys, xs = np.nonzero(main)
    cy, cx = ys.mean(), xs.mean()
    radius = float(np.sqrt(main.sum() / np.pi))
    return alpha.astype(np.float32), float(cx), float(cy), radius, main


def inside_rect(main: np.ndarray, cx: float, cy: float, aspect: float) -> float:
    """Width of the largest rectangle (height = width x aspect) centred on (cx, cy)
    that lies entirely inside the portal mask."""
    lo, hi = 1.0, float(main.shape[1])
    for _ in range(30):
        w = (lo + hi) / 2
        h = w * aspect
        x0, x1 = int(round(cx - w / 2)), int(round(cx + w / 2))
        y0, y1 = int(round(cy - h / 2)), int(round(cy + h / 2))
        ok = x0 >= 0 and y0 >= 0 and x1 <= main.shape[1] and y1 <= main.shape[0] and main[y0:y1, x0:x1].all()
        lo, hi = (w, hi) if ok else (lo, w)
    return lo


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


class Detail:
    """Fine texture from a sharp still of the inner scene, added to the
    enlarged inner clip on the parts that don't move (2026-12-08, Reel 05: the
    720p storm clip enlarged ~3x at the globe's opening looked soft; the
    lighthouse and rocks never move and the 2K Nano Banana still has ~2x the
    real detail). Only detail finer than the clip can show is added, scaled to
    the clip's local brightness (the beam relights the tower), and it backs
    off where the clip is much brighter or darker than the still there
    (spray over the rocks, the lamp flaring)."""

    def __init__(self, folder: Path, cfg: dict, inner: "Inner"):
        img = Image.open(folder / cfg["image"]).convert("RGB")
        W = img.width
        H = round(W * inner.h / inner.w)
        img = img.resize((W, H), Image.LANCZOS)
        d = np.asarray(img, np.float32)
        sigma = float(cfg.get("sigma", 0.6 * W / inner.w))   # the clip's real resolution in still px
        self.hf = d - ndimage.gaussian_filter(d, (sigma, sigma, 0))
        self.low = ndimage.gaussian_filter(d.mean(-1), 6 * W / inner.w)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        u, v = xx / W, yy / H
        m = np.zeros((H, W), np.float32)
        feather = float(cfg.get("feather", 0.012))
        for x0, y0, x1, y1 in cfg.get("rects", []):
            inside = np.minimum.reduce([u - x0, x1 - u, (v - y0) * H / W, (y1 - v) * H / W])
            m = np.maximum(m, np.clip(inside / feather + 0.5, 0, 1))
        for cx, cy, rx, ry in cfg.get("ellipses", []):
            r = np.sqrt(((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2)
            m = np.maximum(m, np.clip((1 - r) * min(rx, ry) / feather + 0.5, 0, 1))
        self.mask = m * float(cfg.get("strength", 1.0))
        self.W, self.H = W, H
        print(f"detail from {cfg['image']}: {W}x{H}, band below {sigma:.1f} px, mask {float((m > 0.5).mean()):.1%}")

    def apply(self, rgb: np.ndarray, fu: np.ndarray, fv: np.ndarray) -> np.ndarray:
        """rgb: the sampled clip on screen; fu, fv: each screen pixel's position in the inner frame (0..1)."""
        cx_, cy_ = fu * self.W - 0.5, fv * self.H - 0.5
        m = ndimage.map_coordinates(self.mask, [cy_, cx_], order=1, mode="constant")
        if m.max() <= 0:
            return rgb
        low_s = ndimage.map_coordinates(self.low, [cy_, cx_], order=1, mode="nearest")
        lum = rgb.mean(-1)
        low_v = ndimage.gaussian_filter(lum, 8)
        ratio = np.clip((low_v + 6) / (low_s + 6), 0.3, 3.0)
        # back off where the clip is brighter than the still (spray, the beam
        # flaring into the lens: the railings showed through the glare at
        # 1.35..1.95) or near white, and where it's much darker
        guard = (np.clip(1 - (ratio - 1.12) / 0.3, 0, 1) * np.clip((ratio - 0.45) / 0.25, 0, 1)
                 * np.clip((225 - low_v) / 45, 0, 1))
        a = (m * guard)[..., None]
        hf = np.stack([ndimage.map_coordinates(self.hf[..., c], [cy_, cx_], order=1, mode="constant")
                       for c in range(3)], -1)
        return rgb + a * hf * np.minimum(ratio, 1.6)[..., None]


class Room:
    """Cinemagraph of the outer image: the still stays (sharp, 2K) and only the
    parts that move in a locked-camera clip of it (candle flame, falling snow)
    come from the clip. The motion mask is found from the clip itself."""

    def __init__(self, path: Path, shape: tuple[int, int], portal: np.ndarray, start: float, speed: float,
                 still: np.ndarray, region: dict | None = None):
        self.clip = Inner(path, 0.0, 1.0)
        self.start, self.speed = start, speed
        H, W = shape
        if region:
            # clean regions instead of a motion map (a motion map is patchy: the
            # AI clip's frost and wood "boil" while sparse snow barely registers):
            # everything above "above" (fraction of the height: the window and
            # the candle), plus "circles" [[x, y, r], …] (fractions of the width)
            feather = float(region.get("feather", 0.015)) * H
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            m = np.clip((region["above"] * H - yy) / feather + 0.5, 0, 1)
            for cx_, cy_, r_ in region.get("circles", []):
                d = np.sqrt((xx - cx_ * W) ** 2 + (yy - cy_ * H) ** 2)
                m = np.maximum(m, np.clip((r_ * W - d) / feather + 0.5, 0, 1))
            # the portal's object (jar and lid) always comes from the sharp still
            ys, xs = np.nonzero(portal)
            pw, ph = xs.max() - xs.min(), ys.max() - ys.min()
            box = np.zeros((H, W), np.float32)
            top, bottom, side = region.get("still_pad", [0.3, 0.05, 0.12])
            box[max(0, int(ys.min() - top * ph)):int(ys.max() + bottom * ph),
                max(0, int(xs.min() - side * pw)):int(xs.max() + side * pw)] = 1
            box = ndimage.gaussian_filter(box, feather / 2)
            m = m * (1 - box)
            del yy, xx
        else:
            small = self.clip.frames[:, ::4, ::4].astype(np.float32).mean(-1)
            motion = small.std(0)
            m = np.clip((motion - 2.0) / 6.0, 0, 1)
            m = ndimage.grey_dilation(m, size=(5, 5))
            m = ndimage.gaussian_filter(m, 3)
            m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR),
                           np.float32) / 255
        # never inside the portal (its green may flicker in the clip)
        keep_out = ndimage.binary_dilation(portal, iterations=12)
        m[keep_out] = 0
        self.mask = m[..., None]
        # match the clip's colour to the still inside the moving areas
        first = np.asarray(Image.fromarray(self.clip.frames[0]).resize((W, H), Image.BILINEAR), np.float32)
        w = self.mask[..., 0] > 0.2
        if w.sum() > 100:
            self.gain = (still[w].astype(np.float32).mean(0) + 1) / (first[w].mean(0) + 1)
        else:
            self.gain = np.ones(3, np.float32)
        self.size = (W, H)
        print(f"room clip: moving area {float((self.mask > 0.2).mean()):.1%} of the frame, colour gain {np.round(self.gain, 3)}")

    def frame(self, t: float, still: np.ndarray) -> np.ndarray:
        ct = max(0.0, t - self.start) * self.speed
        f = np.asarray(Image.fromarray(self.clip.at(ct)).resize(self.size, Image.BICUBIC), np.float32) * self.gain
        return still * (1 - self.mask) + f * self.mask


def smoothstep(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def remux(folder: Path, spec_name: str, video_from: Path, out: Path) -> Path:
    """Redo only the sound (another song or mix) on an already rendered video."""
    spec = json.loads((folder / spec_name).read_text())
    timing = spec["timing"]
    hold_a, pull, hold_b = (float(timing[k]) for k in ("hold_start", "pull", "hold_end"))
    _mux(spec, folder, video_from, out, hold_a + pull + hold_b, (hold_a, pull))
    print(out)
    return out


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
    alpha, cx, cy, radius, main = portal_mask(outer)
    outer_f = despill(outer, alpha)
    shape = spec.get("shape", "sphere")
    ys, xs = np.nonzero(main)
    if shape == "cylinder":
        # an upright jar: centre and half-sizes from the mask's bounding box
        cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
        half_w, half_h = (xs.max() - xs.min()) / 2, (ys.max() - ys.min()) / 2
    else:
        half_w = half_h = radius
    print(f"portal ({shape}): centre ({cx:.0f}, {cy:.0f}), half size {half_w:.0f}x{half_h:.0f} px of {W2}x{H2}")

    inner = Inner(folder / spec["inner"], float(spec.get("inner_start", 0.0)),
                  float(spec.get("inner_speed", 1.0)))
    # the inner frame in OUTER pixel coordinates: centred on the portal, its
    # width = circle diameter x cover, its aspect its own
    cover = float(spec.get("cover", 1.1))
    # the inner frame must cover the portal both ways
    in_w = max(2 * half_w, 2 * half_h * inner.w / inner.h) * cover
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
    s_w = inside_rect(main, cx, cy, aspect) * start_fill
    print(f"start view {s_w:.0f} px wide = {s_w / in_w:.0%} of the inner frame "
          f"({inner.w * s_w / in_w:.0f} source px across the screen)")
    s_h = s_w * aspect
    S = np.array([cx - s_w / 2, cy - s_h / 2])
    e_w = (W2 if H2 / W2 >= aspect else H2 / aspect) / float(spec.get("end_zoom", 1.0))
    e_h = e_w * aspect
    # end view: centred on the portal sideways; its centre height a fraction of
    # the outer image ("end_center_y"), kept inside the image
    ecx = float(spec["end_center_x"]) * W2 if "end_center_x" in spec else cx
    ecx = min(max(ecx, e_w / 2), W2 - e_w / 2)
    ecy = float(spec.get("end_center_y", 0.5)) * H2
    ecy = min(max(ecy, e_h / 2), H2 - e_h / 2)
    E = np.array([ecx - e_w / 2, ecy - e_h / 2])
    k = e_w / s_w
    P = (E - k * S) / (1 - k)
    print(f"pull-back {k:.2f}x about ({P[0]:.0f}, {P[1]:.0f})")

    room = None
    if spec.get("outer_clip"):
        room = Room(folder / spec["outer_clip"], outer.shape[:2], main, float(spec.get("outer_clip_start", hold_a)),
                    float(spec.get("outer_clip_speed", 1.0)), outer, spec.get("outer_clip_region"))
    detail = Detail(folder, spec["inner_detail"], inner) if spec.get("inner_detail") else None
    sharp = spec.get("inner_sharpen")
    sharpen = (float(sharp[0]), int(sharp[1])) if sharp else None
    grain = float(spec.get("grain", 0.0))
    grain_rng = np.random.default_rng(5)
    lens = float(spec.get("lens", 0.15))
    glass = spec.get("glass", {})
    edge_dark = float(glass.get("edge", 0.35))
    highlight = float(glass.get("highlight", 0.22))

    # glass look, precomputed in OUTER coordinates
    yy, xx = np.mgrid[0:H2, 0:W2].astype(np.float32)
    dx, dy = (xx - cx) / half_w, (yy - cy) / half_h
    if shape == "cylinder":
        # a jar: darker towards the left/right walls, vertical reflection
        # streaks (a cool one from the window on the left, a warm candle glint
        # on the right), fading out towards the top and bottom
        ax = np.abs(dx)
        shade = 1 - edge_dark * np.clip((ax - 0.72) / 0.28, 0, 1) ** 1.6
        fade = np.clip((1 - np.abs(dy)) / 0.15, 0, 1)
        cool = np.exp(-((dx + 0.58) / 0.07) ** 2)[..., None] * np.array([0.85, 0.92, 1.0], np.float32)
        warm = 0.8 * np.exp(-((dx - 0.74) / 0.035) ** 2)[..., None] * np.array([1.0, 0.78, 0.5], np.float32)
        shine = highlight * 255 * (cool + warm) * fade[..., None]
    else:
        rho = np.sqrt(dx * dx + dy * dy)
        shade = 1 - edge_dark * np.clip((rho - 0.7) / 0.3, 0, 1) ** 1.6
        # reflection arc: a soft band along the upper-left of the sphere
        ang = np.arctan2(dy, dx)
        arc = np.exp(-((rho - 0.80) / 0.07) ** 2) * np.clip(np.cos(ang + 2.3), 0, 1) ** 3
        shine = (highlight * 255 * arc)[..., None] * np.ones(3, np.float32)
        glint = glass.get("glint")   # [angle_deg, rho, size]: a warm reflection of a light (the candle)
        if glint:
            gx = float(glint[1]) * np.cos(np.radians(glint[0]))
            gy = -float(glint[1]) * np.sin(np.radians(glint[0]))
            spot = np.exp(-(((dx - gx) ** 2 + (dy - gy) ** 2) / float(glint[2]) ** 2))
            shine = shine + (255 * 0.9 * spot)[..., None] * np.array([1.0, 0.8, 0.55], np.float32)
    del yy, xx

    out = folder / (spec.get("out", "reel.mp4") if not preview else "test/preview-reveal.mp4")
    out.parent.mkdir(parents=True, exist_ok=True)
    sel = frames if frames is not None else list(range(n_frames))
    with tempfile.TemporaryDirectory() as tmp:
        video = Path(tmp) / "video.mp4"
        enc = None
        if frames is None:
            enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                    "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-", "-c:v",
                                    "libx264", "-preset", "slow", "-crf", "15", "-maxrate", "22M", "-bufsize", "11M",
                                    "-pix_fmt", "yuv420p",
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
            # glass reflections fade in as the camera leaves the jar, so frame 0
            # shows only the inner scene
            g = smoothstep(u / 0.3) if pull > 0 else 1.0
            # outer layer (smooth when magnified; prefilter when shrunk); with an
            # outer clip, its moving parts (flame, falling snow) over the still
            src = room.frame(t, outer_f) if room is not None else outer_f
            src_alpha, src_shade, src_shine = alpha, shade, shine
            order = 3 if scale < 1 else 1
            if scale > 1.5:
                fac = scale / 1.2
                src = ndimage.zoom(outer_f, (1 / fac, 1 / fac, 1), order=1, prefilter=False)
                src_alpha = ndimage.zoom(alpha, 1 / fac, order=1, prefilter=False)
                src_shade = ndimage.zoom(shade, 1 / fac, order=1, prefilter=False)
                src_shine = ndimage.zoom(shine, (1 / fac, 1 / fac, 1), order=1, prefilter=False)
                cx_, cy_ = ox / fac, oy / fac
            else:
                fac, cx_, cy_ = 1.0, ox, oy
            coords = [cy_, cx_]
            o_rgb = np.stack([ndimage.map_coordinates(src[..., c], coords, order=order, mode="nearest")
                              for c in range(3)], -1)
            a = ndimage.map_coordinates(src_alpha, coords, order=1, mode="constant")[..., None]
            sh = ndimage.map_coordinates(src_shade, coords, order=1, mode="nearest")[..., None]
            sn = np.stack([ndimage.map_coordinates(src_shine[..., c], coords, order=1, mode="constant")
                           for c in range(3)], -1)

            # inner layer through the portal, with sphere refraction
            frame = Image.fromarray(inner.at(t))
            on_screen_w = in_w / scale               # the inner frame's width on screen, px
            if on_screen_w > inner.w * 1.05:
                # enlarged: Lanczos to the on-screen size, then a light unsharp
                # mask (measured 2026-12-08: the raw 720p clip enlarged this way
                # looks photographic; Flow's own 1080p upscale enlarged looked painted)
                target = int(on_screen_w)
                frame = frame.resize((target, round(target * inner.h / inner.w)), Image.LANCZOS)
                if sharpen:
                    frame = frame.filter(ImageFilter.UnsharpMask(radius=sharpen[0], percent=sharpen[1], threshold=2))
            else:
                target = max(64, min(inner.w, int(on_screen_w * 1.25)))
                if target < inner.w:
                    frame = frame.resize((target, round(target * inner.h / inner.w)), Image.LANCZOS)
            fr = np.asarray(frame, np.float32)
            fh, fw = fr.shape[:2]
            ddx, ddy = (ox - cx) / half_w, (oy - cy) / half_h
            if shape == "cylinder":
                # a cylinder bends light sideways only: magnified in the middle,
                # squeezed towards the walls
                bend = (1 - lens) + lens * np.clip(np.abs(ddx), 0, 1) ** 2
                ix = cx + ddx * bend * half_w
                iy = oy
            else:
                rr = np.sqrt(ddx * ddx + ddy * ddy)
                bend = (1 - lens) + lens * np.clip(rr, 0, 1) ** 2   # <1 in the middle: magnified
                ix = cx + ddx * bend * half_w
                iy = cy + ddy * bend * half_h
            px = (ix - in_x0) / in_w * fw - 0.5
            py = (iy - in_y0) / in_h * fh - 0.5
            i_rgb = np.stack([ndimage.map_coordinates(fr[..., c], [py, px], order=1, mode="nearest")
                              for c in range(3)], -1)
            if detail is not None and on_screen_w > inner.w * 1.05:
                i_rgb = detail.apply(i_rgb, (px + 0.5) / fw, (py + 0.5) / fh)
            i_rgb = i_rgb * (1 - (1 - sh) * g) + sn * g
            img = i_rgb * a + o_rgb * (1 - a)
            if grain:
                # one film grain over everything: hides the enlarged inner clip's
                # softness and makes the layers read as one camera
                img = img + grain_rng.normal(0, grain, img.shape[:2])[..., None]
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
        _mux(spec, folder, video, out, total, (hold_a, pull))
    print(out)
    return out


SR = 48000


def _audio(path: Path, start: float, speed: float, length: float) -> np.ndarray:
    """Mono float audio from start (source seconds), at speed (pitch kept), length seconds."""
    af = []
    s = speed
    while s < 0.5:
        af.append("atempo=0.5")
        s /= 0.5
    af.append(f"atempo={s:.4f}")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(start, 0):.3f}", "-i", str(path), "-vn", "-af",
                          ",".join(af), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).copy()
    n = int(length * SR)
    return np.pad(x, (0, max(0, n - len(x))))[:n]


def _lufs(x: np.ndarray) -> float:
    proc = subprocess.run(["ffmpeg", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af",
                           "ebur128", "-f", "null", "-"], input=x.astype(np.float32).tobytes(),
                          capture_output=True)
    for line in proc.stderr.decode().splitlines()[::-1]:
        if line.strip().startswith("I:"):
            return float(line.split()[1])
    return -70.0


def _mux(spec: dict, folder: Path, video: Path, out: Path, total: float, timing: tuple[float, float]) -> None:
    """Sound design: the inner clip's own sound (the storm) is loud at first and
    gets muffled, as if behind glass, while the camera pulls out; the outer
    clip's room sound and the song come up as the room is revealed."""
    from scipy import signal
    hold_a, pull = timing
    n = int(total * SR)
    tt = np.arange(n) / SR
    u = np.clip((tt - hold_a) / pull, 0, 1) if pull > 0 else np.ones(n)
    u = u * u * (3 - 2 * u)
    mix = np.zeros(n, np.float32)
    snd = spec.get("sound", {})
    if spec["inner"].endswith(".mp4"):
        storm = _audio(folder / spec["inner"], float(spec.get("inner_start", 0.0)),
                       float(spec.get("inner_speed", 1.0)), total)
        sos = signal.butter(4, float(snd.get("muffle_hz", 450)), "low", fs=SR, output="sos")
        muffled = signal.sosfiltfilt(sos, storm).astype(np.float32)
        g = 10 ** (float(snd.get("inner_db", 0.0)) / 20)
        mix += g * ((1 - u) * storm + u * muffled * 10 ** (float(snd.get("muffled_db", -4.0)) / 20))
    if spec.get("outer_clip"):
        start = float(spec.get("outer_clip_start", hold_a))
        room = _audio(folder / spec["outer_clip"], 0.0, float(spec.get("outer_clip_speed", 1.0)), total - start)
        room = np.concatenate([np.zeros(int(start * SR), np.float32), room])[:n]
        room = np.pad(room, (0, n - len(room)))
        mix += 10 ** (float(snd.get("outer_db", -6.0)) / 20) * u * room
    if spec.get("song"):
        song = Path(spec["song"])
        if not song.is_absolute():
            song = HERE / "sounds" / song
        # "song_at": Reel time where the song comes in (storm alone before it)
        at = float(spec.get("song_at", 0.0))
        music = _audio(song, float(spec.get("song_start", 0.0)), 1.0, total - at)
        music = np.concatenate([np.zeros(int(at * SR), np.float32), music])[:n]
        music = np.pad(music, (0, n - len(music)))
        fade_in = float(spec.get("song_fade_in", 0.0))
        if fade_in > 0:
            music *= np.clip((tt - at) / fade_in, 0, 1)
        low = 10 ** (float(snd.get("song_start_db", -14.0)) / 20)
        mix += 10 ** (float(spec.get("gain_db", 0.0)) / 20) * (low + (1 - low) * u) * music
    fade = float(spec.get("fade_out", 1.0))
    mix *= np.clip((total - tt) / fade, 0, 1)
    target = float(spec.get("lufs", -16.0))
    mix *= 10 ** ((target - _lufs(mix)) / 20)
    # soft-limit the peaks instead of turning everything down (a wave crash
    # would otherwise pull the whole Reel below the loudness target)
    knee = 0.8
    over = np.abs(mix) > knee
    mix[over] = np.sign(mix[over]) * (knee + (1 - knee) * np.tanh((np.abs(mix[over]) - knee) / (1 - knee)))
    mix *= 0.97
    wav = out.with_suffix(".wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    str(wav)], input=mix.tobytes(), check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(wav), "-map", "0:v:0", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-shortest", str(out)], check=True)
    wav.unlink()
    print(f"audio: {_lufs(mix):.1f} LUFS")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("folder")
    parser.add_argument("spec", nargs="?", default="reveal.json")
    parser.add_argument("--frames", help="comma-separated frame numbers: save stills to test/ instead")
    parser.add_argument("--preview", action="store_true", help="write test/preview-reveal.mp4")
    parser.add_argument("--remux", nargs=2, metavar=("VIDEO", "OUT"),
                        help="only redo the sound: take the picture from VIDEO, write OUT")
    args = parser.parse_args()
    if args.remux:
        remux(Path(args.folder), args.spec, Path(args.remux[0]), Path(args.remux[1]))
        return
    frames = [int(f) for f in args.frames.split(",")] if args.frames else None
    build(Path(args.folder), args.spec, frames, args.preview)


if __name__ == "__main__":
    sys.exit(main())
