"""Finish a marble video: burn in the karaoke lyrics (.ass, Nunito Heavy) and a
hook line at the top for the first seconds.

    python3 marble/finish_video.py IN.mp4 LYRICS.ass OUT.mp4 ["hook text"]
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

src, ass, out = sys.argv[1:4]
hook = sys.argv[4] if len(sys.argv) > 4 else "will it make it home?"
fonts = Path(__file__).parent / "fonts"
W, H = 1080, 1920

with tempfile.TemporaryDirectory() as tmp:
    png = Path(tmp) / "hook.png"
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    font = ImageFont.truetype(str(fonts / "Nunito-Heavy.ttf"), 58)
    d = ImageDraw.Draw(img)
    x = (W - d.textlength(hook, font=font)) / 2
    y = 120
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((x, y + 4), hook, font=font, fill=(20, 16, 50, 160))
    img = Image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(6)), img)
    ImageDraw.Draw(img).text((x, y), hook, font=font, fill=(255, 246, 232, 255))
    img.save(png)
    # libass needs the .ass path and fonts dir escaped for the filter graph
    esc = lambda p: str(p).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    vf = (f"[0:v]ass='{esc(ass)}':fontsdir='{esc(fonts)}'[v];"
          f"[1]format=rgba,fade=t=out:st=3.0:d=0.6:alpha=1[t];[v][t]overlay=0:0:enable='lt(t,3.7)'")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-i", str(png), "-filter_complex", vf,
                    "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-pix_fmt", "yuv420p",
                    "-maxrate", "18M", "-bufsize", "9M", "-c:a", "aac", "-b:a", "256k", out], check=True)
print("wrote", out)
