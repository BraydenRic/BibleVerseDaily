"""Minimalist Apple/Linear HUD Compositor & Upload-Safe H.264 Encoder for `survive_2d`.

"100 marbles enter — only 1 survives" (36.00s @ 60fps, `midnight_jewel` theme).

Usage:
    # Generate 3 geometrically-exact synthetic 1080x1920 HUD preview PNGs (CPU-only!):
    ~/rifeenv/bin/python hud_encode.py --preview-hud [sim.npz] [out_dir]

    # Composite rendered Cycles frames + broadcast WAV into upload-ready H.264 MP4:
    ~/rifeenv/bin/python hud_encode.py <sim.npz> <frames_dir> <audio.wav> <out.mp4>
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

LAB_DIR = Path(__file__).resolve().parent.parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import elevated_hud as ehud  # noqa: E402

THEME = "midnight_jewel"
HOOK_TEXT = "100 marbles. Only 1 survives."

# High-contrast midnight_jewel banner tints
RGB_PLATINUM = (188, 228, 255)
RGB_CRIMSON = (255, 76, 118)
RGB_CYAN = (102, 232, 252)
RGB_GOLD = (255, 224, 144)
RGB_VIOLET = (196, 152, 255)


def _fade_window(t: float, t0: float, t1: float, fade_in: float = 0.14, fade_out: float = 0.22) -> float:
    if t < t0 or t > t1:
        return 0.0
    a_in = min(1.0, (t - t0) / max(fade_in, 1e-4))
    a_out = min(1.0, (t1 - t) / max(fade_out, 1e-4))
    u = max(0.0, min(a_in, a_out))
    return u * u * (3.0 - 2.0 * u)


def make_hud_fn(sim: np.lib.npyio.NpzFile) -> Callable[[int], dict]:
    """Build frame-exact HUD callback for `elevated_hud.overlay_clean_hud`."""
    fps = int(sim["fps"])
    n_frames = int(sim["n_frames"])
    n_balls = int(sim["n_balls"])
    alive_count = sim["alive_count"]
    tribe_names = [str(x) for x in sim["tribe_names"]]
    tribe_rgb = [tuple(int(v) for v in row) for row in sim["tribe_rgb"]]
    winner_tribe = int(sim["winner_tribe"])
    winner_name = tribe_names[winner_tribe]
    winner_rgb = tribe_rgb[winner_tribe]

    t_shrink = float(sim["t_shrink_start"])
    t_final5 = float(sim["t_final5"])
    t_final2 = float(sim["t_final2"])
    t_slow_start = float(sim["t_slowmo_start"])
    t_slow_peak = float(sim["t_slowmo_peak"])
    t_win = float(sim["t_win"])

    nm_t = sim["nm_t"]
    nm_clr = sim["nm_clr"]

    # Pick tightest pre-Final-2 near-miss and slow-mo dodge clearance for authentic callouts
    pre_nms = [(float(nm_t[k]), float(nm_clr[k]) * 1000.0) for k in range(len(nm_t)) if float(nm_t[k]) < t_final2 - 0.1]
    nm_pre_t = pre_nms[0][0] if pre_nms else -1.0
    slow_nms = [(float(nm_t[k]), float(nm_clr[k]) * 1000.0) for k in range(len(nm_t)) if abs(float(nm_t[k]) - t_slow_peak) < 0.8]
    slow_mm = max(1, int(round(min(c for _, c in slow_nms)))) if slow_nms else 4

    def hud_for_frame(fr: int) -> dict:
        fr_c = max(0, min(n_frames - 1, int(fr)))
        t = fr_c / float(fps)
        al = int(alive_count[fr_c])

        # 1) Opening Hook ("100 marbles. Only 1 survives.") — crisp through opening & Act 1, fades smoothly on victory!
        if t < t_win:
            hook_alpha = 1.0
        else:
            hook_alpha = max(0.0, 1.0 - min(1.0, (t - t_win) / 0.25))

        # 2) Compact Tabular Counter Pill + Hairline Survival Bar (strictly digits & '/' -> zero horizontal jitter!)
        if t >= t_win:
            label_text = "SURVIVOR"
            counter_text = f"1 / {n_balls}"
            progress = None  # Clear survival bar cleanly on Victory so golden banner shines!
        elif al <= 2 and t >= t_final2:
            label_text = "FINAL 2"
            counter_text = f"{al} / {n_balls}"
            progress = max(0.025, al / float(n_balls))
        else:
            label_text = "ALIVE"
            counter_text = f"{al}"
            progress = max(0.025, al / float(n_balls))

        # 3) Mutually Exclusive Escalation & Drama Banners (Y = 492..536px — zero overlap with ring @ Y>=570px!)
        banner_text = ""
        banner_rgb = RGB_CYAN
        banner_alpha = 0.0

        if t >= t_win:
            banner_text = "1 / 100 SURVIVED!"
            banner_rgb = RGB_GOLD
            banner_alpha = min(1.0, (t - t_win) / 0.22)
        elif t_slow_start - 0.04 <= t < t_win:
            banner_text = f"{slow_mm} MM LASER DODGE!"
            banner_rgb = RGB_VIOLET
            pulse = 0.88 + 0.12 * math.sin(2.0 * math.pi * 4.0 * t)
            banner_alpha = _fade_window(t, t_slow_start - 0.04, t_win, fade_in=0.14, fade_out=0.08) * pulse
        elif t_final2 <= t < t_slow_start - 0.08:
            banner_text = "FINAL 2"
            banner_rgb = RGB_GOLD
            banner_alpha = _fade_window(t, t_final2, min(t_final2 + 2.8, t_slow_start - 0.08), fade_in=0.14, fade_out=0.22)
        elif t_final5 <= t <= t_final5 + 3.15:
            banner_text = "FINAL 5 — LASER ACTIVE"
            banner_rgb = RGB_CRIMSON
            banner_alpha = _fade_window(t, t_final5, t_final5 + 3.15, fade_in=0.14, fade_out=0.24)
        elif nm_pre_t > 0.0 and max(nm_pre_t - 0.05, t_final5 + 3.22) <= t <= nm_pre_t + 1.45:
            t_b0 = max(nm_pre_t - 0.05, t_final5 + 3.22)
            banner_text = "MILLIMETER DODGE!"
            banner_rgb = RGB_CYAN
            banner_alpha = _fade_window(t, t_b0, nm_pre_t + 1.45, fade_in=0.12, fade_out=0.22)
        elif t_shrink <= t <= t_shrink + 3.20:
            banner_text = "RING SHRINKING"
            banner_rgb = RGB_PLATINUM
            banner_alpha = _fade_window(t, t_shrink, t_shrink + 3.20, fade_in=0.16, fade_out=0.26)

        # 4) Victory Footer Pill (Y = 1442..1496px — cleanly 102px below the shrunk r=0.72 ring!)
        footer_text = ""
        footer_alpha = 0.0
        if t >= t_win + 0.12:
            footer_text = f"{winner_name} SURVIVES ALL 100"
            footer_alpha = min(1.0, (t - (t_win + 0.12)) / 0.30)

        return dict(
            hook_text=HOOK_TEXT,
            hook_alpha=hook_alpha,
            counter_text=counter_text,
            label_text=label_text,
            progress=progress,
            banner_text=banner_text,
            banner_rgb=banner_rgb if banner_text else winner_rgb,
            banner_alpha=banner_alpha,
            footer_text=footer_text,
            footer_alpha=footer_alpha,
        )

    return hud_for_frame


# ---------------------------------------------------------------------------
# Synthetic 1080x1920 `midnight_jewel` Preview Renderer (Exact 95mm Camera!)
# ---------------------------------------------------------------------------

def _render_synthetic_frame(sim: np.lib.npyio.NpzFile, fr: int, w: int = 1080, h: int = 1920) -> Image.Image:
    """Render geometrically exact 95mm synthetic `midnight_jewel` frame for visual HUD safe-zone QA."""
    H_WORLD = 12.0 * (36.0 / 95.0)       # 4.54737m vertical span
    px_per_m = h / H_WORLD               # 422.222 px/m
    cx = w * 0.5
    cy = h * 0.5 + 0.030 * h             # shift_y = +0.030 -> cy = 1017.6 px

    def w2p(x: float, z: float) -> tuple[float, float]:
        return (cx + x * px_per_m, cy - z * px_per_m)

    # 1) Deep Midnight Sapphire architectural gradient backdrop (#0B1224 top-left -> #050812 bottom-right)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx_n = (xx - cx) / (w * 0.72)
    dy_n = (yy - cy) / (h * 0.58)
    vig = np.clip(1.0 - 0.38 * (dx_n * dx_n + dy_n * dy_n), 0.52, 1.0)
    r_ch = (12.0 + 5.0 * (1.0 - xx / w)) * vig
    g_ch = (18.0 + 7.0 * (1.0 - yy / h)) * vig
    b_ch = (34.0 + 12.0 * (1.0 - yy / h)) * vig
    bg = np.stack([np.clip(r_ch, 0, 255), np.clip(g_ch, 0, 255), np.clip(b_ch, 0, 255)], axis=2).astype(np.uint8)
    img = Image.fromarray(bg, mode="RGB").convert("RGBA")

    # 2) Fixed recessed circular architectural shadow groove at r = 1.03m
    groove_l = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(groove_l)
    r_g = 1.03 * px_per_m
    gd.ellipse((cx - r_g, cy - r_g, cx + r_g, cy + r_g), outline=(4, 7, 16, 220), width=int(round(0.088 * px_per_m)))
    gd.ellipse((cx - r_g, cy - r_g, cx + r_g, cy + r_g), outline=(40, 56, 86, 65), width=2)
    img = Image.alpha_composite(img, groove_l)

    r_ring = float(sim["ring_rad"][fr])
    ring_wall = float(sim["ring_wall"]) * (r_ring / float(sim["r_start"]))
    r_out = r_ring + ring_wall
    rang = float(sim["ring_ang"][fr])
    half_g = math.radians(float(sim["gate_deg"]) * 0.5)
    sh_cl = float(sim["shutter_close"][fr])

    def arc_poly(a0: float, a1: float, rin: float, rout: float, steps: int = 44):
        outer = [w2p(rout * math.cos(a), rout * math.sin(a)) for a in np.linspace(a0, a1, steps)]
        inner = [w2p(rin * math.cos(a), rin * math.sin(a)) for a in np.linspace(a1, a0, steps)]
        return outer + inner

    # Contact shadow layer (top-left raking softbox)
    sh_l = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh_d = ImageDraw.Draw(sh_l)
    sh_dx, sh_dy = 14.0, 18.0

    fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fg)

    # 3) Dual-Gate Brushed Platinum Ring + Watchmaking Shutters
    for a0, a1 in (
        (rang + half_g, rang + math.pi - half_g),
        (rang + math.pi + half_g, rang + 2.0 * math.pi - half_g),
    ):
        poly = arc_poly(a0, a1, r_ring, r_out, steps=52)
        sh_d.polygon([(px + sh_dx, py + sh_dy) for px, py in poly], fill=(2, 4, 10, 140))
        fd.polygon(poly, fill=(172, 186, 210, 255), outline=(232, 240, 255, 255))

    if sh_cl >= 0.03:
        slide = (1.0 - sh_cl) * math.radians(27.0)
        in_act3 = float(sim["hub_rise"][fr]) > 0.05
        sh_col = (212, 166, 190, 255) if in_act3 else (206, 218, 238, 255)
        for center_a in (rang + slide, rang + math.pi + slide):
            poly = arc_poly(center_a - half_g, center_a + half_g, r_ring + 0.004, r_out - 0.004, steps=16)
            fd.polygon(poly, fill=sh_col, outline=(255, 130, 165, 220) if in_act3 else (245, 250, 255, 220))

    # 4) Central Platinum Hub & Crimson-Rose Rotating Laser Beam
    hr = float(sim["hub_rise"][fr])
    hc = float(sim["hub_charge"][fr])
    l_act = float(sim["laser_active"][fr])
    vh = float(sim["victory_halo_alpha"][fr])
    hr_vis = hr * max(0.0, 1.0 - 0.85 * vh)
    hub_r = float(sim["hub_r"]) * (0.64 + 0.36 * hr_vis)
    rh_px = hub_r * px_per_m
    fd.ellipse((cx - rh_px, cy - rh_px, cx + rh_px, cy + rh_px), fill=(150, 164, 190, 255), outline=(228, 238, 255, 255), width=2)
    rc_px = rh_px * 0.45
    if hc > 0.05:
        fd.ellipse((cx - rc_px, cy - rc_px, cx + rc_px, cy + rc_px), fill=(255, 36, 80, int(min(255, 120 + 135 * hc))))
    else:
        fd.ellipse((cx - rc_px, cy - rc_px, cx + rc_px, cy + rc_px), fill=(24, 32, 50, 255))

    # 5) 100 Glossy Ceramic Jewel Marbles (exact 60fps positions, alive + falling!)
    ball_pos = sim["ball_pos"][fr]
    ball_alive = sim["ball_alive"][fr]
    ball_falling = sim["ball_falling"][fr]
    ball_tribe = sim["ball_tribe"]
    tribe_rgb = sim["tribe_rgb"]
    ball_r = float(sim["ball_r"])
    al_cnt = int(sim["alive_count"][fr])
    winner_id = int(sim["winner_id"])

    for i in range(int(sim["n_balls"])):
        is_al = bool(ball_alive[i])
        is_fal = bool(ball_falling[i])
        if not is_al and not is_fal:
            continue
        bx, bz = float(ball_pos[i, 0]), float(ball_pos[i, 1])
        px, py = w2p(bx, bz)
        sc_m = (1.06 + 0.14 * vh) if (al_cnt == 1 and i == winner_id) else (1.06 if (is_al and al_cnt <= 5 and hr > 0.05) else 1.0)
        rp = ball_r * sc_m * px_per_m
        rgb = tuple(int(v) for v in tribe_rgb[int(ball_tribe[i])])
        if is_fal:
            rgb = tuple(int(c * 0.65) for c in rgb)
        sh_d.ellipse((px - rp + sh_dx * 0.7, py - rp + sh_dy * 0.7, px + rp + sh_dx * 0.7, py + rp + sh_dy * 0.7), fill=(2, 4, 10, 115))
        fd.ellipse((px - rp, py - rp, px + rp, py + rp), fill=(*rgb, 255))
        # Crisp glossy ceramic studio specular catchlight (top-left!)
        fd.ellipse((px - rp * 0.58, py - rp * 0.62, px - rp * 0.08, py - rp * 0.14), fill=(255, 255, 255, 165))

    sh_l = sh_l.filter(ImageFilter.GaussianBlur(radius=9))
    img = Image.alpha_composite(img, sh_l)
    img = Image.alpha_composite(img, fg)

    # 6) Glowing Crimson-Rose Laser Beam & Victory Halo Foreground
    glow_l = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gl_d = ImageDraw.Draw(glow_l)
    if l_act > 0.02:
        la = float(sim["laser_ang"][fr])
        x0 = hub_r * 0.62
        b_end = x0 + (r_ring - x0) * l_act
        p0 = w2p(x0 * math.cos(la), x0 * math.sin(la))
        p1 = w2p(b_end * math.cos(la), b_end * math.sin(la))
        gl_d.line([p0, p1], fill=(255, 32, 76, 170), width=18)
        gl_d.line([p0, p1], fill=(255, 110, 145, 230), width=9)
        gl_d.line([p0, p1], fill=(255, 240, 244, 255), width=4)
        if l_act > 0.85:
            gl_d.ellipse((p1[0] - 11, p1[1] - 11, p1[0] + 11, p1[1] + 11), fill=(255, 232, 240, 255))

    if vh > 0.02:
        wx, wz = float(ball_pos[winner_id, 0]), float(ball_pos[winner_id, 1])
        wpx, wpy = w2p(wx, wz)
        ro = (0.088 + 0.024 * vh) * px_per_m
        ri = (0.068 + 0.014 * vh) * px_per_m
        w_rgb = tuple(int(v) for v in tribe_rgb[int(sim["winner_tribe"])])
        gl_d.ellipse((wpx - ro, wpy - ro, wpx + ro, wpy + ro), outline=(255, 228, 158, int(235 * vh)), width=6)
        gl_d.ellipse((wpx - ri, wpy - ri, wpx + ri, wpy + ri), outline=(*w_rgb, int(215 * vh)), width=4)

    img = Image.alpha_composite(img, glow_l)
    return img.convert("RGB")


def generate_hud_previews(sim_path: Path, out_dir: Path) -> list[Path]:
    """Write 3 synthetic 1080x1920 HUD preview PNGs covering all 3 Acts & safe-zone layout."""
    sim = np.load(str(sim_path))
    fps = int(sim["fps"])
    n_frames = int(sim["n_frames"])
    hud_fn = make_hud_fn(sim)
    out_dir.mkdir(parents=True, exist_ok=True)

    t_shrink = float(sim["t_shrink_start"])
    t_laser_on = float(sim["t_laser_on"])
    t_win = float(sim["t_win"])

    beats = [
        ("hud_01_act1_shrink.png", int(round((t_shrink + 0.65) * fps)), "Act 1->2 Transition ('RING SHRINKING' + dual-gate drops)"),
        ("hud_02_act3_laser.png", int(round((t_laser_on + 0.85) * fps)), "Act 3 Final 5 ('FINAL 5 — LASER ACTIVE' + shrunk ring)"),
        ("hud_03_act3_victory.png", int(round(min(float(sim["dur"]) - 0.6, t_win + 1.15) * fps)), "Victory ('1 / 100 SURVIVED!' + halo + footer)"),
    ]

    written: list[Path] = []
    for fname, fr, desc in beats:
        fr_c = max(0, min(n_frames - 1, fr))
        base = _render_synthetic_frame(sim, fr_c)
        cfg = hud_fn(fr_c)
        comp = ehud.overlay_clean_hud(base, theme_name=THEME, **cfg)
        out_p = out_dir / fname
        comp.save(str(out_p))
        written.append(out_p)
        print(
            f"[survive_2d/hud] Wrote {out_p} (f{fr_c:04d}, t={fr_c/fps:.2f}s) — {desc} | "
            f"lbl={cfg['label_text']!r} cnt={cfg['counter_text']!r} ban={cfg['banner_text']!r} ft={cfg['footer_text']!r}",
            flush=True,
        )
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="HUD compositor & previewer for survive_2d.")
    parser.add_argument("--preview-hud", action="store_true", help="Write 3 synthetic 1080x1920 HUD preview PNGs.")
    parser.add_argument("args", nargs="*", help="Positional args: [sim.npz out_dir] or [sim.npz frames_dir audio.wav out.mp4]")
    ns = parser.parse_args()

    if ns.preview_hud:
        sim_p = Path(ns.args[0]) if len(ns.args) >= 1 else Path("/home/lm1/88lab/survive_2d/sim.npz")
        out_d = Path(ns.args[1]) if len(ns.args) >= 2 else Path("/home/lm1/88lab/survive_2d/hud_checks")
        generate_hud_previews(sim_p, out_d)
        return

    if len(ns.args) < 4:
        parser.error("Full encode requires: <sim.npz> <frames_dir> <audio.wav> <out.mp4>")
    sim_p, frames_d, audio_p, out_mp4 = Path(ns.args[0]), Path(ns.args[1]), Path(ns.args[2]), Path(ns.args[3])
    sim = np.load(str(sim_p))
    hud_fn = make_hud_fn(sim)
    ehud.encode_with_hud(
        frame_dir=frames_d,
        audio_wav=audio_p,
        out_mp4=out_mp4,
        n_frames=int(sim["n_frames"]),
        fps=int(sim["fps"]),
        theme_name=THEME,
        hud_fn=hud_fn,
    )
    print(f"[survive_2d/hud] Encoded final video -> {out_mp4}", flush=True)


if __name__ == "__main__":
    main()
