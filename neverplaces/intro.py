"""The opening cards for never.places Sideways Reels (v6, 2026-12-07).

Usage: python neverplaces/intro.py <out.mp4> [total_seconds]

Look modeled on @agiaayush.arts' intro (the user's pick for the cleanest one),
in a 1440x2560 file (the size that account posts).

Card 1 (0 .. 3.3 s), upright so it reads on a phone held normally (user,
2026-12-07): a glossy phone with a gold rim, two gold arrows grow, the phone
turns a quarter counterclockwise to landscape, a green ring draws itself on
its screen and a green checkmark draws inside it with a small pop, then a light glint sweeps across; bold
gold "Rotate Your Phone" above and "For Better Experience" below (Orbitron
Bold, gold gradient).
Card 2 (3.4 s .. end), sideways like the scenes (laid out 2560x1440 and
rotated clockwise): a white headphones icon over "USE HEADPHONES FOR THE BEST
EXPERIENCE" (Lato Bold). The default total, 5.06 s, ends the intro on Sleeping
city's first big hit, where the first world cuts in.

Clean edges: shapes are drawn at 3x and scaled down, text is rendered at full
size from vector fonts, the turn is motion-blurred over 4 sub-frames, and the
file is encoded at CRF 12. Fonts (SIL Open Font License) are in
neverplaces/fonts/.
"""
from __future__ import annotations

import math
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE / "fonts"
W, H, FPS = 2560, 1440, 30          # card 2's sideways layout (rotated clockwise into the file)
PW, PH = 1440, 2560                 # the file / card 1, upright
SS = 3                              # supersampling for shapes
GOLD_TOP, GOLD_MID, GOLD_LOW = (255, 232, 120), (246, 196, 44), (196, 134, 14)
RIM = (214, 178, 96)
CARD1_END = 3.3
CARD2_START = 3.4


# ---- timing -------------------------------------------------------------------

def clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


def ease_out(x: float) -> float:
    return 1 - (1 - clamp(x)) ** 3


def in_out(x: float) -> float:
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def window(t: float, start: float, end: float, fade_in: float = 0.3, fade_out: float = 0.3) -> float:
    """Opacity of something shown from start to end with eased fades."""
    return ease_out((t - start) / fade_in) * (1 - in_out((t - (end - fade_out)) / fade_out))


# ---- text ---------------------------------------------------------------------

def orbitron(size: int) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(str(FONTS / "Orbitron.ttf"), size)
    font.set_variation_by_axes([700])
    return font


def fit_font(make, text: str, width: int) -> ImageFont.FreeTypeFont:
    size = 40
    while make(size + 2).getlength(text) < width:
        size += 2
    return make(size)


@lru_cache(maxsize=None)
def gold_text(text: str, size_px: int) -> Image.Image:
    """Bold gold text with a vertical gradient, a dark edge and a soft glow (RGBA)."""
    font = orbitron(size_px)
    left, top, right, bottom = font.getbbox(text, stroke_width=2)
    pad = 40
    size = (right - left + 2 * pad, bottom - top + 2 * pad)
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).text((pad - left, pad - top), text, font=font, fill=255)
    edge = Image.new("L", size, 0)
    ImageDraw.Draw(edge).text((pad - left, pad - top), text, font=font, fill=255,
                              stroke_width=2, stroke_fill=255)
    # Gradient across the glyph height: bright top, rich middle, deep bottom.
    ys = np.linspace(0, 1, size[1])[:, None]
    g0, g1, g2 = (np.array(c, float) for c in (GOLD_TOP, GOLD_MID, GOLD_LOW))
    upper = g0 + (g1 - g0) * np.clip(ys / 0.5, 0, 1)
    lower = g1 + (g2 - g1) * np.clip((ys - 0.5) / 0.5, 0, 1)
    grad = np.where(ys < 0.5, upper, lower)
    rgb = np.broadcast_to(grad[:, None, :], (size[1], size[0], 3)).astype(np.uint8)
    face = Image.fromarray(np.ascontiguousarray(rgb), "RGB")
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    glow = Image.new("RGBA", size, GOLD_MID + (0,))
    glow.putalpha(edge.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.18)))
    out.alpha_composite(glow)
    rim = Image.new("RGBA", size, (48, 30, 2, 255))
    rim.putalpha(edge)
    out.alpha_composite(rim)
    face_rgba = face.convert("RGBA")
    face_rgba.putalpha(mask)
    out.alpha_composite(face_rgba)
    return out


