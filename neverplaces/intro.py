"""The opening cards for Sideways Reels (the pattern @agiaayush.arts and @voidseasonart use).

Usage: python neverplaces/intro.py <out.mp4> [rotate_seconds] [headphones_seconds]

Card 1 (default 4.5 s): black; a thin phone outline turns 90 degrees
counterclockwise (the user's direction, 2026-12-07) between two curved gold
arrows, then a gold checkmark draws itself on its screen; gold "Rotate Your
Phone" above and "For Better Experience" below.
Card 2 (default 2.5 s): small white "USE HEADPHONES FOR THE BEST EXPERIENCE"
with a headphone icon, drawn sideways so it reads once the phone is turned.

Smoothness (the user asked for a clean, smooth animation): every shape is drawn
as geometry at 4x size and scaled down (anti-aliasing), the phone is drawn
already rotated (never a rotated bitmap), strokes have round caps and joins,
and moving frames average 4 sub-frames (motion blur).
"""
import math
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
SS = 4                                   # supersampling factor for shapes
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
GOLD = (232, 186, 74)
OUTLINE = (176, 152, 98)                 # the phone's thin outline: softer gold
SCREEN = (16, 16, 16)

# The icon area: a square around the phone, drawn at SS x and scaled down.
CENTER = (W // 2, int(H * 0.47))
BOX = 760


# ---- timing helpers -----------------------------------------------------------

def clamp(x):
    return max(0.0, min(1.0, x))


def in_out(x):
    """Cubic ease in and out."""
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_out(x):
    """Cubic ease out."""
    return 1 - (1 - clamp(x)) ** 3


def fade(t, length, edge=0.4):
    return clamp(min(t / edge, (length - t) / edge))


# ---- geometry (all in supersampled icon-box pixels) ---------------------------

def rounded_rect(cx, cy, w, h, r, angle, steps=10):
    """Outline points of a rounded rectangle centered on (cx, cy), turned by angle (radians, CCW on screen)."""
    pts = []
    corners = ((w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0),
               (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180))
    for x0, y0, start in corners:
        for k in range(steps + 1):
            a = math.radians(start + 90 * k / steps)
            pts.append((x0 + r * math.cos(a), y0 + r * math.sin(a)))
    # Screen y points down, so a counterclockwise turn is a negative math angle.
    ca, sa = math.cos(-angle), math.sin(-angle)
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]


def stroke(d, pts, color, width, closed=False):
    """A polyline with round joins and round caps."""
    if closed:
        pts = pts + pts[:1]
    d.line(pts, fill=color, width=width, joint="curve")
    r = width / 2
    for x, y in (pts[0], pts[-1]):
        d.ellipse([x - r, y - r, x + r, y + r], fill=color)


def arc_points(cx, cy, radius, start_deg, sweep_deg, steps=48):
    """Points along a circle; a positive sweep runs counterclockwise on screen."""
    return [(cx + radius * math.cos(math.radians(start_deg + sweep_deg * k / steps)),
             cy - radius * math.sin(math.radians(start_deg + sweep_deg * k / steps))) for k in range(steps + 1)]


def arrowhead(d, tip, prev, color, size):
    """A filled triangle at tip, pointing away from prev."""
    ang = math.atan2(tip[1] - prev[1], tip[0] - prev[0])
    left = (tip[0] - size * math.cos(ang - 0.5), tip[1] - size * math.sin(ang - 0.5))
    right = (tip[0] - size * math.cos(ang + 0.5), tip[1] - size * math.sin(ang + 0.5))
    nose = (tip[0] + size * 0.25 * math.cos(ang), tip[1] + size * 0.25 * math.sin(ang))
    d.polygon([nose, left, right], fill=color)


# ---- card 1 -------------------------------------------------------------------

