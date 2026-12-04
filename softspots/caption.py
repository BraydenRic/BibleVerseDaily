"""The caption under each Reel.

A folder's caption.txt is used as is. Otherwise the caption is the question
plus the call to comment and a few hashtags, which is the shape the viral
versions use. Emoji are fine here (unlike on screen, where the font can't draw
them).
"""

from __future__ import annotations

import re
import sys

# Same as the TikTok caption, on one line (the user's format, 2026-12-04). The
# question is already on screen, so the caption doesn't repeat it.
DEFAULT_CALL_TO_ACTION = "comment your number 👇"
DEFAULT_HASHTAGS = "#aesthetic #vibes #cozy"

# Instagram's hard limits (Meta's media reference).
MAX_CAPTION_CHARACTERS = 2200
MAX_HASHTAGS = 30
# Past a handful, hashtags read as spam and don't help reach.
RECOMMENDED_HASHTAGS = 5


class CaptionError(ValueError):
    """The caption breaks one of Instagram's limits."""


def build_caption(question: str, caption_file_text: str | None = None) -> str:
    if caption_file_text is not None:
        caption = caption_file_text.strip()
    else:
        caption = f"{DEFAULT_CALL_TO_ACTION} {DEFAULT_HASHTAGS}"
    check_caption(caption)
    return caption


def check_caption(caption: str) -> None:
    if not caption:
        raise CaptionError("the caption is empty")
    if len(caption) > MAX_CAPTION_CHARACTERS:
        raise CaptionError(f"the caption is {len(caption)} characters; Instagram allows {MAX_CAPTION_CHARACTERS}")
    hashtags = re.findall(r"(?<!\w)#\w+", caption)
    if len(hashtags) > MAX_HASHTAGS:
        raise CaptionError(f"the caption has {len(hashtags)} hashtags; Instagram allows {MAX_HASHTAGS}")
    if len(hashtags) > RECOMMENDED_HASHTAGS:
        print(f"warning: {len(hashtags)} hashtags; {RECOMMENDED_HASHTAGS} or fewer reads better", file=sys.stderr)