@lru_cache(maxsize=None)
def headphones_card() -> Image.Image:
    """White headphones icon over the caption, full frame RGBA."""
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    text = "USE HEADPHONES FOR THE BEST EXPERIENCE"
    font = fit_font(lambda s: ImageFont.truetype(str(FONTS / "Lato-Bold.ttf"), s), text, int(W * 0.5))
    tw = font.getlength(text)
    ImageDraw.Draw(out).text(((W - tw) / 2, H * 0.585), text, font=font, fill=(250, 250, 250, 255))
    # Icon: a band and two ear cups, drawn big and scaled down.
    s = SS
    box = 260
    icon = Image.new("RGBA", (box * s, box * s), (0, 0, 0, 0))
    big_box = 380
    d = ImageDraw.Draw(icon)
    cx = box * s / 2
    band_r, band_w = 92 * s, 18 * s
    d.arc([cx - band_r, 40 * s, cx + band_r, 40 * s + 2 * band_r], 180, 360, fill=(250, 250, 250, 255), width=band_w)
    for side in (-1, 1):
        x0 = cx + side * band_r - (0 if side < 0 else 0)
        stem = [x0 - band_w / 2, 40 * s + band_r - 4 * s, x0 + band_w / 2, 150 * s]
        d.rectangle(stem, fill=(250, 250, 250, 255))
        cup_w, cup_h = 52 * s, 96 * s
        cxp = x0 + side * 4 * s
        d.rounded_rectangle([cxp - cup_w / 2, 128 * s, cxp + cup_w / 2, 128 * s + cup_h], radius=18 * s,
                            fill=(250, 250, 250, 255))
    icon = icon.resize((big_box, big_box), Image.LANCZOS)
    out.alpha_composite(icon, (int((W - big_box) / 2), int(H * 0.585 - big_box - 30)))
    return out


# ---- the phone ----------------------------------------------------------------

PHONE_W, PHONE_H, PHONE_R = 300, 600, 44     # upright size, card 1 pixels
ICON = 1100                                   # square area around the phone
GREEN_A, GREEN_B = (120, 255, 150), (22, 196, 86)


def rotated_rect(c: float, w: float, h: float, r: float, angle: float, steps: int = 12) -> list[tuple[float, float]]:
    pts = []
    for x0, y0, start in ((w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0),
                          (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180)):
        for k in range(steps + 1):
            a = math.radians(start + 90 * k / steps)
            pts.append((x0 + r * math.cos(a), y0 + r * math.sin(a)))
    ca, sa = math.cos(-angle), math.sin(-angle)          # counterclockwise on screen
    return [(c + x * ca - y * sa, c + x * sa + y * ca) for x, y in pts]


def arrow(d: ImageDraw.ImageDraw, c: float, radius: float, start: float, sweep: float, width: float,
          color: tuple[int, int, int, int]) -> None:
    """A thick curved arrow along a circle around c; positive sweep runs counterclockwise."""
    steps = 40
    pts = [(c + radius * math.cos(math.radians(start + sweep * k / steps)),
            c - radius * math.sin(math.radians(start + sweep * k / steps))) for k in range(steps + 1)]
    d.line(pts, fill=color, width=int(width), joint="curve")
    x, y = pts[0]
    d.ellipse([x - width / 2, y - width / 2, x + width / 2, y + width / 2], fill=color)
    tip, prev = pts[-1], pts[-3]
    ang = math.atan2(tip[1] - prev[1], tip[0] - prev[0])
    size = width * 2.1
    nose = (tip[0] + size * 0.9 * math.cos(ang), tip[1] + size * 0.9 * math.sin(ang))
    left = (tip[0] + size * math.cos(ang + math.pi / 2), tip[1] + size * math.sin(ang + math.pi / 2))
    right = (tip[0] + size * math.cos(ang - math.pi / 2), tip[1] + size * math.sin(ang - math.pi / 2))
    d.polygon([nose, left, right], fill=color)


@lru_cache(maxsize=4)
def _diagonal(size: tuple[int, int], stops: tuple) -> np.ndarray:
    """RGB gradient running from the top-left corner to the bottom-right."""
    yy, xx = np.mgrid[0:size[1], 0:size[0]]
    k = (xx / size[0] + yy / size[1]) / 2
    pos = np.array([p for p, _ in stops]); cols = np.array([c for _, c in stops], float)
    out = np.empty(k.shape + (3,))
    for ch in range(3):
        out[..., ch] = np.interp(k, pos, cols[:, ch])
    return out.astype(np.uint8)


