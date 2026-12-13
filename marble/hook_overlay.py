"""Add a hook line to a finished marble video (no re-render) and make a cover frame.

    python3 marble/hook_overlay.py IN.mp4 OUT.mp4 "line one|line two" [cover_frame] [seconds]

- Text: Nunito Heavy, warm white with a soft dark shadow (same look as
  finish_video.py), thin dark edge, centred, shown for the first `seconds` (default 3.0) then
  faded out over 0.5 s. Video is re-encoded once at crf 16; audio is copied.
- Placement: top of the text at 17% of the height. That clears Instagram's
  Reels header (top ~12%) and stays inside the 4:5 grid crop (which cuts
  ~15% off the top), so the same text works on the cover thumbnail.
- If cover_frame (a frame index of IN) is given, also writes OUT minus .mp4
  plus "_cover.jpg": that frame with the hook burned in, for the Reel cover.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

src, out, text = sys.argv[1:4]
cover_frame = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4] != "-" else None
seconds = float(sys.argv[5]) if len(sys.argv) > 5 else 3.0
lines = text.split("|")

W, H = (int(v) for v in subprocess.run(
    ["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
     "-of", "csv=p=0", src], capture_output=True, text=True, check=True).stdout.strip().split(","))
font = ImageFont.truetype(str(Path(__file__).parent / "fonts" / "Nunito-Heavy.ttf"), round(W * 0.058))


def hook_layer() -> Image.Image:
    """Transparent full-frame RGBA with the centred, shadowed hook lines."""
    line_h = round(font.size * 1.22)
    y0 = round(H * 0.17)
    text_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td, sd = ImageDraw.Draw(text_img), ImageDraw.Draw(shadow)
    for i, line in enumerate(lines):
        x = (W - td.textlength(line, font=font)) / 2
        y = y0 + i * line_h
        sd.text((x, y + font.size * 0.05), line, font=font, fill=(10, 6, 3, 230))
        # thin dark edge keeps the letters readable where an instrument passes behind them
        td.text((x, y), line, font=font, fill=(255, 247, 234, 255),
                stroke_width=max(2, round(font.size * 0.035)), stroke_fill=(24, 14, 6, 200))
    soft = shadow.filter(ImageFilter.GaussianBlur(font.size * 0.18))
    return Image.alpha_composite(Image.alpha_composite(soft, soft), text_img)


with tempfile.TemporaryDirectory() as tmp:
    png = Path(tmp) / "hook.png"
    layer = hook_layer()
    layer.save(png)
    fade_start = max(seconds - 0.5, 0)
    vf = (f"[1]format=rgba,fade=t=out:st={fade_start}:d=0.5:alpha=1[t];"
          f"[0:v][t]overlay=0:0:shortest=1:enable='lt(t,{seconds})',format=yuv420p")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-loop", "1", "-i", str(png),
                    "-filter_complex", vf, "-c:v", "libx264", "-preset", "slow", "-crf", "16",
                    "-profile:v", "high", "-c:a", "copy", "-movflags", "+faststart", out],
                   check=True)
    print("wrote", out)

    if cover_frame is not None:
        frame_png = Path(tmp) / "frame.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf",
                        f"select=eq(n\\,{cover_frame})", "-frames:v", "1", str(frame_png)], check=True)
        cover = Image.alpha_composite(Image.open(frame_png).convert("RGBA"), layer).convert("RGB")
        cover_path = str(Path(out).with_suffix("")) + "_cover.jpg"
        cover.save(cover_path, quality=95)
        print("wrote", cover_path)
