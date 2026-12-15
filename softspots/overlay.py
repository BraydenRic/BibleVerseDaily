"""The text in a Reel: the question, the scene numbers, and an optional short label per scene.

Each is drawn once as a transparent full-frame layer, then laid over every
frame of its scene. White text with a soft dark shadow reads on any scene,
from a dark cabin to bright snow, without a box that would cover the view.
"""

from __future__ import annotations

from itertools import combinations
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .frames import HEIGHT, SCALE, WIDTH

# Fraunces with its "soft" axis (SIL Open Font License), since 2026-12-14 (user: "maybe have a
# better font"): a warm storybook serif that suits the dreamy scenes and still reads over
# clouds. Compared on real frames with Inter (used until then), Instrument Serif (too thin),
# DM Serif, Nunito, Fredoka (childish), Outfit and Bricolage Grotesque.
FONT_PATH = Path(__file__).resolve().parent / "assets" / "fonts" / "Fraunces-Variable.ttf"
# In the file's axis order: optical size, weight, softness, wonky (off: plainer letters).
FONT_AXES = (72, 650, 100, 0)

# The question: large, centered a little above the middle, where the eye lands
# first and clear of Instagram's caption and buttons at the bottom.
QUESTION_FONT_SIZE = round(92 * SCALE)
# The instruction under it ("pick one thing to bring"), since 2026-12-14: a headline alone
# ("snowed in with your best friend") didn't say what to do.
INSTRUCTION_FONT_SIZE = round(66 * SCALE)
INSTRUCTION_GAP = round(46 * SCALE)
QUESTION_MAX_WIDTH = round(880 * SCALE)
QUESTION_CENTER_Y = round(HEIGHT * 0.40)
QUESTION_LINE_HEIGHT = 1.22
# Dims the opening screen slightly so the question is the clear focus.
QUESTION_SCRIM_ALPHA = 60

# The number: small and quiet, so the place is the star, but still easy to
# find near the top. Instagram's own header sits above about y=200.
NUMBER_FONT_SIZE = round(84 * SCALE)
NUMBER_TOP_Y = round(225 * SCALE)

# The label (2026-12-14, user: "the text on the screen could pop up, like hot air balloon, flamingo
# raft … describe what it is, to make it more clear"): a short name under the number, for Reels
# where the picture alone could be unclear (items, superpowers, jobs).
LABEL_FONT_SIZE = round(74 * SCALE)
LABEL_GAP = round(16 * SCALE)
LABEL_MAX_WIDTH = round(960 * SCALE)
# Labelled scenes get a soft dark fade from the top edge, so white text stays crisp on clouds.
LABEL_FADE_ALPHA = 42   # 105 turned pink skies grey and stormy
LABEL_FADE_HEIGHT = round(640 * SCALE)

# (blur radius, opacity, downward offset): a wide soft glow that lifts the text
# off bright backgrounds, plus a tight shadow that keeps the edges crisp.
_SHADOWS = ((16 * SCALE, 0.55, 4 * SCALE), (3 * SCALE, 0.40, 2 * SCALE))

# Wider and darker, for the small text in the sky: numbers and labels often sit on bright
# clouds, snow or pale pink, and the comments depend on the numbers (2026-12-14).
_LABEL_SHADOWS = ((22 * SCALE, 0.80, 3 * SCALE), (4 * SCALE, 0.60, 2 * SCALE))


# A code point no font covers, so drawing it shows the font's "missing" box.
_MISSING_PROBE = "\U0010FFFD"


def _font(size: int) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(str(FONT_PATH), size)
    # One variable font file holds every weight; pick the one we use.
    font.set_variation_by_axes(list(FONT_AXES))
    return font