def gold_fill(size, mask: Image.Image, opacity: float) -> Image.Image:
    rgb = _diagonal(size, ((0, (255, 236, 150)), (0.35, (226, 182, 82)), (0.6, (250, 214, 120)), (1, (168, 122, 40))))
    layer = Image.fromarray(rgb, "RGB").convert("RGBA")
    layer.putalpha(mask.point(lambda v: int(v * opacity)))
    return layer


def screen_fill(size, mask: Image.Image, opacity: float) -> Image.Image:
    rgb = _diagonal(size, ((0, (44, 44, 48)), (0.5, (24, 24, 27)), (1, (12, 12, 14))))
    layer = Image.fromarray(rgb, "RGB").convert("RGBA")
    layer.putalpha(mask.point(lambda v: int(v * opacity)))
    return layer


def phone_layer(t: float) -> Image.Image:
    """Phone, arrows and glint at time t: ICON x ICON RGBA."""
    big = Image.new("RGBA", (ICON * SS, ICON * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    c = ICON * SS / 2
    turn = in_out((t - 0.7) / 0.65)
    angle = math.radians(90) * turn
    appear = ease_out(t / 0.35)
    scale = SS * (0.92 + 0.08 * appear)
    w, h, r = PHONE_W * scale, PHONE_H * scale, PHONE_R * scale
    body = rotated_rect(c, w, h, r, angle)
    a = int(255 * appear)
    rim_mask = Image.new("L", big.size, 0)
    ImageDraw.Draw(rim_mask).line(body + body[:1], fill=255, width=int(6 * scale), joint="curve")
    glow = Image.new("RGBA", big.size, GOLD_MID + (0,))
    glow.putalpha(rim_mask.filter(ImageFilter.GaussianBlur(9 * SS)).point(lambda v: int(v * 0.45 * appear)))
    big.alpha_composite(glow)
    d.polygon(body, fill=(5, 5, 5, a))
    big.alpha_composite(gold_fill(big.size, rim_mask, appear))
    screen = rotated_rect(c, w - 30 * scale, h - 30 * scale, r * 0.55, angle)
    shade = Image.new("L", big.size, 0)
    ImageDraw.Draw(shade).polygon(screen, fill=255)
    big.alpha_composite(screen_fill(big.size, shade, appear))
    # Green check, unhurried (user, 2026-12-07: the first version came in too
    # fast): a short beat after the phone lands, the ring draws itself
    # counterclockwise from the top (1.45 .. 1.95 s), the checkmark draws inside
    # it (1.95 .. 2.3 s), then a springy pop with a glow pulse and a faint green
    # wash over the screen.
    ring = in_out((t - 1.45) / 0.5)
    tick = in_out((t - 1.95) / 0.35)
    if ring > 0:
        since = t - 2.3
        spring = 0.0 if since <= 0 else 0.13 * math.exp(-5.5 * since) * math.sin(since * 2 * math.pi / 0.42)
        pulse = 0.0 if since <= 0 else math.exp(-3.0 * since) * min(1.0, since / 0.06)
        size = 1 + spring
        radius = 0.30 * PHONE_W * scale * size
        width = 0.06 * PHONE_W * scale * size
        if pulse > 0.01:
            wash = Image.new("RGBA", big.size, GREEN_B + (0,))
            wash.putalpha(shade.point(lambda v: int(v * 0.16 * pulse)))
            big.alpha_composite(wash)
        m = Image.new("L", big.size, 0)
        md = ImageDraw.Draw(m)
        steps = 90
        sweep = 360 * ring
        pts = [(c + radius * math.cos(math.radians(90 + sweep * k / steps)),
                c - radius * math.sin(math.radians(90 + sweep * k / steps))) for k in range(steps + 1)]
        md.line(pts, fill=255, width=int(width), joint="curve")
        for x, y in (pts[0], pts[-1]):
            md.ellipse([x - width / 2, y - width / 2, x + width / 2, y + width / 2], fill=255)
        if tick > 0:
            u = radius / 100
            p0, p1, p2 = (c - 42 * u, c + 2 * u), (c - 12 * u, c + 32 * u), (c + 46 * u, c - 30 * u)
            first = clamp(tick / 0.35)
            line = [p0, (p0[0] + (p1[0] - p0[0]) * first, p0[1] + (p1[1] - p0[1]) * first)]
            if tick > 0.35:
                second = (tick - 0.35) / 0.65
                line.append((p1[0] + (p2[0] - p1[0]) * second, p1[1] + (p2[1] - p1[1]) * second))
            tw = width * 1.15 * (0.35 + 0.65 * clamp(tick / 0.12))   # no dot at the start
            md.line(line, fill=255, width=int(tw), joint="curve")
            for x, y in (line[0], line[-1]):
                md.ellipse([x - tw / 2, y - tw / 2, x + tw / 2, y + tw / 2], fill=255)
        glow = Image.new("RGBA", big.size, GREEN_B + (0,))
        glow.putalpha(m.filter(ImageFilter.GaussianBlur((14 + 10 * pulse) * SS))
                      .point(lambda v: int(min(255, v * (0.5 + 0.5 * pulse)))))
        big.alpha_composite(glow)
        rgb = _diagonal(big.size, ((0, GREEN_A), (0.5, (60, 226, 112)), (1, GREEN_B)))
        face = Image.fromarray(rgb, "RGB").convert("RGBA")
        face.putalpha(m)
        big.alpha_composite(face)
    # Glint: a soft diagonal light band crossing the screen after the arrow.
    g = clamp((t - 2.5) / 0.6)
    if 0 < g < 1:
        mask = Image.new("L", big.size, 0)
        ImageDraw.Draw(mask).polygon(screen, fill=255)
        band = Image.new("L", big.size, 0)
        bd = ImageDraw.Draw(band)
        span = (w + h) * 0.9
        x = c - span / 2 + span * in_out(g)
        bw = 60 * scale
        bd.polygon([(x - bw, c + h), (x + bw, c + h), (x + bw + h * 0.9, c - h), (x - bw + h * 0.9, c - h)], fill=150)
        band = band.filter(ImageFilter.GaussianBlur(18 * SS))
        light = Image.new("RGBA", big.size, (255, 255, 255, 0))
        light.putalpha(Image.fromarray((np.asarray(band, float) * np.asarray(mask, float) / 255).astype(np.uint8)))
        big.alpha_composite(light)
    # Arrows: grow in, ride along with the turn, fade once it lands.
    grow = ease_out((t - 0.25) / 0.4)
    alpha = grow * (1 - ease_out((t - 1.3) / 0.3))
    if alpha > 0.01:
        color = GOLD_MID + (int(255 * alpha),)
        for base in (40, 220):
            arrow(d, c, 430 * SS, base + 90 * turn, 48 * grow + 0.1, 26 * SS, color)
    return big.resize((ICON, ICON), Image.LANCZOS)


def blurred_phone(t: float) -> Image.Image:
    if not 0.65 < t < 1.4:
        return phone_layer(t)
    layer = phone_layer(t)
    for k in range(1, 4):
        layer = Image.blend(layer, phone_layer(t + k / (FPS * 4)), 1 / (k + 1))
    return layer


# ---- frames -------------------------------------------------------------------

def place(frame: Image.Image, layer: Image.Image, cx: float, cy: float, opacity: float) -> None:
    if opacity <= 0.003:
        return
    if opacity < 0.997:
        layer = layer.copy()
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * opacity)))
    frame.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))


