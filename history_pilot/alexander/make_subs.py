#!/usr/bin/env python3
"""Generate Criterion / A24 Minimal Editorial ASS subtitles for
Alexander the Great — "The Three Wives".

Runs Whisper (small.en / base.en, forced device="cpu", CUDA_VISIBLE_DEVICES="")
with word_timestamps=True on clean dry narration (/home/lm1/88lab/history_alexander/voice_dry.wav),
maps exact word timestamps onto verified historical script spelling from script.json,
and emits /home/lm1/88lab/history_alexander/subs.ass.

Style:
  - PlayRes: 1440x2560 (vertical 9:16)
  - Font: Lora (/home/lm1/BibleVerseDaily/assets/fonts/Lora-Variable.ttf)
  - Placement: Centered at y ≈ 72% (MarginV=690, strictly above TikTok/IG caption block)
  - 3–5 words per phrase, broken on natural clause boundaries
  - Warm parchment (#F4EFE6) gliding smoothly to crisp ivory (#FFFDF8) on active words
    and antique gold (#D8B46A) on key historical terms
  - Soft diffused optical shadow (BorderStyle=1, subtle blur), ZERO black boxes, ZERO bounce

Usage:
  CUDA_VISIBLE_DEVICES="" ~/rifeenv/bin/python make_subs.py
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

# Force CPU-only execution (never touch RTX GPU VRAM!)
os.environ["CUDA_VISIBLE_DEVICES"] = ""

HERE = Path(__file__).resolve().parent
SCRIPT_JSON = HERE / "script.json"
OUT_DIR = Path("/home/lm1/88lab/history_alexander")
SLOTS_JSON = OUT_DIR / "slots.json"
VOICE_DRY_WAV = OUT_DIR / "voice_dry.wav"
SUBS_ASS = OUT_DIR / "subs.ass"
WORD_ALIGN_JSON = OUT_DIR / "word_timings.json"
FONTS_DIR = Path("/home/lm1/BibleVerseDaily/assets/fonts")


def ass_color(hex_rgb: str, alpha: int = 0) -> str:
    """Convert #RRGGBB + alpha (0=opaque, 255=transparent) into ASS &HAABBGGRR."""
    h = hex_rgb.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H{alpha:02X}{b}{g}{r}".upper()


def ass_color_no_alpha(hex_rgb: str) -> str:
    """Convert #RRGGBB into ASS inline override &HBBGGRR&."""
    h = hex_rgb.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H{b}{g}{r}&".upper()


def fmt_ass_time(sec: float) -> str:
    sec = max(0.0, float(sec))
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60.0
    cs = int(round((s - int(s)) * 100))
    si = int(s)
    if cs >= 100:
        cs = 0
        si += 1
    if si >= 60:
        si = 0
        m += 1
    return f"{h}:{m:02d}:{si:02d}.{cs:02d}"


def clean_norm(tok: str) -> str:
    return re.sub(r"[^a-z0-9]", "", tok.lower())


def est_syllables(word: str) -> int:
    w = re.sub(r"[^a-z0-9]", "", word.lower())
    if not w:
        return 1
    if w.isdigit():
        return max(2, len(w))
    groups = re.findall(r"[aeiouy]+", w)
    return max(1, len(groups))


def tokenize_display(text: str) -> list[str]:
    """Split display text into clean word tokens, attaching em-dashes nicely so no orphan dashes occur."""
    raw = text.strip().split()
    tokens: list[str] = []
    for tok in raw:
        if tok in ("—", "–", "-"):
            if tokens:
                tokens[-1] = tokens[-1] + " —"
            continue
        tokens.append(tok)
    return tokens


