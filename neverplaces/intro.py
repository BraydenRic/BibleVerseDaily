"""The opening cards for Sideways Reels (the pattern @agiaayush.arts and @voidseasonart use).

Usage: python neverplaces/intro.py <out.mp4> [rotate_seconds] [headphones_seconds]

Card 1 (default 4.5 s): black, a thin phone outline turns 90 degrees
counterclockwise (the user's call, 2026-12-07) between two curved arrows, then
a gold checkmark draws itself on its screen; gold "Rotate Your Phone" above and "For Better
Experience" below, upright for a viewer still holding the phone upright.
Card 2 (default 2.5 s): small white "USE HEADPHONES FOR THE BEST EXPERIENCE"
with a headphone icon, drawn sideways so it reads once the phone is turned.
Both fade in and out. The lengths are arguments so the cards can end on the
song's first big hit.
"""
import math
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
GOLD = (232, 186, 74)
LINE = (150, 132, 90)          # the phone outline: dim gold-grey, like the references


def ease(x):
    x = max(0.0, min(1.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def fade(t, length, edge=0.35):
    """0..1 opacity: fade in at the start, out at the end."""
    return max(0.0, min(1.0, t / edge, (length - t) / edge))


def phone(scale=1.0):
    """Thin phone outline with a faint screen band, on a transparent canvas big enough to rotate."""
    w, h, pad = int(150 * scale), int(290 * scale), 60
    img = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([pad, pad, pad + w, pad + h], radius=int(24 * scale), outline=LINE + (255,), width=5,
                        fill=(18, 18, 18, 255))
    return img


def checkmark(frame, center, progress, opacity):
    """A gold checkmark drawn stroke by stroke (progress 0..1) on the turned phone's screen."""
    if progress <= 0:
        return
    progress = min(1.0, progress)
    d = ImageDraw.Draw(frame)
    color = GOLD + (int(255 * opacity),)
    cx, cy = center
    points = [(cx - 52, cy + 2), (cx - 14, cy + 38), (cx + 58, cy - 36)]
    first = min(1.0, progress / 0.4)                     # the short stroke takes the first 40 %
    x = points[0][0] + (points[1][0] - points[0][0]) * first
    y = points[0][1] + (points[1][1] - points[0][1]) * first
    d.line([points[0], (x, y)], fill=color, width=14, joint="curve")
    if progress > 0.4:
        second = (progress - 0.4) / 0.6
        x = points[1][0] + (points[2][0] - points[1][0]) * second
        y = points[1][1] + (points[2][1] - points[1][1]) * second
        d.line([points[1], (x, y)], fill=color, width=14, joint="curve")
        d.ellipse([points[1][0] - 7, points[1][1] - 7, points[1][0] + 7, points[1][1] + 7], fill=color)


def arrows(frame, center, radius, opacity, angle):
    """Two curved gold arrows circling the phone, turning with it."""
    d = ImageDraw.Draw(frame)
    color = GOLD + (int(255 * opacity),)
    for start in (angle - 70, angle + 110):
        box = [center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius]
        d.arc(box, start, start + 40, fill=color, width=9)
        tip = math.radians(start)                        # PIL arcs run clockwise; the head sits at the start
        x, y = center[0] + radius * math.cos(tip), center[1] + radius * math.sin(tip)
        # Arrowhead pointing along the counterclockwise direction of travel.
        heading = tip - math.pi / 2
        for side in (-0.55, 0.55):
            d.line([x, y, x - 30 * math.cos(heading + side), y - 30 * math.sin(heading + side)], fill=color, width=9)


def headphones(size=90):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.arc([8, 6, size - 8, size + 10], 180, 360, fill="white", width=8)
    for x in (6, size - 30):
        d.rounded_rectangle([x, size * 0.48, x + 24, size - 6], radius=8, fill="white")
    return img


def card_rotate(t, length, font):
    frame = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    alpha = fade(t, length)
    center = (W // 2, int(H * 0.47))
    # Upright for 0.6 s, then a counterclockwise quarter turn over 1.1 s, then held.
    angle = 90 * ease((t - 0.6) / 1.1)
    turned = phone().rotate(angle, resample=Image.BICUBIC, expand=True)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.paste(turned, (center[0] - turned.width // 2, center[1] - turned.height // 2), turned)
    arrow_alpha = alpha * min(1.0, max(0.0, (t - 0.3) / 0.3)) * (1 - ease((t - 1.9) / 0.4))
    arrows(layer, center, 205, arrow_alpha, -angle)
    checkmark(layer, center, (t - 1.85) / 0.45, 1.0)
    d = ImageDraw.Draw(layer)
    for text, y in (("Rotate Your Phone", H * 0.33), ("For Better Experience", H * 0.60)):
        width = d.textlength(text, font=font)
        d.text(((W - width) / 2, y), text, font=font, fill=GOLD + (255,))
    layer.putalpha(layer.getchannel("A").point(lambda a: int(a * alpha)))
    frame.alpha_composite(layer)
    return frame


def card_headphones(t, length, font):
    frame = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    alpha = fade(t, length)
    # Draw it as a landscape card, then turn it to match the turned phone.
    side = Image.new("RGBA", (H, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(side)
    icon = headphones()
    side.paste(icon, ((H - icon.width) // 2, int(W * 0.40)), icon)
    text = "USE HEADPHONES FOR THE BEST EXPERIENCE"
    width = d.textlength(text, font=font)
    d.text(((H - width) / 2, W * 0.40 + icon.height + 24), text, font=font, fill=(255, 255, 255, 255))
    side = side.rotate(-90, expand=True)                 # matches a phone turned counterclockwise
    side.putalpha(side.getchannel("A").point(lambda a: int(a * alpha)))
    frame.alpha_composite(side)
    return frame


def main(out, rotate_seconds=4.5, headphones_seconds=2.5):
    big, small = ImageFont.truetype(BOLD, 58), ImageFont.truetype(BOLD, 34)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18",
                           "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for n in range(round(rotate_seconds * FPS)):
        ff.stdin.write(card_rotate(n / FPS, rotate_seconds, big).tobytes())
    for n in range(round(headphones_seconds * FPS)):
        ff.stdin.write(card_headphones(n / FPS, headphones_seconds, small).tobytes())
    ff.stdin.close()
    ff.wait()


if __name__ == "__main__":
    main(sys.argv[1], *(float(a) for a in sys.argv[2:4]))