@lru_cache(maxsize=1)
def text_size() -> int:
    """One size for both lines: the longer one spans 80% of the upright width."""
    return fit_font(orbitron, "For Better Experience", int(PW * 0.8)).size


def frame_at(t: float, total: float) -> Image.Image:
    """The upright PW x PH frame at time t."""
    if t < CARD1_END:
        frame = Image.new("RGBA", (PW, PH), (0, 0, 0, 255))
        card = window(t, 0, CARD1_END, fade_in=0.01, fade_out=0.3)
        place(frame, blurred_phone(t), PW / 2, PH * 0.5, card)
        rise = ease_out((t - 0.2) / 0.4)
        place(frame, gold_text("Rotate Your Phone", text_size()), PW / 2, PH * 0.29 - 18 * (1 - rise), card * rise)
        rise = ease_out((t - 1.05) / 0.4)
        place(frame, gold_text("For Better Experience", text_size()), PW / 2, PH * 0.71 + 18 * (1 - rise), card * rise)
        return frame
    side = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    if t >= CARD2_START:
        appear = ease_out((t - CARD2_START) / 0.35)
        layer = headphones_card()
        if appear < 1:
            s = 0.97 + 0.03 * appear
            layer = layer.resize((int(W * s), int(H * s)), Image.LANCZOS)
        place(side, layer, W / 2, H / 2, appear)
    return side.transpose(Image.Transpose.ROTATE_270)      # clockwise, like the scenes


def render(out: str, total: float = 5.06) -> None:
    count = round(total * FPS)
    ffmpeg = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{PW}x{PH}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "12",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i in range(count):
        ffmpeg.stdin.write(frame_at(i / FPS, total).convert("RGB").tobytes())
    ffmpeg.stdin.close()
    if ffmpeg.wait():
        raise SystemExit("ffmpeg failed")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    render(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 5.06)
