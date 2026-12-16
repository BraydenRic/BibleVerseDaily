"""Minimalist Zero-Bloat Apple/Linear HUD & Upload-Safe H.264 Compositor for `sync_2d` (`midnight_jewel`).

Usage:
    # Full encode from rendered Cycles frames + mastered WAV:
    ~/rifeenv/bin/python hud_encode.py <sim.npz> <frames_dir> <audio.wav> <out.mp4>

    # Generate 4 synthetic 1080x1920 HUD preview PNGs (CPU-only, exact 95mm camera geometry!):
    ~/rifeenv/bin/python hud_encode.py --preview-hud [sim.npz] [out_dir]

Defaults for --preview-hud:
    sim.npz -> /home/lm1/88lab/sync_2d/sim.npz
    out_dir -> /home/lm1/88lab/sync_2d/hud_checks/
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

LAB_DIR = Path(__file__).resolve().parent.parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import elevated_hud as ehud  # noqa: E402

THEME = "midnight_jewel"
HOOK_TEXT = "Wait until all 24 align"

RGB_CYAN = (102, 230, 250)
RGB_ICE = (198, 226, 255)
RGB_GOLD = (255, 224, 134)


def _fade_window(t: float, t0: float, t1: float, fade_in: float = 0.18, fade_out: float = 0.28) -> float:
    if t < t0 or t > t1:
        return 0.0
    a_in = min(1.0, (t - t0) / max(fade_in, 1e-4))
    a_out = min(1.0, (t1 - t) / max(fade_out, 1e-4))
    u = min(a_in, a_out)
    return u * u * (3.0 - 2.0 * u)


def make_hud_fn(sim: np.lib.npyio.NpzFile):
    """Build frame-exact zero-bloat (`minimal=True`) HUD callback for `sync_2d`."""
    fps = int(sim["fps"])
    n_frames = int(sim["n_frames"])
    t_sym_2 = float(sim["t_sym_2"])
    t_sym_3b = float(sim["t_sym_3b"])
    t_unison = float(sim["t_unison"])
    unison_frame = int(sim["unison_frame"])
    coherence_hud = sim["coherence_hud"]

    def hud_for_frame(fr: int) -> dict:
        fr_c = max(0, min(n_frames - 1, int(fr)))
        t = fr_c / float(fps)

        # Opening hook: clean reveal at ~0.2s, holds through 3.3s, fades smoothly out by 4.05s
        if t < 0.06:
            hook_alpha = 0.0
        elif t < 0.22:
            u = (t - 0.06) / 0.16
            hook_alpha = u * u * (3.0 - 2.0 * u)
        elif t <= 3.30:
            hook_alpha = 1.0
        elif t < 4.05:
            u = (t - 3.30) / 0.75
            hook_alpha = 1.0 - (u * u * (3.0 - 2.0 * u))
        else:
            hook_alpha = 0.0

        # Floating tabular alignment percentage (exact 100% on unison_frame!)
        coh = float(coherence_hud[fr_c])
        if fr_c == unison_frame or coh >= 0.995:
            pct = 100
        else:
            pct = min(99, max(1, int(round(coh * 100.0))))
        counter_text = f"{pct}%"

        # Borderless accents strictly in the vacated hook slot (Y ~ 298 px, ZERO bezel overlap!):
        banner_text = ""
        banner_rgb = RGB_CYAN
        banner_alpha = 0.0

        if t >= t_unison - 0.10:
            banner_text = "PERFECT UNISON"
            banner_rgb = RGB_GOLD
            banner_alpha = _fade_window(t, t_unison - 0.10, 34.85, fade_in=0.10, fade_out=0.60)
        elif t_sym_2 - 0.35 <= t <= t_sym_2 + 1.15:
            banner_text = "2-WAVE SYMMETRY"
            banner_rgb = RGB_CYAN
            banner_alpha = _fade_window(t, t_sym_2 - 0.35, t_sym_2 + 1.15, fade_in=0.22, fade_out=0.35)
        elif t_sym_3b - 0.35 <= t <= t_sym_3b + 1.05:
            banner_text = "3-STAR SYMMETRY"
            banner_rgb = RGB_ICE
            banner_alpha = _fade_window(t, t_sym_3b - 0.35, t_sym_3b + 1.05, fade_in=0.22, fade_out=0.35)

        return dict(
            minimal=True,
            hook_text=HOOK_TEXT if hook_alpha > 0.02 else "",
            hook_alpha=hook_alpha,
            counter_text=counter_text,
            label_text="ALIGNMENT",
            progress=None,
            banner_text=banner_text,
            banner_rgb=banner_rgb,
            banner_alpha=banner_alpha,
            footer_text="",
            footer_alpha=0.0,
        )

    return hud_for_frame


# ---------------------------------------------------------------------------
# Synthetic 1080x1920 `midnight_jewel` Preview Renderer (Exact 95mm Camera!)
# ---------------------------------------------------------------------------

def _render_synthetic_frame(sim: np.lib.npyio.NpzFile, fr: int, w: int = 1080, h: int = 1920) -> Image.Image:
    """Render geometrically exact 95mm synthetic `midnight_jewel` frame for CPU-only HUD QA."""
    cam_zoom = float(sim["cam_zoom"][fr])
    cam_dist = 12.0 + cam_zoom
    h_world = cam_dist * (36.0 / 95.0)
    px_per_m = h / h_world
    cx = w * 0.5
    cy = h * 0.5 + 0.030 * h

    def w2p(x: float, z: float) -> tuple[float, float]:
        return (cx + x * px_per_m, cy - z * px_per_m)

    # 1) Deep midnight-sapphire architectural matte backdrop (#090E1C with subtle radial vignette)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx - cx) / (w * 0.65)
    dy = (yy - cy) / (h * 0.55)
    vig = np.clip(1.0 - 0.34 * (dx * dx + dy * dy), 0.52, 1.0)
    bg = np.stack([
        np.clip(12.0 * vig + 6.0 * (1.0 - xx / w), 0, 255),
        np.clip(18.0 * vig + 8.0 * (1.0 - yy / h), 0, 255),
        np.clip(34.0 * vig + 10.0 * (1.0 - yy / h), 0, 255),
    ], axis=2).astype(np.uint8)
    img = Image.fromarray(bg, mode="RGB").convert("RGBA")

    r_in = float(sim["bezel_r_in"])
    r_out = float(sim["bezel_r_out"])
    r_tracks = sim["r_tracks"]
    orb_r = sim["orb_r"]
    orb_srgb = sim["orb_srgb"]
    pos = sim["pos"][fr]
    theta = sim["theta"][fr]
    laps = sim["laps"]
    orb_flash = sim["orb_flash"][fr]
    bar_glow = float(sim["bar_glow"][fr])
    u_bloom = float(sim["unison_bloom"][fr])

    # 2) Recessed dial disc + stepped brushed-platinum outer bezel
    dial = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dial)
    ro_px = r_out * px_per_m
    ri_px = r_in * px_per_m
    # Outer shadow glow / recessed groove
    dd.ellipse((cx - ro_px - 18, cy - ro_px - 18, cx + ro_px + 18, cy + ro_px + 18), fill=(4, 7, 16, 220))
    # Brushed platinum bezel ring
    dd.ellipse((cx - ro_px, cy - ro_px, cx + ro_px, cy + ro_px), fill=(154, 168, 194, 255), outline=(228, 236, 250, 255), width=3)
    # Recessed dark sapphire dial plate
    dd.ellipse((cx - ri_px, cy - ri_px, cx + ri_px, cy + ri_px), fill=(6, 10, 22, 255), outline=(74, 104, 152, 255), width=4)

    # 12 o'clock gold bezel chevron
    z_top = (0.5 * (r_in + r_out) + 0.022)
    z_tip = (0.5 * (r_in + r_out) - 0.028)
    dd.polygon([w2p(-0.018, z_top), w2p(0.018, z_top), w2p(0.0, z_tip)], fill=(238, 198, 114, 255))

    # 3) 24 concentric razor-thin brushed-sapphire/platinum circular tracks
    for r_val in r_tracks:
        rp = float(r_val) * px_per_m
        dd.ellipse((cx - rp, cy - rp, cx + rp, cy + rp), outline=(58, 84, 128, 175), width=2)

    # Subtle 6 o'clock meridian hairline
    dd.line([w2p(0.0, -0.14), w2p(0.0, -0.968)], fill=(54, 76, 112, 120), width=2)

    # Center chamfered hub medallion
    hub_px = 0.130 * px_per_m
    dd.ellipse((cx - hub_px, cy - hub_px, cx + hub_px, cy + hub_px), fill=(148, 162, 188, 255), outline=(220, 230, 248, 255), width=2)
    hub_in = 0.086 * px_per_m
    dd.ellipse((cx - hub_in, cy - hub_in, cx + hub_in, cy + hub_in), fill=(26, 38, 66, 255))
    img = Image.alpha_composite(img, dial)

    # 4) Vertical glowing meridian chime bar (12 o'clock) + glow halo
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    p_bar0 = w2p(0.0, 0.11)
    p_bar1 = w2p(0.0, r_in)
    bar_w = int(round(12 + 16 * u_bloom))
    bar_rgb = (
        int(min(255, 240 + 15 * u_bloom)),
        int(min(255, 200 + 48 * u_bloom)),
        int(min(255, 110 + 125 * u_bloom)),
    )
    gd.line([p_bar0, p_bar1], fill=(*bar_rgb, int(min(255, 90 + 145 * bar_glow))), width=bar_w)

    # Center shockwaves
    shock_cols = ((54, 214, 234), (198, 226, 255), (255, 217, 120), (255, 247, 223))
    for s_i in range(sim["shock_active"].shape[1]):
        if int(sim["shock_active"][fr, s_i]) == 1:
            rs_px = float(sim["shock_radius"][fr, s_i]) * px_per_m
            st = float(sim["shock_strength"][fr, s_i])
            scol = shock_cols[int(sim["shock_color_id"][fr, s_i]) % len(shock_cols)]
            a_s = int(min(255, max(0, st / 6.0 * 220)))
            gd.ellipse((cx - rs_px, cy - rs_px, cx + rs_px, cy + rs_px), outline=(*scol, a_s), width=6)

    glow_blur = glow.filter(ImageFilter.GaussianBlur(radius=10))
    img = Image.alpha_composite(img, glow_blur)

    # Crisp foreground meridian bar + trails + 24 luminous jewel orbs
    fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fg)
    fd.line([p_bar0, p_bar1], fill=(224, 185, 107, 255), width=8)
    fd.line([p_bar0, p_bar1], fill=(*bar_rgb, 255), width=3)

    lap_max = float(np.max(laps))
    for k in range(len(r_tracks)):
        rk = float(r_tracks[k])
        th = float(theta[k])
        of = float(orb_flash[k])
        cr, cg, cb = [int(round(float(orb_srgb[k, c]) * 255.0)) for c in range(3)]
        # Mix toward gold-white on strike / unison
        mix_f = min(1.0, of * 0.55 + u_bloom * 0.45)
        mr = int(round(cr + (255 - cr) * mix_f))
        mg = int(round(cg + (247 - cg) * mix_f))
        mb = int(round(cb + (223 - cb) * mix_f))

        # Orbital arc trail behind orb
        arc_rad = 0.24 + 0.26 * (float(laps[k]) / lap_max)
        n_seg = 12
        for j in range(n_seg):
            u0 = j / float(n_seg)
            u1 = (j + 1) / float(n_seg)
            a0 = th + arc_rad * (1.0 - u0)
            a1 = th + arc_rad * (1.0 - u1)
            al = int(min(220, (u1 ** 2.0) * (135 + 85 * of)))
            fd.line(
                [w2p(rk * math.cos(a0), rk * math.sin(a0)), w2p(rk * math.cos(a1), rk * math.sin(a1))],
                fill=(mr, mg, mb, al),
                width=max(2, int(round((2 + 4 * u1)))),
            )

        # Glossy jewel marble
        ox, oz = w2p(float(pos[k, 0]), float(pos[k, 1]))
        rp = float(orb_r[k]) * (1.0 + 0.16 * of) * px_per_m
        fd.ellipse((ox - rp, oz - rp, ox + rp, oz + rp), fill=(mr, mg, mb, 255))
        fd.ellipse((ox - rp * 0.55, oz - rp * 0.55, ox - rp * 0.10, oz - rp * 0.10), fill=(255, 255, 255, 190))

    # Center hub jewel dot
    hj_px = 0.026 * px_per_m
    hj_col = (255, 244, 210, 255) if u_bloom > 0.3 else (54, 214, 234, 255)
    fd.ellipse((cx - hj_px, cy - hj_px, cx + hj_px, cy + hj_px), fill=hj_col)

    img = Image.alpha_composite(img, fg)
    return img.convert("RGB")


def generate_hud_previews(sim_path: Path, out_dir: Path) -> list[Path]:
    """Write 4 synthetic 1080x1920 HUD preview PNGs covering opening, milestones & unison."""
    sim = np.load(str(sim_path))
    fps = int(sim["fps"])
    n_frames = int(sim["n_frames"])
    hud_fn = make_hud_fn(sim)
    out_dir.mkdir(parents=True, exist_ok=True)

    beats = [
        ("hud_01_opening_spiral.png", 30, "Opening Unwinding Spiral + Hook"),
        ("hud_02_2wave.png", int(round(float(sim["t_sym_2"]) * fps)), "2-WAVE Yin-Yang Symmetry"),
        ("hud_03_3star.png", int(round(float(sim["t_sym_3b"]) * fps)), "3-STAR Triangle Symmetry"),
        ("hud_04_perfect_unison.png", int(sim["unison_frame"]), "ALL 24 PERFECT UNISON (100%)"),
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
            f"[sync_2d/hud] Wrote {out_p} (f{fr_c:04d}, t={fr_c/fps:.2f}s) — {desc} | "
            f"hook={cfg['hook_text']!r} lbl={cfg['label_text']!r} cnt={cfg['counter_text']!r} ban={cfg['banner_text']!r}",
            flush=True,
        )
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Minimalist HUD compositor & previewer for sync_2d.")
    parser.add_argument("--preview-hud", action="store_true", help="Write 4 synthetic 1080x1920 HUD preview PNGs.")
    parser.add_argument("args", nargs="*", help="Positional args: [sim.npz out_dir] or <sim.npz> <frames_dir> <audio.wav> <out.mp4>")
    ns = parser.parse_args()

    if ns.preview_hud:
        sim_p = Path(ns.args[0]) if len(ns.args) >= 1 else Path("/home/lm1/88lab/sync_2d/sim.npz")
        out_d = Path(ns.args[1]) if len(ns.args) >= 2 else Path("/home/lm1/88lab/sync_2d/hud_checks")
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
        minimal=True,
    )
    print(f"[sync_2d/hud] Encoded final video -> {out_mp4}", flush=True)


if __name__ == "__main__":
    main()
