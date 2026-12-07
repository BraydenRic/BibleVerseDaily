"""The 'turn your phone sideways' opening card for Sideways Reels.

Usage: python make_intro.py <background.jpg> <out.mp4> [seconds]
The background is the Reel's first frame (already rotated into 9:16), blurred
and darkened so the card flows straight into the video. A phone outline turns
90 degrees while the line reads "for the best experience / turn your phone".
"""
import math
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
LIGHT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-ExtraLight.ttf"


def phone_icon(size=(230, 420), stroke=12):
    """A plain phone outline with a speaker slot, drawn larger than needed so rotation stays smooth."""
    pad = 40
    icon = Image.new("RGBA", (size[0] + pad * 2, size[1] + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(icon)
    d.rounded_rectangle([pad, pad, pad + size[0], pad + size[1]], radius=38, outline="white", width=stroke)
    d.rounded_rectangle([pad + size[0] / 2 - 32, pad + 26, pad + size[0] / 2 + 32, pad + 36], radius=5, fill="white")
    return icon


def ease(x):
    """Smooth start and stop for the turn."""
    x = max(0.0, min(1.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def main(background, out, seconds=2.0):
    bg = Image.open(background).convert("RGB").resize((W, H))
    bg = bg.filter(ImageFilter.GaussianBlur(28))
    bg = Image.blend(bg, Image.new("RGB", (W, H), "black"), 0.55)
    icon = phone_icon()
    small, big = ImageFont.truetype(LIGHT, 54), ImageFont.truetype(BOLD, 62)
    frames = round(seconds * FPS)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18",
                           "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for n in range(frames):
        t = n / FPS
        frame = bg.copy()
        # The phone turns clockwise (like the viewer will) between 0.35 s and 1.15 s.
        angle = -90 * ease((t - 0.35) / 0.8)
        turned = icon.rotate(angle, resample=Image.BICUBIC, expand=True)
        frame.paste(turned, ((W - turned.width) // 2, int(H * 0.40) - turned.height // 2), turned)
        d = ImageDraw.Draw(frame)
        fade = int(255 * min(1.0, t / 0.25))
        for text, font, y in (("for the best experience", small, H * 0.60), ("turn your phone sideways", big, H * 0.60 + 78)):
            width = d.textlength(text, font=font)
            d.text(((W - width) / 2, y), text, font=font, fill=(255, 255, 255, fade))
        ff.stdin.write(frame.tobytes())
    ff.stdin.close()
    ff.wait()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 2.0)