def align_shot_words(
    display_tokens: list[str],
    whisper_words: list[dict[str, Any]],
    speech_start: float,
    speech_end: float,
) -> list[dict[str, Any]]:
    """Align canonical display tokens to Whisper word-level timestamps within [speech_start, speech_end].
    Uses SequenceMatcher anchors + syllable-proportional interpolation for any multi-word numbers
    (e.g. '327' <-> 'three twenty seven') or rare historical names ('Parysatis').
    """
    n_disp = len(display_tokens)
    if n_disp == 0:
        return []

    w_words = [
        w for w in whisper_words
        if float(w["end"]) >= speech_start - 0.12 and float(w["start"]) <= speech_end + 0.12
    ]

    # Map display indices -> matched whisper (start, end)
    anchors: dict[int, tuple[float, float]] = {}
    if w_words:
        d_norms = [clean_norm(t) for t in display_tokens]
        w_norms = [clean_norm(w["word"]) for w in w_words]
        sm = difflib.SequenceMatcher(None, d_norms, w_norms, autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                for k in range(i2 - i1):
                    ww = w_words[j1 + k]
                    anchors[i1 + k] = (
                        max(speech_start, float(ww["start"])),
                        min(speech_end, float(ww["end"])),
                    )
            elif tag == "replace" and (i2 - i1) == 1 and (j2 - j1) >= 1:
                # Single display token (like "327" or "Stateira") spoken as 1..N Whisper words
                s0 = max(speech_start, float(w_words[j1]["start"]))
                s1 = min(speech_end, float(w_words[j2 - 1]["end"]))
                if s1 > s0:
                    anchors[i1] = (s0, s1)
            elif tag == "replace" and (i2 - i1) == (j2 - j1):
                for k in range(i2 - i1):
                    ww = w_words[j1 + k]
                    anchors[i1 + k] = (
                        max(speech_start, float(ww["start"])),
                        min(speech_end, float(ww["end"])),
                    )

    # Fill any unanchored gaps proportionally by syllable weight between neighboring anchors
    out: list[dict[str, Any]] = [None] * n_disp  # type: ignore[list-item]
    for idx, (s0, s1) in anchors.items():
        out[idx] = {"word": display_tokens[idx], "start": s0, "end": max(s0 + 0.06, s1), "anchored": True}

    i = 0
    while i < n_disp:
        if out[i] is not None:
            i += 1
            continue
        j = i
        while j < n_disp and out[j] is None:
            j += 1
        t_left = out[i - 1]["end"] if i > 0 else speech_start
        t_right = out[j]["start"] if j < n_disp else speech_end
        if t_right <= t_left + 0.05:
            t_right = min(speech_end, t_left + 0.16 * (j - i))
        weights = [est_syllables(display_tokens[k]) for k in range(i, j)]
        w_sum = sum(weights) or 1
        cur = t_left
        for k, wt in zip(range(i, j), weights):
            dur = (t_right - t_left) * (wt / w_sum)
            out[k] = {"word": display_tokens[k], "start": cur, "end": cur + dur, "anchored": False}
            cur += dur
        i = j

    # Ensure strictly monotonic, clean non-overlapping timestamps clamped to shot speech window
    for k in range(n_disp):
        if k > 0 and out[k]["start"] < out[k - 1]["end"]:
            mid = 0.5 * (out[k]["start"] + out[k - 1]["end"])
            out[k - 1]["end"] = max(out[k - 1]["start"] + 0.04, mid)
            out[k]["start"] = out[k - 1]["end"]
        out[k]["start"] = round(max(speech_start, out[k]["start"]), 3)
        out[k]["end"] = round(max(out[k]["start"] + 0.05, min(speech_end, out[k]["end"])), 3)

    return out


def chunk_shot_phrases(aligned_words: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Group a shot's words into graceful Criterion editorial phrases (3–5 words per phrase),
    respecting punctuation breaks (period, colon, comma, em-dash) and avoiding 1–2 word orphans.
    """
    n = len(aligned_words)
    if n <= 5:
        return [aligned_words]

    # First split on strong punctuation boundaries
    raw_groups: list[list[dict[str, Any]]] = []
    cur: list[dict[str, Any]] = []
    for w in aligned_words:
        cur.append(w)
        tok = w["word"]
        strong_break = tok.endswith((".", ":", "—"))
        comma_break = tok.endswith(",") and len(cur) >= 3
        if strong_break or comma_break or len(cur) >= 5:
            raw_groups.append(cur)
            cur = []
    if cur:
        raw_groups.append(cur)

    # Rebalance any short 1–2 word orphan with its neighbor (never exceeding 6 words)
    merged: list[list[dict[str, Any]]] = []
    for grp in raw_groups:
        if merged and len(grp) <= 2 and len(merged[-1]) + len(grp) <= 6:
            merged[-1].extend(grp)
        elif merged and len(merged[-1]) <= 2 and len(merged[-1]) + len(grp) <= 6:
            merged[-1].extend(grp)
        else:
            merged.append(grp)

    # If any group ended up > 5 words, split cleanly near midpoint
    final: list[list[dict[str, Any]]] = []
    for grp in merged:
        if len(grp) <= 5:
            final.append(grp)
        else:
            mid = (len(grp) + 1) // 2
            final.append(grp[:mid])
            final.append(grp[mid:])
    return final


def is_highlight_word(word_tok: str, phrase_words: list[str], highlights: list[str]) -> bool:
    """Check whether word_tok belongs to any key historical highlight phrase for this shot."""
    wn = clean_norm(word_tok)
    if not wn:
        return False
    phrase_norm = " ".join(clean_norm(x) for x in phrase_words)
    for hl in highlights:
        hl_tokens = [clean_norm(x) for x in hl.split() if clean_norm(x)]
        if not hl_tokens:
            continue
        if len(hl_tokens) == 1 and wn == hl_tokens[0]:
            return True
        if len(hl_tokens) > 1 and " ".join(hl_tokens) in phrase_norm and wn in hl_tokens:
            return True
    return False


def build_ass(
    spec: dict[str, Any],
    slots: list[dict[str, Any]],
    whisper_words: list[dict[str, Any]],
    out_ass: Path,
) -> tuple[int, list[dict[str, Any]]]:
    # Criterion / A24 Minimal Editorial Palette
    # Warm Parchment #F4EFE6 -> Crisp Ivory #FFFDF8 (regular active word) / Antique Gold #D8B46A (key historical terms)
    C_PARCHMENT = ass_color("#F4EFE6", alpha=0)
    C_PARCHMENT_INLINE = ass_color_no_alpha("#F4EFE6")
    C_IVORY_INLINE = ass_color_no_alpha("#FFFDF8")
    C_GOLD_INLINE = ass_color_no_alpha("#D8B46A")
    # Subtle soft espresso-obsidian hairline + diffused optical shadow (ZERO black box!)
    C_OUTLINE = ass_color("#0B0908", alpha=0x60)
    C_SHADOW = ass_color("#040302", alpha=0x52)

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1440
PlayResY: 2560
WrapStyle: 2
ScaledBorderAndShadow: yes
Title: {spec['title']} — Criterion Editorial Subtitles

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Criterion,Lora,86,{C_PARCHMENT},{C_PARCHMENT},{C_OUTLINE},{C_SHADOW},0,0,0,0,100,100,0.6,0,1,2.0,4.8,2,100,100,690,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    raw_events: list[dict[str, Any]] = []
    all_aligned: list[dict[str, Any]] = []

    for shot, slot in zip(spec["shots"], slots):
        explicit_phrases: list[str] | None = shot.get("phrases")
        if explicit_phrases:
            disp_tokens = [tok for ph in explicit_phrases for tok in ph.strip().split()]
        else:
            disp_tokens = tokenize_display(shot["text"])

        aligned = align_shot_words(
            disp_tokens,
            whisper_words,
            float(slot["speech_start_s"]),
            float(slot["speech_end_s"]),
        )
        all_aligned.append({
            "shot_id": int(shot["id"]),
            "slug": shot["slug"],
            "words": aligned,
        })

        if explicit_phrases:
            phrases: list[list[dict[str, Any]]] = []
            pos = 0
            for ph in explicit_phrases:
                k = len(ph.strip().split())
                phrases.append(aligned[pos : pos + k])
                pos += k
        else:
            phrases = chunk_shot_phrases(aligned)

        highlights = shot.get("highlight_words", [])
        shot_end = float(slot["end_s"])
        is_last_shot = int(shot["id"]) == len(slots)

        for p_idx, phr in enumerate(phrases):
            if not phr:
                continue
            p_start = max(0.0, phr[0]["start"] - 0.03)
            if p_idx + 1 < len(phrases):
                next_start = max(phr[-1]["end"] + 0.01, phrases[p_idx + 1][0]["start"] - 0.03)
                p_end = min(next_start - 0.01, phr[-1]["end"] + 0.14)
            else:
                tail_hold = 0.65 if is_last_shot else min(0.18, float(slot["post_pause_s"]) * 0.72)
                p_end = min(shot_end - 0.02, phr[-1]["end"] + tail_hold)

            raw_events.append({
                "start": p_start,
                "end": max(p_start + 0.12, p_end),
                "phr": phr,
                "highlights": highlights,
                "is_coda_last": is_last_shot and (p_idx == len(phrases) - 1),
            })

    # Enforce strict ZERO overlap across the entire timeline!
    for i in range(len(raw_events) - 1):
        if raw_events[i]["end"] >= raw_events[i + 1]["start"]:
            mid = raw_events[i + 1]["start"] - 0.01
            raw_events[i]["end"] = max(raw_events[i]["start"] + 0.10, mid)
            raw_events[i + 1]["start"] = max(raw_events[i]["end"] + 0.01, raw_events[i + 1]["start"])

    events: list[str] = []
    for ev in raw_events:
        p_start = ev["start"]
        p_end = ev["end"]
        phr = ev["phr"]
        highlights = ev["highlights"]
        phr_toks = [w["word"] for w in phr]

        rendered_pieces: list[str] = []
        for idx_w, w in enumerate(phr):
            txt = w["word"]
            if idx_w == len(phr) - 1 and txt.endswith(" —"):
                txt = txt[:-2]
            txt = txt.replace("{", "(").replace("}", ")")
            t_on_ms = max(0, int(round((w["start"] - p_start) * 1000)))
            t_fade_ms = t_on_ms + 130
            hl = is_highlight_word(txt, phr_toks, highlights)
            target_col = C_GOLD_INLINE if hl else C_IVORY_INLINE
            piece = f"{{\\c{C_PARCHMENT_INLINE}\\t({t_on_ms},{t_fade_ms},\\c{target_col})}}{txt}"
            rendered_pieces.append(piece)

        fade_tag = "\\fad(110,280)" if ev["is_coda_last"] else "\\fad(90,75)"
        line_text = f"{{\\blur0.9{fade_tag}}}" + " ".join(rendered_pieces)
        events.append(
            f"Dialogue: 0,{fmt_ass_time(p_start)},{fmt_ass_time(p_end)},Criterion,,0,0,0,,{line_text}"
        )

    out_ass.parent.mkdir(parents=True, exist_ok=True)
    out_ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return len(events), all_aligned


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="base.en", help="Whisper model (base.en, small.en, or medium; forced CPU)")
    args = ap.parse_args()

    import whisper

    spec = json.loads(SCRIPT_JSON.read_text(encoding="utf-8"))
    slots_data = json.loads(SLOTS_JSON.read_text(encoding="utf-8"))
    slots = slots_data["slots"]

    print(f"[subs] Loading Whisper '{args.model}' strictly on CPU (CUDA_VISIBLE_DEVICES='')...", flush=True)
    model = whisper.load_model(args.model, device="cpu")
    print(f"[subs] Transcribing {VOICE_DRY_WAV} with word_timestamps=True...", flush=True)
    res = model.transcribe(
        str(VOICE_DRY_WAV),
        language="en",
        fp16=False,
        word_timestamps=True,
        condition_on_previous_text=True,
        initial_prompt=(
            "Alexander the Great, 327 BC, Roxana of Bactria, Macedonians and Persians, "
            "Susa, Darius's daughter Stateira, Parysatis, 323 BC, Babylon."
        ),
    )

    whisper_words: list[dict[str, Any]] = []
    for seg in res.get("segments", []):
        for w in seg.get("words", []):
            whisper_words.append({
                "word": str(w["word"]).strip(),
                "start": float(w["start"]),
                "end": float(w["end"]),
            })

    print(f"[subs] Whisper extracted {len(whisper_words)} word timestamps.", flush=True)
    n_lines, all_aligned = build_ass(spec, slots, whisper_words, SUBS_ASS)
    WORD_ALIGN_JSON.write_text(json.dumps(all_aligned, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[subs] Wrote {SUBS_ASS} ({n_lines} Criterion editorial caption phrases) & {WORD_ALIGN_JSON}", flush=True)


if __name__ == "__main__":
    main()
