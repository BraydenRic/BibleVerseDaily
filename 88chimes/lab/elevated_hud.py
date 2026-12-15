"""Apple / Linear / Stripe-grade minimalist HUD & Typography Compositor for @88chimes Elevated 2.5D.

Renders razor-clean floating typography (borderless hooks, compact tabular-numeral stats, and
restraint-first climax accents) strictly inside universal TikTok + IG Reels + YouTube Shorts
safe zones (X: 210..870 px centered <= 660 px wide, Y: 252..435 px top & Y ~ 1465 px bottom on
1080x1920) and streams straight into FFmpeg in ~5 seconds — ZERO boxed clutter, ZERO hazy bloom!
"""
from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Callable, Optional

from PIL import Image, ImageDraw, ImageFont

FONT_PATH = Path("/home/lm1/BibleVerseDaily/softspots/assets/fonts/Inter-Variable.ttf")
if not FONT_PATH.exists():
    FONT_PATH = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")


@lru_cache(maxsize=64)
def load_inter(size: int, weight: int = 600) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(str(FONT_PATH), size=int(size))
    try:
        # Inter-Variable.ttf exposes weight axis 'wght'
        axes = font.get_variation_axes()
        if axes:
            vals = []
            for ax in axes:
                tag = ax.get("name", b"").decode("utf-8", "ignore").lower()
                if "weight" in tag:
                    vals.append(max(ax["minimum"], min(ax["maximum"], weight)))
                else:
                    vals.append(ax["default"])
            font.set_variation_by_axes(vals)
    except Exception:
        pass
    return font


@dataclass
class HudPalette:
    hook_rgba: tuple[int, int, int, int]
    counter_rgba: tuple[int, int, int, int]
    label_rgba: tuple[int, int, int, int]
    pill_bg: tuple[int, int, int, int]
    pill_border: tuple[int, int, int, int]
    bar_track: tuple[int, int, int, int]
    bar_fill: tuple[int, int, int, int]
    shadow_rgba: tuple[int, int, int, int]
    sep_rgba: tuple[int, int, int, int]


HUD_PALETTES: dict[str, HudPalette] = {
    "obsidian_gold": HudPalette(
        hook_rgba=(245, 242, 235, 242),
        counter_rgba=(244, 206, 122, 255),
        label_rgba=(232, 224, 208, 148),
        pill_bg=(14, 17, 24, 155),
        pill_border=(242, 203, 120, 68),
        bar_track=(255, 255, 255, 26),
        bar_fill=(244, 198, 102, 245),
        shadow_rgba=(0, 0, 0, 118),
        sep_rgba=(232, 224, 208, 118),
    ),
    "travertine_studio": HudPalette(
        hook_rgba=(27, 30, 35, 244),
        counter_rgba=(24, 27, 33, 255),
        label_rgba=(55, 58, 64, 152),
        pill_bg=(255, 252, 247, 195),
        pill_border=(27, 30, 35, 36),
        bar_track=(27, 30, 35, 28),
        bar_fill=(217, 99, 74, 245),
        shadow_rgba=(245, 240, 232, 115),
        sep_rgba=(55, 58, 64, 108),
    ),
    "midnight_jewel": HudPalette(
        hook_rgba=(242, 246, 252, 242),
        counter_rgba=(102, 230, 250, 255),
        label_rgba=(198, 214, 240, 152),
        pill_bg=(9, 14, 28, 165),
        pill_border=(102, 220, 255, 68),
        bar_track=(255, 255, 255, 26),
        bar_fill=(54, 214, 234, 248),
        shadow_rgba=(0, 0, 0, 122),
        sep_rgba=(198, 214, 240, 118),
    ),
}


def _digit_advance(draw: ImageDraw.ImageDraw, font: ImageFont.FreeTypeFont) -> float:
    """Measure uniform fixed-width advance for digits '0'-'9' so counters never horizontally jitter."""
    return max(draw.textlength(d, font=font) for d in "0123456789") * 1.03


def _split_tabular_tokens(text: str) -> list[tuple[str, bool]]:
    """Split text into individual digit tokens (is_digit=True) and natural-kerning runs (is_digit=False)."""
    tokens: list[tuple[str, bool]] = []
    buf: list[str] = []
    for ch in text:
        if ch.isdigit():
            if buf:
                tokens.append(("".join(buf), False))
                buf = []
            tokens.append((ch, True))
        else:
            buf.append(ch)
    if buf:
        tokens.append(("".join(buf), False))
    return tokens


