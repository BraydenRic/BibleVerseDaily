"""TikTok Studio batch for one finished Soft Spots Reel, using reelpost's script (AI label, guards).

    PYTHONPATH=. python softspots/explore/2026-12-13-bestie/tiktok_batch.py serve
    PYTHONPATH=. python softspots/explore/2026-12-13-bestie/tiktok_batch.py 17a-best-friend-snowed-in 2026-12-15T12
"""
import sys
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from reelpost import tiktok_studio

account = SimpleNamespace(name="softspots", reels_folder=Path("softspots/scenes").resolve(), ai_generated=True)
if sys.argv[1] == "serve":
    tiktok_studio.serve(account)
else:
    reel = SimpleNamespace(folder=account.reels_folder / sys.argv[1])
    reel.video, reel.caption = reel.folder / "reel.mp4", (reel.folder / "caption.txt").read_text()
    tiktok_studio.load_reel = lambda *_: reel
    print(tiktok_studio.commands(account, sys.argv[1], datetime.strptime(sys.argv[2], "%Y-%m-%dT%H")))
