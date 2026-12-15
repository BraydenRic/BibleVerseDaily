"""Static Fraunces for Blender: one weight, overlaps merged (Blender leaves holes where contours overlap: the 5).

    <venv with fonttools + skia-pathops>/bin/python make_font.py <out.ttf>
"""
import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import removeOverlaps
from fontTools.varLib import instancer

src = Path(__file__).resolve().parents[3] / "softspots/assets/fonts/Fraunces-Variable.ttf"
f = instancer.instantiateVariableFont(TTFont(src), {"opsz": 72, "wght": 800, "SOFT": 100, "WONK": 0})
removeOverlaps(f, [f.getBestCmap()[ord(c)] for c in "0123456789%"], ignoreErrors=True)
f.save(sys.argv[1])