def _measure_tabular_spans(
    draw: ImageDraw.ImageDraw,
    spans: list[tuple[str, tuple[int, int, int, int]]],
    font: ImageFont.FreeTypeFont,
) -> tuple[float, float, list[tuple[str, bool, float, tuple[int, int, int, int]]]]:
    """Measure total width and per-token advances for rich colored tabular spans."""
    d_adv = _digit_advance(draw, font)
    items: list[tuple[str, bool, float, tuple[int, int, int, int]]] = []
    total_w = 0.0
    for txt, col in spans:
        for tok, is_dig in _split_tabular_tokens(txt):
            w = d_adv if is_dig else float(draw.textlength(tok, font=font))
            items.append((tok, is_dig, w, col))
            total_w += w
    return total_w, d_adv, items


def _draw_shadowed(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    shadow: tuple[int, int, int, int],
    shadow_dy: float = 2.0,
) -> None:
    if shadow[3] > 0:
        draw.text((x, y + shadow_dy), text, font=font, fill=shadow)
    draw.text((x, y), text, font=font, fill=fill)


def draw_rich_tabular_centered(
    draw: ImageDraw.ImageDraw,
    cx: int,
    y: int,
    spans: list[tuple[str, tuple[int, int, int, int]]],
    font: ImageFont.FreeTypeFont,
    shadow: tuple[int, int, int, int] = (0, 0, 0, 0),
    shadow_dy: float = 2.0,
) -> tuple[int, int]:
    """Draw multi-colored single-line text with fixed-width tabular digits and natural letter kerning."""
    total_w, d_adv, items = _measure_tabular_spans(draw, spans, font)
    x = cx - total_w * 0.5
    for tok, is_dig, w, col in items:
        if is_dig:
            bb = draw.textbbox((0, 0), tok, font=font)
            cw = bb[2] - bb[0]
            tx = x + (d_adv - cw) * 0.5 - bb[0]
            _draw_shadowed(draw, tx, y, tok, font, col, shadow, shadow_dy=shadow_dy)
        else:
            _draw_shadowed(draw, x, y, tok, font, col, shadow, shadow_dy=shadow_dy)
        x += w
    full_txt = "".join(t for t, _ in spans)
    bb_full = draw.textbbox((0, 0), full_txt, font=font) if full_txt else (0, 0, 0, 0)
    return int(round(total_w)), int(round(bb_full[3] - bb_full[1]))


def draw_tracked_centered(
    draw: ImageDraw.ImageDraw,
    cx: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    tracking: float = 2.5,
    shadow: tuple[int, int, int, int] = (0, 0, 0, 0),
    shadow_dy: float = 1.5,
) -> tuple[int, int]:
    """Draw ultra-clean tracked uppercase micro-labels / accents with exact optical spacing."""
    if not text:
        return 0, 0
    advs = [float(draw.textlength(ch, font=font)) for ch in text]
    total_w = sum(advs) + tracking * max(0, len(text) - 1)
    x = cx - total_w * 0.5
    for i, (ch, adv) in enumerate(zip(text, advs)):
        if ch != " ":
            _draw_shadowed(draw, x, y, ch, font, fill, shadow, shadow_dy=shadow_dy)
        x += adv + (tracking if i < len(text) - 1 else 0.0)
    bb = draw.textbbox((0, 0), text, font=font)
    return int(round(total_w)), int(round(bb[3] - bb[1]))


def draw_text_centered(
    draw: ImageDraw.ImageDraw,
    cx: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    shadow: tuple[int, int, int, int] = (0, 0, 0, 0),
    tabular: bool = False,
) -> tuple[int, int]:
    """Draw razor-clean text with optional fixed-width tabular numerals (zero horizontal jitter!)."""
    if tabular:
        return draw_rich_tabular_centered(draw, cx, y, [(text, fill)], font, shadow=shadow)

    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = cx - tw // 2 - bb[0]
    _draw_shadowed(draw, tx, y, text, font, fill, shadow, shadow_dy=2.0)
    return tw, th