def _glyph_pixels(char: str, font: ImageFont.FreeTypeFont) -> bytes:
    canvas = font.size * 2
    image = Image.new("L", (canvas, canvas), 0)
    ImageDraw.Draw(image).text((canvas // 4, canvas // 4), char, font=font, fill=255)
    return image.tobytes()


def characters_the_font_cant_draw(text: str, font: ImageFont.FreeTypeFont) -> list[str]:
    """Characters that would show as empty boxes, emoji above all.

    Found by comparing each one with the font's own missing-character box,
    so it stays right for any font instead of guessing from Unicode ranges.
    """
    missing_box = _glyph_pixels(_MISSING_PROBE, font)
    return [char for char in dict.fromkeys(text)
            if not char.isspace() and _glyph_pixels(char, font) == missing_box]


def wrap_lines(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    """Break text into as few lines as fit max_width, with the lines as even as possible.

    Filling each line before starting the next can leave one word alone on the
    last line ("where are you shitting the / hardest?"), which looks broken.
    So: find how many lines are needed, then pick the breaks that make the
    widest line as narrow as possible.
    """
    measure = ImageDraw.Draw(Image.new("L", (1, 1)))
    words = text.split()
    if not words:
        return []

    def width(start: int, end: int) -> float:
        return measure.textlength(" ".join(words[start:end]), font=font)

    # How many lines filling greedily takes: the fewest possible.
    line_count, current = 1, ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and measure.textlength(candidate, font=font) > max_width:
            line_count, current = line_count + 1, word
        else:
            current = candidate
    if line_count == 1:
        return [" ".join(words)]

    # Questions are a handful of words, so trying every set of breaks is quick.
    best: tuple[float, tuple[int, ...]] | None = None
    for breaks in combinations(range(1, len(words)), line_count - 1):
        edges = (0, *breaks, len(words))
        widest = max(width(start, end) for start, end in zip(edges, edges[1:]))
        if widest <= max_width and (best is None or widest < best[0]):
            best = (widest, edges)
    if best is None:
        # A single word wider than the screen: fall back to one word per line.
        return words
    edges = best[1]
    return [" ".join(words[start:end]) for start, end in zip(edges, edges[1:])]


def _text_layer(lines: list[str], font: ImageFont.FreeTypeFont, top: float,
                line_height: float, scrim_alpha: int = 0, shadows=_SHADOWS) -> Image.Image:
    def text_mask(dy: float) -> Image.Image:
        mask = Image.new("L", (WIDTH, HEIGHT), 0)
        draw = ImageDraw.Draw(mask)
        for index, line in enumerate(lines):
            # Anchor "ma": x is the middle of the line, y its ascender, so
            # every line centers exactly and lines stack evenly.
            draw.text((WIDTH / 2, top + index * line_height + dy), line,
                      font=font, fill=255, anchor="ma")
        return mask

    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, scrim_alpha))
    for radius, opacity, dy in shadows:
        shadow_alpha = text_mask(dy).filter(ImageFilter.GaussianBlur(radius))
        shadow_alpha = shadow_alpha.point(lambda value: round(value * opacity))
        shadow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        shadow.putalpha(shadow_alpha)
        layer.alpha_composite(shadow)

    text = Image.new("RGBA", (WIDTH, HEIGHT), (255, 255, 255, 0))
    text.putalpha(text_mask(0))
    layer.alpha_composite(text)
    return layer


def _top_fade() -> Image.Image:
    column = Image.new("L", (1, HEIGHT), 0)
    for y in range(LABEL_FADE_HEIGHT):
        # Full strength behind the text, then easing out so no edge shows.
        t = max(0.0, y / LABEL_FADE_HEIGHT - 0.45) / 0.55
        column.putpixel((0, y), round(LABEL_FADE_ALPHA * (1 - t * t * (3 - 2 * t))))
    fade = Image.new("RGBA", (WIDTH, HEIGHT), (8, 14, 34, 0))
    fade.putalpha(column.resize((WIDTH, HEIGHT)))
    return fade


def question_layer(question: str, instruction: str | None = None) -> Image.Image:
    question = question.strip()
    if not question:
        raise ValueError("the question can't be empty")
    font = _font(QUESTION_FONT_SIZE)
    # Refuse rather than drop them: the question is the hook, and a silently
    # changed hook is worse than a build that asks for a fix.
    unsupported = characters_the_font_cant_draw(question + (instruction or ""), font)
    if unsupported:
        raise ValueError(f"the opening screen can't show {' '.join(unsupported)}; "
                         f"take it out of the question and put it in the caption instead")
    lines = wrap_lines(question, font, QUESTION_MAX_WIDTH)
    line_height = QUESTION_FONT_SIZE * QUESTION_LINE_HEIGHT
    top = QUESTION_CENTER_Y - line_height * len(lines) / 2
    layer = _text_layer(lines, font, top, line_height, scrim_alpha=QUESTION_SCRIM_ALPHA)
    if instruction:
        small = _font(INSTRUCTION_FONT_SIZE)
        layer.alpha_composite(_text_layer(
            wrap_lines(instruction, small, QUESTION_MAX_WIDTH), small,
            top + line_height * len(lines) + INSTRUCTION_GAP, INSTRUCTION_FONT_SIZE * QUESTION_LINE_HEIGHT,
            shadows=_LABEL_SHADOWS))
    return layer


def number_layer(number: int, label: str | None = None) -> Image.Image:
    layer = _top_fade() if label and label.strip() else Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    layer.alpha_composite(_text_layer([str(number)], _font(NUMBER_FONT_SIZE), NUMBER_TOP_Y, NUMBER_FONT_SIZE,
                                      shadows=_LABEL_SHADOWS))
    if label and label.strip():
        font = _font(LABEL_FONT_SIZE)
        unsupported = characters_the_font_cant_draw(label, font)
        if unsupported:
            raise ValueError(f"the label can't show {' '.join(unsupported)}; use plain text")
        lines = wrap_lines(label.strip(), font, LABEL_MAX_WIDTH)
        top = NUMBER_TOP_Y + NUMBER_FONT_SIZE + LABEL_GAP
        layer.alpha_composite(_text_layer(lines, font, top, LABEL_FONT_SIZE * 1.2, shadows=_LABEL_SHADOWS))
    return layer