def icon_layer(t):
    """The phone, arrows and checkmark at time t, drawn at SS x and scaled down to BOX x BOX."""
    big = Image.new("RGBA", (BOX * SS, BOX * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    c = BOX * SS / 2
    turn = in_out((t - 0.9) / 0.9)                          # 0.9 s .. 1.8 s: the quarter turn
    angle = math.radians(90) * turn
    phone = rounded_rect(c, c, 150 * SS, 290 * SS, 26 * SS, angle)
    d.polygon(phone, fill=SCREEN + (255,))
    stroke(d, phone, OUTLINE + (255,), 5 * SS, closed=True)
    # Arrows grow in (0.45..0.85 s), travel with the turn, then fade (1.85..2.2 s).
    grow = ease_out((t - 0.45) / 0.4)
    arrows_alpha = grow * (1 - ease_out((t - 1.85) / 0.35))
    if arrows_alpha > 0.01:
        color = GOLD + (int(255 * arrows_alpha),)
        for base in (25, 205):                              # two arcs on opposite sides
            pts = arc_points(c, c, 215 * SS, base + 90 * turn, 50 * grow)
            stroke(d, pts, color, 9 * SS)
            if grow > 0.15:
                arrowhead(d, pts[-1], pts[-4], color, 34 * SS)
    # The checkmark draws itself once the phone is turned (2.0..2.45 s) and settles.
    draw = ease_out((t - 2.0) / 0.45)
    if draw > 0:
        s = SS * (1 + 0.06 * math.sin(math.pi * clamp((t - 2.0) / 0.6)))
        a, b, e = (c - 50 * s, c + 2 * s), (c - 14 * s, c + 38 * s), (c + 56 * s, c - 34 * s)
        first = clamp(draw / 0.38)
        pts = [a, (a[0] + (b[0] - a[0]) * first, a[1] + (b[1] - a[1]) * first)]
        if draw > 0.38:
            second = (draw - 0.38) / 0.62
            pts.append((b[0] + (e[0] - b[0]) * second, b[1] + (e[1] - b[1]) * second))
        stroke(d, pts, GOLD + (255,), 14 * SS)
    return big.resize((BOX, BOX), Image.LANCZOS)


def blurred_icon(t):
    """Motion blur: while something moves, average four sub-frames across the frame's time slice."""
    if not 0.4 < t < 2.6:
        return icon_layer(t)
    icon = icon_layer(t)
    for k in range(1, 4):
        icon = Image.blend(icon, icon_layer(t + k / (FPS * 4)), 1 / (k + 1))
    return icon


def card_rotate(t, length, font):
    frame = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    alpha = fade(t, length)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    icon = blurred_icon(t)
    layer.paste(icon, (CENTER[0] - BOX // 2, CENTER[1] - BOX // 2))
    d = ImageDraw.Draw(layer)
    for text, y in (("Rotate Your Phone", H * 0.30), ("For Better Experience", H * 0.615)):
        width = d.textlength(text, font=font)
        d.text(((W - width) / 2, y), text, font=font, fill=GOLD + (255,))
    layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
    frame.alpha_composite(layer)
    return frame


# ---- card 2 -------------------------------------------------------------------

def headphones(size):
    """A clean headphone icon, drawn at SS x and scaled down."""
    big = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    s = size * SS
    stroke(d, arc_points(s / 2, s * 0.56, s * 0.38, 0, 180), (255, 255, 255, 255), int(s * 0.075))
    for x in (s * 0.12, s * 0.88):
        d.rounded_rectangle([x - s * 0.1, s * 0.52, x + s * 0.1, s * 0.92], radius=s * 0.07, fill=(255, 255, 255, 255))
    return big.resize((size, size), Image.LANCZOS)


def card_headphones(t, length, font):
    frame = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    alpha = fade(t, length)
    side = Image.new("RGBA", (H, W), (0, 0, 0, 0))           # laid out as landscape, then turned
    d = ImageDraw.Draw(side)
    icon = headphones(86)
    side.paste(icon, ((H - icon.width) // 2, int(W * 0.38)), icon)
    text = "USE HEADPHONES FOR THE BEST EXPERIENCE"
    width = d.textlength(text, font=font)
    d.text(((H - width) / 2, W * 0.38 + icon.height + 26), text, font=font, fill=(255, 255, 255, 255))
    # An exact quarter turn (no resampling) to match a phone turned counterclockwise.
    side = side.transpose(Image.Transpose.ROTATE_270)
    side.putalpha(side.getchannel("A").point(lambda v: int(v * alpha)))
    frame.alpha_composite(side)
    return frame


def main(out_path, rotate_seconds=4.5, headphones_seconds=2.5):
    big, small = ImageFont.truetype(BOLD, 58), ImageFont.truetype(BOLD, 34)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "14",
                           "-preset", "slow", "-pix_fmt", "yuv420p", out_path], stdin=subprocess.PIPE)
    for n in range(round(rotate_seconds * FPS)):
        ff.stdin.write(card_rotate(n / FPS, rotate_seconds, big).tobytes())
    for n in range(round(headphones_seconds * FPS)):
        ff.stdin.write(card_headphones(n / FPS, headphones_seconds, small).tobytes())
    ff.stdin.close()
    ff.wait()


if __name__ == "__main__":
    main(sys.argv[1], *(float(a) for a in sys.argv[2:4]))