def _fit_font_width(
    draw: ImageDraw.ImageDraw,
    text: str,
    base_size: float,
    weight: int,
    max_width: float,
    tracking: float = 0.0,
    min_size: float = 18.0,
) -> ImageFont.FreeTypeFont:
    """Return Inter font scaled down gracefully only if text exceeds `max_width`."""
    sz = base_size
    while sz > min_size:
        f = load_inter(int(round(sz)), weight=weight)
        if tracking > 0.0 and len(text) > 1:
            tw = sum(float(draw.textlength(c, font=f)) for c in text) + tracking * (len(text) - 1)
        else:
            tw = float(draw.textlength(text, font=f))
        if tw <= max_width:
            return f
        sz -= 2.0
    return load_inter(int(round(min_size)), weight=weight)


def _format_duel_minimal_card(card: dict, pal: HudPalette) -> tuple[str, str, tuple[int, int, int, int]]:
    """Extract compact (name, value, rgba) from a duel_cards entry for zero-bloat inline readout."""
    raw_name = str(card.get("minimal_name", card.get("name", ""))).strip()
    # Simplify legacy names like "RED: GROW" -> "RED", "BLUE: SHRINK" -> "BLUE"
    if ":" in raw_name:
        raw_name = raw_name.split(":", 1)[0].strip()
    raw_val = str(card.get("minimal_val", card.get("hp_text", ""))).strip()
    # Strip redundant " HP" suffix if caller passed legacy "12 HP"
    if raw_val.upper().endswith(" HP"):
        raw_val = raw_val[:-3].strip()
    rgb = tuple(card.get("rgb", pal.counter_rgba[:3]))
    return raw_name.upper(), raw_val, (int(rgb[0]), int(rgb[1]), int(rgb[2]), 255)


