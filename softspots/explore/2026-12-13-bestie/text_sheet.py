"""Every opening and labelled scene of the 8 Reels as stills: check all the text before building.

    PYTHONPATH=. python softspots/explore/2026-12-13-bestie/text_sheet.py <out.png> [REELS]
"""
import sys
from pathlib import Path

from PIL import Image

from softspots.frames import video_frames
from softspots.overlay import number_layer, question_layer
from softspots.scenes import find_scenes

REELS = Path(__file__).resolve().parent / "reels"
keys = sys.argv[2] if len(sys.argv) > 2 else "BEHFDIGC"
W, H = 270, 480
sheet = Image.new("RGB", (7 * W, len(keys) * H))
for row, key in enumerate(keys):
    s = find_scenes(REELS / key)
    layers = [question_layer(s.question, s.instruction)] + [number_layer(i, l) for i, l in enumerate(s.labels, 1)]
    for column, (clip, layer) in enumerate(zip([s.cover, *s.scenes], layers)):
        frame = next(video_frames(clip.path, 1)).convert("RGBA")
        frame.alpha_composite(layer)
        sheet.paste(frame.convert("RGB").resize((W, H), Image.Resampling.LANCZOS), (column * W, row * H))
sheet.save(sys.argv[1])
