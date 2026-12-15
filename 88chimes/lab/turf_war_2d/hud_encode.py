"""Apple/Linear-grade HUD Compositor & FFmpeg Encoder for `turf_war_2d` (4-Color Pong Wars).

Run with `/home/lm1/rifeenv/bin/python`:
  Preview 3 synthetic 1080x1920 HUD frames (no Blender frames required):
    ~/rifeenv/bin/python hud_encode.py --preview-hud [/home/lm1/88lab/turf_war_2d/sim.npz]

  Composite rendered Cycles frames + broadcast WAV into upload-ready H.264 MP4:
    ~/rifeenv/bin/python hud_encode.py <sim.npz> <frame_dir> <audio.wav> <out.mp4>
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw

LAB_DIR = Path(__file__).resolve().parent.parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import elevated_hud as ehud  # noqa: E402

THEME_NAME = "obsidian_gold"


def _fade_window(t: float, t0: float, t1: float, fade_in: float = 0.16, fade_out: float = 0.24) -> float:
    if t < t0 or t > t1:
        return 0.0
    a_in = min(1.0, (t - t0) / max(1e-4, fade_in))
    a_out = min(1.0, (t1 - t) / max(1e-4, fade_out))
    return float(max(0.0, min(a_in, a_out)))


def make_hud_fn(sim_path: Path) -> tuple[Callable[[int], dict], dict]:
    d = np.load(sim_path)
    fps = int(d["fps"])
    n_frames = int(d["n_frames"])
    color_names = [str(x) for x in d["color_names"]]
    color_rgb = [tuple(int(v) for v in row) for row in d["color_rgb"]]
    pct = d["pct"]                 # (N, 4) float32
    counts = d["counts"]           # (N, 4) int16
    ball_alive = d["ball_alive"]   # (N, 4) uint8
    elim_t = [float(x) for x in d["elim_t"]]
    elim_color = [int(x) for x in d["elim_color"]]
    winner_c = int(d["winner_color"])
    winner_min_pct = float(d["winner_min_pct"])
    winner_min_t = float(d["winner_min_t"])
    comeback_t = float(d["comeback_t"])
    t_launch = float(d["t_launch"])
    t_surge = float(d["t_surge"])
    t_showdown = float(d["t_showdown"])
    t_win = elim_t[2]

    # Build clean non-overlapping transient tension banner schedule (in video seconds):
    # Each entry: (t0, t1, text, rgb)
    banners: list[tuple[float, float, str, tuple[int, int, int]]] = [
        (t_surge, t_surge + 1.65, "SURGE MODE", (244, 206, 122)),
        (elim_t[0], elim_t[0] + 1.65, f"{color_names[elim_color[0]]} ELIMINATED", color_rgb[elim_color[0]]),
    ]

    # Underdog nadir callout (placed cleanly if distinct from 1st/2nd elim banners)
    nadir_start = max(winner_min_t, elim_t[0] + 1.72)
    nadir_end = min(comeback_t - 0.08, nadir_start + 1.55)
    if nadir_end - nadir_start >= 0.75:
        banners.append(
            (
                nadir_start,
                nadir_end,
                f"{color_names[winner_c]} AT {max(1, int(round(winner_min_pct)))}%!",
                color_rgb[winner_c],
            )
        )

    # Underdog comeback surge banner
    cb_start = max(comeback_t, (banners[-1][1] + 0.08))
    cb_end = min(elim_t[1] - 0.08, cb_start + 1.65)
    if cb_end - cb_start >= 0.65:
        banners.append((cb_start, cb_end, "UNDERDOG COMEBACK", color_rgb[winner_c]))

    # 2nd elimination -> launches FINAL 1v1!
    banners.append((elim_t[1], elim_t[1] + 1.65, f"{color_names[elim_color[1]]} ELIMINATED", color_rgb[elim_color[1]]))
    banners.append((elim_t[1] + 1.75, elim_t[1] + 3.55, "FINAL 1v1", (245, 242, 235)))

    # 3rd elimination -> final knockout banner (clears after 1.6s so final 100%/0% chips shine!)
    banners.append((t_win, t_win + 1.60, f"{color_names[elim_color[2]]} ELIMINATED", color_rgb[elim_color[2]]))

    def hud_fn(fr: int) -> dict:
        fr_c = max(0, min(n_frames - 1, fr))
        t = fr_c / float(fps)

        # 1) Opening Hook ("Pick your color before it starts")
        if t < 4.20:
            hook_text = "Pick your color before it starts"
            hook_alpha = 1.0
        elif t < 5.10:
            hook_text = "Pick your color before it starts"
            hook_alpha = max(0.0, 1.0 - (t - 4.20) / 0.90)
        else:
            hook_text = ""
            hook_alpha = 0.0

        # 2) Compact Tabular Telemetry Pill (strictly digits & punctuation in counter_text -> zero jitter!)
        alive_n = int(np.sum(ball_alive[fr_c]))
        if t < t_launch:
            label_text = "STARTS IN"
            counter_text = f"{max(0.0, t_launch - t):.1f}"
        elif t >= t_win:
            label_text = f"{color_names[winner_c]} WINS"
            counter_text = "256 / 256"
        elif alive_n == 2:
            label_text = "FINAL 1v1"
            lead_id = int(np.argmax(counts[fr_c]))
            other_id = [k for k in range(4) if ball_alive[fr_c, k] and k != lead_id][0]
            counter_text = f"{int(counts[fr_c, lead_id])} : {int(counts[fr_c, other_id])}"
        elif t >= t_showdown:
            label_text = "FINAL SHOWDOWN"
            counter_text = f"{alive_n} / 4"
        elif t >= t_surge:
            label_text = "SURGE MODE"
            counter_text = f"{alive_n} / 4"
        else:
            label_text = "ALIVE"
            counter_text = f"{alive_n} / 4"

        # 3) Live 4-Color Dominance Bar
        segments = [(float(pct[fr_c, c]), color_rgb[c]) for c in range(4)]

        # 4) Either Transient Tension Banner OR Live 4-Color Percentage Chips (never overlapping at Y=492!)
        banner_text = ""
        banner_rgb = color_rgb[winner_c]
        banner_alpha = 0.0
        for b_t0, b_t1, b_txt, b_col in banners:
            a = _fade_window(t, b_t0, b_t1, fade_in=0.14, fade_out=0.22)
            if a > 0.03:
                banner_text = b_txt
                banner_rgb = b_col
                banner_alpha = a
                break

        if banner_alpha > 0.03:
            chips = None
        else:
            chips = []
            for c in range(4):
                is_alive = bool(ball_alive[fr_c, c])
                p_val = int(round(float(pct[fr_c, c])))
                chips.append((f"{p_val}%", color_rgb[c], is_alive))

        # 5) Winner Reveal Footer Pill (strictly above TikTok/IG caption block @ Y=1442..1496)
        footer_text = ""
        footer_alpha = 0.0
        if t >= t_win + 0.12:
            footer_text = f"{color_names[winner_c]} CONQUERS ALL"
            footer_alpha = min(1.0, (t - (t_win + 0.12)) / 0.35)
            # Keep footer tint matched to winning color once final elimination banner finishes
            if banner_alpha <= 0.03:
                banner_rgb = color_rgb[winner_c]

        return {
            "hook_text": hook_text,
            "hook_alpha": hook_alpha,
            "label_text": label_text,
            "counter_text": counter_text,
            "segments": segments,
            "chips": chips,
            "banner_text": banner_text,
            "banner_rgb": banner_rgb,
            "banner_alpha": banner_alpha,
            "footer_text": footer_text,
            "footer_alpha": footer_alpha,
        }

    meta = {
        "fps": fps,
        "n_frames": n_frames,
        "winner_c": winner_c,
        "winner_name": color_names[winner_c],
        "elim_t": elim_t,
        "comeback_t": comeback_t,
        "winner_min_t": winner_min_t,
        "banners": banners,
    }
    return hud_fn, meta


def render_synthetic_arena_bg(sim_data: np.lib.npyio.NpzFile, fr: int, size: tuple[int, int] = (1080, 1920)) -> Image.Image:
    """Render an exact camera-matched synthetic 1080x1920 arena preview for --preview-hud QA."""
    w, h = size
    img = Image.new("RGB", (w, h), (14, 17, 23))
    draw = ImageDraw.Draw(img)

    # Exact 95mm telephoto camera projection (sensor_h=36mm vertical, dist=12.0m, shift_y=0.030)
    half_h_m = 12.0 * 18.0 / 95.0  # 2.2737 m
    full_h_m = 2.0 * half_h_m
    px_per_m = h / full_h_m        # 422.22 px/m
    z_center_m = 0.030 * full_h_m  # +0.1364 m

    def w2p(wx: float, wz: float) -> tuple[float, float]:
        px = w * 0.5 + wx * px_per_m
        py = h * 0.5 - (wz - z_center_m) * px_per_m
        return px, py

    arena_w = float(sim_data["arena_w"])
    arena_h = float(sim_data["arena_h"])
    grid_n = int(sim_data["grid_n"])
    cell_m = arena_w / grid_n
    ball_r = float(sim_data["ball_r"])
    border_m = 0.056

    # Recessed dark stage groove behind frame
    gx0, gy0 = w2p(-0.94 - 0.08, +0.94 + 0.08)
    gx1, gy1 = w2p(+0.94 + 0.08, -0.94 - 0.08)
    draw.rounded_rectangle((gx0, gy0, gx1, gy1), radius=16, fill=(7, 9, 13))

    # Machined Champagne-Gold Arena Frame
    fx0, fy0 = w2p(-arena_w * 0.5 - border_m, +arena_h * 0.5 + border_m)
    fx1, fy1 = w2p(+arena_w * 0.5 + border_m, -arena_h * 0.5 - border_m)
    draw.rounded_rectangle((fx0, fy0, fx1, fy1), radius=12, fill=(214, 176, 102), outline=(246, 228, 190), width=3)

    # Dark interior tray
    ix0, iy0 = w2p(-arena_w * 0.5, +arena_h * 0.5)
    ix1, iy1 = w2p(+arena_w * 0.5, -arena_h * 0.5)
    draw.rectangle((ix0, iy0, ix1, iy1), fill=(8, 10, 15))

    # 16x16 Beveled Ceramic Tiles from sim.npz
    owners = sim_data["tile_owner"][fr]
    flash = sim_data["tile_flash"][fr]
    rgbs = sim_data["color_rgb"]
    pad_m = 0.0032
    for r in range(grid_n):
        wz_top = +0.5 * arena_h - r * cell_m - pad_m
        wz_bot = +0.5 * arena_h - (r + 1) * cell_m + pad_m
        for c in range(grid_n):
            wx_l = -0.5 * arena_w + c * cell_m + pad_m
            wx_r = -0.5 * arena_w + (c + 1) * cell_m - pad_m
            x0, y0 = w2p(wx_l, wz_top)
            x1, y1 = w2p(wx_r, wz_bot)
            rgb = rgbs[int(owners[r, c])]
            fl = float(flash[r, c])
            col = tuple(int(min(255, rgb[k] * (0.88 + 0.12 * fl) + 65 * fl)) for k in range(3))
            hi = tuple(int(min(255, col[k] + 32)) for k in range(3))
            draw.rounded_rectangle((x0, y0, x1, y1), radius=5, fill=col, outline=hi, width=1)

    # 4 High-Contrast Hero Marbles
    bpos = sim_data["ball_pos"][fr]
    balive = sim_data["ball_alive"][fr]
    r_px = ball_r * px_per_m
    for i in range(4):
        if int(balive[i]) == 0:
            continue
        bx, by = w2p(float(bpos[i, 0]), float(bpos[i, 1]))
        rgb = tuple(int(v) for v in rgbs[i])
        # Faction outer halo -> Dark obsidian rim -> Gold collar -> White crystal core
        draw.ellipse((bx - r_px * 1.18, by - r_px * 1.18, bx + r_px * 1.18, by + r_px * 1.18), fill=rgb)
        draw.ellipse((bx - r_px * 1.08, by - r_px * 1.08, bx + r_px * 1.08, by + r_px * 1.08), fill=(10, 13, 19))
        draw.ellipse((bx - r_px * 0.84, by - r_px * 0.84, bx + r_px * 0.84, by + r_px * 0.84), fill=rgb, outline=(232, 196, 122), width=3)
        draw.ellipse((bx - r_px * 0.52, by - r_px * 0.52, bx + r_px * 0.52, by + r_px * 0.52), fill=(252, 250, 246))

    return img


def run_preview_hud(sim_path: Path, out_dir: Path) -> list[Path]:
    sim_data = np.load(sim_path)
    hud_fn, meta = make_hud_fn(sim_path)
    fps = meta["fps"]
    n_frames = meta["n_frames"]
    out_dir.mkdir(parents=True, exist_ok=True)

    # Pick 3 diagnostic beats verifying ALL HUD elements:
    # 1) Opening lock-in (hook + countdown + 25/25/25/25 segments + 4 active chips)
    # 2) Underdog comeback banner (tension banner + SHOWDOWN/SURGE pill + live 3-color bar)
    # 3) Victory finale (CONQUEST pill + 100% bar + 4 chips with 3 dimmed "0%" + winner footer!)
    f_open = int(0.80 * fps)
    # Pick exact midpoint of UNDERDOG COMEBACK banner (or 1st elim banner if comeback absent)
    cb_banners = [b for b in meta["banners"] if "COMEBACK" in b[2]]
    t_mid = 0.5 * (cb_banners[0][0] + cb_banners[0][1]) if cb_banners else (meta["elim_t"][0] + 0.65)
    f_mid = max(0, min(n_frames - 1, int(round(t_mid * fps))))
    f_win = max(0, min(n_frames - 1, int(round((meta["elim_t"][2] + 1.95) * fps))))

    picks = [
        ("hud_01_opening.png", f_open),
        ("hud_02_comeback_banner.png", f_mid),
        ("hud_03_victory_footer.png", f_win),
    ]
    written: list[Path] = []
    for fname, fr in picks:
        bg = render_synthetic_arena_bg(sim_data, fr)
        cfg = hud_fn(fr)
        comp = ehud.overlay_clean_hud(bg, theme_name=THEME_NAME, **cfg)
        out_p = out_dir / fname
        comp.save(out_p)
        written.append(out_p)
        print(
            f"[hud_encode] Preview {fname} (f={fr}, t={fr / fps:.2f}s) | "
            f"label={cfg['label_text']!r} counter={cfg['counter_text']!r} "
            f"banner={cfg['banner_text']!r} footer={cfg['footer_text']!r}",
            flush=True,
        )
    return written


def main() -> None:
    ap = argparse.ArgumentParser(description="HUD compositor & encoder for turf_war_2d")
    ap.add_argument("--preview-hud", action="store_true", help="Write 3 synthetic 1080x1920 HUD preview PNGs")
    ap.add_argument("args", nargs="*", help="Normal mode: <sim.npz> <frame_dir> <audio.wav> <out.mp4>; Preview mode: [sim.npz] [out_dir]")
    ns = ap.parse_args()

    if ns.preview_hud:
        sim_path = Path(ns.args[0]) if len(ns.args) >= 1 else Path("/home/lm1/88lab/turf_war_2d/sim.npz")
        out_dir = Path(ns.args[1]) if len(ns.args) >= 2 else Path("/home/lm1/88lab/turf_war_2d/hud_checks")
        run_preview_hud(sim_path, out_dir)
        return

    if len(ns.args) < 4:
        ap.error("Provide <sim.npz> <frame_dir> <audio.wav> <out.mp4> (or use --preview-hud)")

    sim_path = Path(ns.args[0])
    frame_dir = Path(ns.args[1])
    audio_wav = Path(ns.args[2])
    out_mp4 = Path(ns.args[3])
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    hud_fn, meta = make_hud_fn(sim_path)
    print(f"[hud_encode] Encoding {meta['n_frames']} frames @ {meta['fps']}fps with obsidian_gold HUD -> {out_mp4}", flush=True)
    ehud.encode_with_hud(
        frame_dir=frame_dir,
        audio_wav=audio_wav,
        out_mp4=out_mp4,
        n_frames=meta["n_frames"],
        fps=meta["fps"],
        theme_name=THEME_NAME,
        hud_fn=hud_fn,
    )
    print(f"[hud_encode] Done -> {out_mp4} ({out_mp4.stat().st_size / 1e6:.2f} MB)", flush=True)


if __name__ == "__main__":
    main()