def _overlay_minimal_hud(
    img: Image.Image,
    theme_name: str,
    hook_text: str,
    counter_text: str,
    label_text: str,
    hook_alpha: float,
    banner_text: str,
    banner_rgb: Optional[tuple[int, int, int]],
    banner_alpha: float,
    duel_cards: Optional[tuple[dict, dict]],
    footer_text: str,
    footer_alpha: float,
) -> Image.Image:
    """Zero-bloat ultra-minimal floating typography HUD strictly inside 1080x1920 safe zones.

    ZERO boxes, ZERO borders, ZERO progress bars, ZERO chips:
      - Opening hook (Y ~ 286..330, fades out by ~4.0-4.5s)
      - Single compact floating tabular stat line (Y ~ 378, micro-label 16px at Y ~ 356)
      - At most ONE crisp borderless climax accent (Inter Bold 28px) in vacated hook slot (Y ~ 306)
        or subtly below the arena (Y ~ 1465).
    """
    w, h = img.size
    sc = w / 1080.0
    pal = HUD_PALETTES[theme_name]
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    cx = w // 2
    max_w = 656.0 * sc
    is_light = (theme_name == "travertine_studio")
    sh_dy = (1.2 if is_light else 2.0) * sc

    hook_vis = bool(hook_text) and hook_alpha > 0.02
    ban_vis = bool(banner_text) and banner_alpha > 0.02
    ft_vis = bool(footer_text) and footer_alpha > 0.02

    # Anti-duplication rule: never render BOTH a top climax accent AND a bottom footer simultaneously.
    if ft_vis and ban_vis:
        ban_vis = False

    # 1) Opening Hook Text (Inter SemiBold 42px 1-line / 38px 2-line, borderless, centered <= 656px)
    if hook_vis:
        a = max(0.0, min(1.0, float(hook_alpha)))
        lines = [ln for ln in hook_text.split("\n") if ln.strip()]
        base_sz = (38.0 if len(lines) > 1 else 42.0) * sc
        h_col = (*pal.hook_rgba[:3], int(round(pal.hook_rgba[3] * a)))
        s_col = (*pal.shadow_rgba[:3], int(round(pal.shadow_rgba[3] * a)))
        base_y = int(round((252 if len(lines) > 1 else 284) * sc))
        step_y = int(round(44 * sc))
        # Use uniform font size across all lines of a multi-line hook
        longest = max(lines, key=len) if lines else ""
        f_hook = _fit_font_width(draw, longest, base_sz, weight=600, max_width=max_w, min_size=26.0 * sc)
        for idx, line in enumerate(lines):
            bb = draw.textbbox((0, 0), line, font=f_hook)
            tw = bb[2] - bb[0]
            tx = cx - tw * 0.5 - bb[0]
            _draw_shadowed(draw, tx, base_y + idx * step_y, line, f_hook, h_col, s_col, shadow_dy=sh_dy)

    # 2) Single Compact Floating Tabular Stat Line (ZERO box, ZERO border, ZERO bar!)
    #    Micro-label (16px uppercase, subtle tracking) at Y ~ 360, Stat (48px Bold) at Y ~ 382.
    lbl_y = int(round(360 * sc))
    stat_y = int(round((382 if label_text else 372) * sc))

    if label_text:
        f_lbl = load_inter(int(round(16 * sc)), weight=600)
        lbl_sh = (*pal.shadow_rgba[:3], int(round(pal.shadow_rgba[3] * 0.65)))
        draw_tracked_centered(
            draw, cx, lbl_y, label_text.upper(), f_lbl, pal.label_rgba,
            tracking=2.8 * sc, shadow=lbl_sh, shadow_dy=sh_dy * 0.75,
        )

    if duel_cards is not None:
        left_c, right_c = duel_cards
        l_name, l_val, l_col = _format_duel_minimal_card(left_c, pal)
        r_name, r_val, r_col = _format_duel_minimal_card(right_c, pal)
        sep_str = "  ·  "
        left_str = f"{l_name} {l_val}".strip()
        right_str = f"{r_name} {r_val}".strip()
        full_str = f"{left_str}{sep_str}{right_str}"
        f_stat = _fit_font_width(draw, full_str, 44.0 * sc, weight=700, max_width=max_w, min_size=28.0 * sc)
        spans = [
            (left_str, l_col),
            (sep_str, pal.sep_rgba),
            (right_str, r_col),
        ]
        draw_rich_tabular_centered(draw, cx, stat_y, spans, f_stat, shadow=pal.shadow_rgba, shadow_dy=sh_dy)
    elif counter_text:
        f_cnt = _fit_font_width(draw, counter_text, 48.0 * sc, weight=700, max_width=max_w, min_size=30.0 * sc)
        draw_rich_tabular_centered(
            draw, cx, stat_y, [(counter_text, pal.counter_rgba)], f_cnt,
            shadow=pal.shadow_rgba, shadow_dy=sh_dy,
        )

    # 3) Single Crisp Borderless Climax Accent (Inter Bold 28px, NO rectangle box!)
    if ban_vis:
        a = max(0.0, min(1.0, float(banner_alpha)))
        col_rgb = banner_rgb if banner_rgb is not None else pal.counter_rgba[:3]
        col = (int(col_rgb[0]), int(col_rgb[1]), int(col_rgb[2]), int(round(252 * a)))
        s_col = (*pal.shadow_rgba[:3], int(round(pal.shadow_rgba[3] * a)))
        track = 1.8 * sc
        f_ban = _fit_font_width(draw, banner_text, 28.0 * sc, weight=700, max_width=max_w, tracking=track, min_size=20.0 * sc)
        # Place cleanly in the vacated hook slot once the opening hook has faded out!
        ban_y = int(round((446 if hook_vis else 298) * sc))
        draw_tracked_centered(draw, cx, ban_y, banner_text, f_ban, col, tracking=track, shadow=s_col, shadow_dy=sh_dy)

    if ft_vis:
        a = max(0.0, min(1.0, float(footer_alpha)))
        col_rgb = banner_rgb if banner_rgb is not None else pal.counter_rgba[:3]
        col = (int(col_rgb[0]), int(col_rgb[1]), int(col_rgb[2]), int(round(252 * a)))
        s_col = (*pal.shadow_rgba[:3], int(round(pal.shadow_rgba[3] * a)))
        track = 2.2 * sc
        f_ft = _fit_font_width(draw, footer_text, 28.0 * sc, weight=700, max_width=max_w, tracking=track, min_size=20.0 * sc)
        ft_y = int(round(1472 * sc))
        draw_tracked_centered(draw, cx, ft_y, footer_text, f_ft, col, tracking=track, shadow=s_col, shadow_dy=sh_dy)

    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def overlay_clean_hud(
    img: Image.Image,
    theme_name: str = "obsidian_gold",
    hook_text: str = "",
    counter_text: str = "",
    label_text: str = "",
    progress: Optional[float] = None,
    hook_alpha: float = 1.0,
    banner_text: str = "",
    banner_rgb: Optional[tuple[int, int, int]] = None,
    banner_alpha: float = 1.0,
    segments: Optional[list[tuple[float, tuple[int, int, int]]]] = None,
    chips: Optional[list[tuple[str, tuple[int, int, int], bool]]] = None,
    duel_cards: Optional[tuple[dict, dict]] = None,
    footer_text: str = "",
    footer_alpha: float = 1.0,
    minimal: bool = True,
) -> Image.Image:
    """Composite Apple/Linear-grade HUD strictly inside universal 1080x1920 safe zone.

    When `minimal=True` (default):
      - Zero-bloat floating typography: NO pills, NO borders, NO progress bars, NO chips!
      - Opening hook (Inter SemiBold 42px) fades out after opening 3.5-4.5s.
      - Single compact floating tabular stat line (Inter Bold 48px + 16px uppercase micro-label).
      - At most ONE crisp borderless climax accent (Inter Bold 28px) in vacated hook slot or Y ~ 1465px.

    When `minimal=False`:
      - Preserves legacy boxed telemetry pills, bars, chips, and dual fighter cards for backward compat.
    """
    if minimal:
        return _overlay_minimal_hud(
            img=img,
            theme_name=theme_name,
            hook_text=hook_text,
            counter_text=counter_text,
            label_text=label_text,
            hook_alpha=hook_alpha,
            banner_text=banner_text,
            banner_rgb=banner_rgb,
            banner_alpha=banner_alpha,
            duel_cards=duel_cards,
            footer_text=footer_text,
            footer_alpha=footer_alpha,
        )

    w, h = img.size
    sc = w / 1080.0
    pal = HUD_PALETTES[theme_name]
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    cx = w // 2

    # 1) Opening Hook Text (Y ~ 282px on 1080x1920; supports 1 or 2 short lines via '\n')
    if hook_text and hook_alpha > 0.02:
        lines = hook_text.split("\n")
        f_hook = load_inter(int(round((40 if len(lines) > 1 else 43) * sc)), weight=600)
        h_col = (*pal.hook_rgba[:3], int(round(pal.hook_rgba[3] * max(0.0, min(1.0, hook_alpha)))))
        s_col = (*pal.shadow_rgba[:3], int(round(pal.shadow_rgba[3] * max(0.0, min(1.0, hook_alpha)))))
        base_y = int(round((256 if len(lines) > 1 else 288) * sc))
        step_y = int(round(46 * sc))
        for idx, line in enumerate(lines):
            draw_text_centered(draw, cx, base_y + idx * step_y, line, f_hook, h_col, s_col, tabular=False)

    # 2A) Optional 1v1 Duel Cards (left vs right sleek translucent fighter pills, total width 640px)
    if duel_cards is not None:
        left_c, right_c = duel_cards
        card_w = int(round(304 * sc))
        card_h = int(round(114 * sc))
        gap = int(round(28 * sc))
        y0 = int(round(362 * sc))
        for side_i, card in enumerate((left_c, right_c)):
            x0 = (cx - gap // 2 - card_w) if side_i == 0 else (cx + gap // 2)
            x1, y1 = x0 + card_w, y0 + card_h
            col = tuple(card.get("rgb", pal.bar_fill[:3]))
            draw.rounded_rectangle(
                (x0, y0, x1, y1),
                radius=int(round(20 * sc)),
                fill=pal.pill_bg,
                outline=(col[0], col[1], col[2], 145),
                width=max(1, int(round(2.0 * sc))),
            )
            f_name = load_inter(int(round(22 * sc)), weight=700)
            f_stat = load_inter(int(round(20 * sc)), weight=600)
            f_hp = load_inter(int(round(28 * sc)), weight=700)
            pad = int(round(16 * sc))
            dot_r = int(round(6 * sc))
            draw.ellipse((x0 + pad, y0 + pad + int(round(5 * sc)), x0 + pad + dot_r * 2, y0 + pad + int(round(5 * sc)) + dot_r * 2), fill=(*col, 255))
            draw.text((x0 + pad + dot_r * 2 + int(round(10 * sc)), y0 + pad), str(card.get("name", "")), font=f_name, fill=pal.hook_rgba)
            hp_txt = str(card.get("hp_text", ""))
            bb = draw.textbbox((0, 0), hp_txt, font=f_hp)
            draw.text((x1 - pad - (bb[2] - bb[0]), y0 + pad - int(round(4 * sc))), hp_txt, font=f_hp, fill=(*col, 255))
            stat_txt = str(card.get("stat_text", ""))
            if stat_txt:
                draw.text((x0 + pad, y0 + int(round(50 * sc))), stat_txt, font=f_stat, fill=pal.label_rgba)
            bx0, bx1 = x0 + pad, x1 - pad
            by0 = y1 - int(round(22 * sc))
            bh = max(6, int(round(9 * sc)))
            draw.rounded_rectangle((bx0, by0, bx1, by0 + bh), radius=bh // 2, fill=pal.bar_track)
            frac = max(0.0, min(1.0, float(card.get("hp_frac", 0.0))))
            fw = int(round((bx1 - bx0) * frac))
            if fw >= bh:
                draw.rounded_rectangle((bx0, by0, bx0 + fw, by0 + bh), radius=bh // 2, fill=(*col, 248))

    # 2B) Standard Compact Translucent Telemetry Pill + Tabular Counter (Y ~ 364..456px)
    elif counter_text or label_text:
        pw, ph = int(round(370 * sc)), int(round(92 * sc))
        px0, py0 = cx - pw // 2, int(round(364 * sc))
        px1, py1 = cx + pw // 2, py0 + ph
        draw.rounded_rectangle(
            (px0, py0, px1, py1),
            radius=int(round(24 * sc)),
            fill=pal.pill_bg,
            outline=pal.pill_border,
            width=max(1, int(round(1.5 * sc))),
        )
        if label_text:
            f_lbl = load_inter(int(round(19 * sc)), weight=500)
            tracked = " ".join(label_text.upper()) if len(label_text) <= 14 else label_text.upper()
            draw_text_centered(draw, cx, py0 + int(round(12 * sc)), tracked, f_lbl, pal.label_rgba)
        if counter_text:
            f_cnt = load_inter(int(round(46 * sc)), weight=700)
            draw_text_centered(
                draw, cx, py0 + int(round(34 * sc)), counter_text, f_cnt,
                pal.counter_rgba, pal.shadow_rgba, tabular=True,
            )

    # 3A) Multi-Color Segmented Territory / Dominance Bar (e.g. 4-Color Turf War, width 620px)
    if segments:
        bw, bh = int(round(620 * sc)), max(10, int(round(14 * sc)))
        bx0, by0 = cx - bw // 2, int(round(468 * sc))
        draw.rounded_rectangle((bx0, by0, bx0 + bw, by0 + bh), radius=bh // 2, fill=pal.bar_track)
        total = sum(max(0.0, float(v)) for v, _ in segments) or 1.0
        cur_x = bx0
        for i, (val, rgb) in enumerate(segments):
            frac = max(0.0, float(val)) / total
            sw = (bx0 + bw - cur_x) if i == len(segments) - 1 else int(round(bw * frac))
            if sw > 1:
                draw.rectangle((cur_x, by0, cur_x + sw, by0 + bh), fill=(*rgb, 248))
                cur_x += sw
        draw.rounded_rectangle((bx0, by0, bx0 + bw, by0 + bh), radius=bh // 2, outline=pal.pill_border, width=max(1, int(round(1.5 * sc))))

    # 3B) Single Hairline Progress Bar (Y ~ 474px)
    elif progress is not None:
        bw, bh = int(round(370 * sc)), max(5, int(round(7 * sc)))
        bx0, by0 = cx - bw // 2, int(round(474 * sc))
        draw.rounded_rectangle((bx0, by0, bx0 + bw, by0 + bh), radius=bh // 2, fill=pal.bar_track)
        p = max(0.0, min(1.0, float(progress)))
        fw = int(round(bw * p))
        if fw >= bh:
            draw.rounded_rectangle((bx0, by0, bx0 + fw, by0 + bh), radius=bh // 2, fill=pal.bar_fill)

    # 4) Optional Compact Color Chip Legend / Alive Roster (Y ~ 494px, max width <= 650px)
    if chips:
        f_ch = load_inter(int(round(19 * sc)), weight=600)
        n = len(chips)
        chip_gap = int(round(10 * sc))
        chip_h = int(round(32 * sc))
        widths = []
        for lbl, _, _ in chips:
            bb = draw.textbbox((0, 0), lbl, font=f_ch)
            widths.append(int(round((bb[2] - bb[0]) + 34 * sc)))
        total_w = sum(widths) + chip_gap * max(0, n - 1)
        cur_x = cx - total_w // 2
        cy0 = int(round((492 if segments else 470) * sc))
        for (lbl, rgb, alive), cw in zip(chips, widths):
            a_bg = 170 if alive else 55
            a_txt = 242 if alive else 85
            a_dot = 255 if alive else 70
            draw.rounded_rectangle(
                (cur_x, cy0, cur_x + cw, cy0 + chip_h),
                radius=chip_h // 2,
                fill=(*pal.pill_bg[:3], a_bg),
                outline=(*rgb, 130 if alive else 45),
                width=max(1, int(round(1.2 * sc))),
            )
            dr = int(round(5 * sc))
            dx = cur_x + int(round(11 * sc))
            dy = cy0 + chip_h // 2 - dr
            draw.ellipse((dx, dy, dx + dr * 2, dy + dr * 2), fill=(*rgb, a_dot))
            draw.text((dx + dr * 2 + int(round(7 * sc)), cy0 + int(round(5 * sc))), lbl, font=f_ch, fill=(*pal.hook_rgba[:3], a_txt))
            cur_x += cw + chip_gap

    # 5) Optional Tension / Near-Miss Banner Pill (Y ~ 496px)
    if banner_text and banner_alpha > 0.02:
        f_ban = load_inter(int(round(24 * sc)), weight=700)
        bb = draw.textbbox((0, 0), banner_text, font=f_ban)
        bw = (bb[2] - bb[0]) + int(round(44 * sc))
        bh = int(round(44 * sc))
        by0 = int(round(492 * sc))
        col = banner_rgb if banner_rgb is not None else pal.counter_rgba[:3]
        a = max(0.0, min(1.0, float(banner_alpha)))
        draw.rounded_rectangle(
            (cx - bw // 2, by0, cx + bw // 2, by0 + bh),
            radius=bh // 2,
            fill=(*pal.pill_bg[:3], int(round(205 * a))),
            outline=(*col, int(round(215 * a))),
            width=max(1, int(round(2.0 * sc))),
        )
        draw_text_centered(draw, cx, by0 + int(round(8 * sc)), banner_text, f_ban, (*col, int(round(255 * a))), tabular=False)

    # 6) Optional Bottom Result Pill (Y ~ 1445px, strictly above TikTok/IG caption block!)
    if footer_text and footer_alpha > 0.02:
        f_ft = load_inter(int(round(28 * sc)), weight=700)
        bb = draw.textbbox((0, 0), footer_text, font=f_ft)
        bw = (bb[2] - bb[0]) + int(round(52 * sc))
        bh = int(round(54 * sc))
        by0 = int(round(1442 * sc))
        a = max(0.0, min(1.0, float(footer_alpha)))
        col = banner_rgb if banner_rgb is not None else pal.counter_rgba[:3]
        draw.rounded_rectangle(
            (cx - bw // 2, by0, cx + bw // 2, by0 + bh),
            radius=bh // 2,
            fill=(*pal.pill_bg[:3], int(round(215 * a))),
            outline=(*col, int(round(210 * a))),
            width=max(1, int(round(2.0 * sc))),
        )
        draw_text_centered(draw, cx, by0 + int(round(10 * sc)), footer_text, f_ft, (*col, int(round(255 * a))), tabular=False)

    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def encode_with_hud(
    frame_dir: Path,
    audio_wav: Path,
    out_mp4: Path,
    n_frames: int,
    fps: int,
    theme_name: str,
    hud_fn: Callable[[int], dict],
    minimal: bool = True,
) -> None:
    """Stream rendered PNG frames + sleek PIL HUD directly into upload-safe H.264 FFmpeg MP4."""
    first = Image.open(frame_dir / "f_0000.png")
    w, h = first.size
    first.close()

    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
        "-i", str(audio_wav),
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-maxrate", "22M", "-bufsize", "11M",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    for fr in range(n_frames):
        im = Image.open(frame_dir / f"f_{fr:04d}.png").convert("RGB")
        cfg = hud_fn(fr)
        if cfg:
            kw = dict(cfg)
            kw.setdefault("minimal", minimal)
            im = overlay_clean_hud(im, theme_name=theme_name, **kw)
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg HUD encode failed with code {ret}")
