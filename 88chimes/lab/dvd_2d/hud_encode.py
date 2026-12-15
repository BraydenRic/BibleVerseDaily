"""Minimalist Apple/Linear HUD & Upload-Safe H.264 Compositor for `dvd_2d` (`obsidian_gold`).

Usage:
    # Full encode from rendered Cycles frames + mastered WAV:
    ~/rifeenv/bin/python hud_encode.py <sim.npz> <frames_dir> <audio.wav> <out.mp4>

    # Generate 3 synthetic 1080x1920 HUD preview PNGs (CPU-only, exact 95mm camera geometry!):
    ~/rifeenv/bin/python hud_encode.py --preview-hud [sim.npz] [out_dir]

Defaults for --preview-hud:
    sim.npz -> /home/lm1/88lab/dvd_2d/sim.npz
    out_dir -> /home/lm1/88lab/dvd_2d/hud_checks/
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

THEME = "obsidian_gold"
HOOK_TEXT = "Wait for the exact corner hit"

# Curated `obsidian_gold` high-contrast luxury HUD accents
RGB_AMBER = (255, 182, 77)
RGB_CORAL = (255, 134, 82)
RGB_ROSE = (255, 84, 112)
RGB_GOLD = (255, 224, 138)


def _fade_window(t: float, t0: float, t1: float, fade_in: float = 0.12, fade_out: float = 0.22) -> float:
    if t < t0 or t > t1:
        return 0.0
    a_in = min(1.0, (t - t0) / max(fade_in, 1e-4))
    a_out = min(1.0, (t1 - t) / max(fade_out, 1e-4))
    u = min(a_in, a_out)
    return u * u * (3.0 - 2.0 * u)


def make_hud_fn(sim: np.lib.npyio.NpzFile):
    """Build frame-exact HUD configuration callback for `elevated_hud.overlay_clean_hud`."""
    fps = int(sim["fps"])
    n_frames = int(sim["n_frames"])
    t_nm1 = float(sim["t_nm1"])
    t_nm2 = float(sim["t_nm2"])
    t_nm3 = float(sim["t_nm3"])
    t_corner = float(sim["t_corner"])
    corner_frame = int(sim["corner_frame"])
    total_bounces = max(1, len(sim["hit_t"]))

    bounce_count = sim["bounce_count"]
    closest_miss_mm = sim["closest_miss_mm"]

    def hud_for_frame(fr: int) -> dict:
        fr_c = max(0, min(n_frames - 1, int(fr)))
        t = fr_c / float(fps)
        cnt = int(bounce_count[fr_c])
        miss_mm = float(closest_miss_mm[fr_c])

        # Hook stays razor-crisp through all 3 near-misses, then fades softly on exact corner hit!
        hook_alpha = 1.0
        if fr_c >= corner_frame:
            hook_alpha = max(0.0, 1.0 - min(1.0, (t - t_corner) / 0.22))

        # Compact watch-complication label (includes live BOUNCE count!) + pure tabular numeral counter
        # Keeping unit "(MM)" in the label avoids elevated_hud's narrow punct_adv on wide letters.
        if cnt == 0 or miss_mm < 0.0:
            label_text = "CLOSEST MISS (MM)"
            counter_text = "--"
            progress = 0.02
        elif fr_c >= corner_frame:
            label_text = f"CLOSEST MISS (MM)  ·  #{cnt}"
            counter_text = "0.00"
            progress = 1.0
        else:
            label_text = f"CLOSEST MISS (MM)  ·  #{cnt}"
            counter_text = f"{miss_mm:.1f}"
            # Smoothly combine bounce progression + logarithmic closeness surge (peaks ~0.95 at 0.4 mm!)
            b_prog = cnt / float(total_bounces)
            tight_prog = max(0.0, min(1.0, 1.0 - math.log1p(miss_mm) / math.log1p(78.0)))
            progress = min(0.96, 0.35 * b_prog + 0.65 * tight_prog)

        # Escalating Gambling Near-Miss & Victory Banners (mutually exclusive priority!)
        banner_text = ""
        banner_rgb = RGB_GOLD
        banner_alpha = 0.0

        if fr_c >= corner_frame:
            banner_text = "0.00 MM — EXACT CORNER HIT"
            banner_rgb = RGB_GOLD
            banner_alpha = min(1.0, (t - t_corner) / 0.18)
        elif t_nm3 - 0.04 <= t <= t_nm3 + 1.95:
            banner_text = "0.4 MM — NO WAY"
            banner_rgb = RGB_ROSE
            banner_alpha = _fade_window(t, t_nm3 - 0.04, t_nm3 + 1.95, fade_in=0.10, fade_out=0.25)
        elif t_nm2 - 0.04 <= t <= t_nm2 + 1.65:
            banner_text = "1.4 MM — SO CLOSE"
            banner_rgb = RGB_CORAL
            banner_alpha = _fade_window(t, t_nm2 - 0.04, t_nm2 + 1.65, fade_in=0.10, fade_out=0.24)
        elif t_nm1 - 0.04 <= t <= t_nm1 + 1.55:
            banner_text = "4.2 MM — MISSED"
            banner_rgb = RGB_AMBER
            banner_alpha = _fade_window(t, t_nm1 - 0.04, t_nm1 + 1.55, fade_in=0.10, fade_out=0.24)

        # Victory Footer Pill strictly above TikTok/IG caption block (Y = 1442 px)
        footer_text = ""
        footer_alpha = 0.0
        if fr_c >= corner_frame:
            footer_text = "EXACT CORNER HIT"
            footer_alpha = min(1.0, max(0.0, (t - t_corner - 0.08) / 0.28))

        return dict(
            hook_text=HOOK_TEXT,
            hook_alpha=hook_alpha,
            counter_text=counter_text,
            label_text=label_text,
            progress=progress,
            banner_text=banner_text,
            banner_rgb=banner_rgb,
            banner_alpha=banner_alpha,
            footer_text=footer_text,
            footer_alpha=footer_alpha,
        )

    return hud_for_frame


# ---------------------------------------------------------------------------
# Synthetic 1080x1920 Obsidian-Gold Studio Preview Renderer (Exact 95mm Camera!)
# ---------------------------------------------------------------------------

def _render_synthetic_frame(sim: np.lib.npyio.NpzFile, fr: int, w: int = 1080, h: int = 1920) -> Image.Image:
    """Render a geometrically exact 95mm synthetic `obsidian_gold` preview backdrop for HUD QA."""
    H_WORLD = 12.0 * (36.0 / 95.0)       # 4.54737 m vertical span at y=0
    px_per_m = h / H_WORLD               # 422.222 px/m
    cx = w * 0.5
    cy = h * 0.5 + 0.030 * h             # shift_y=+0.030 -> cy=1017.6 px

    def w2p(x: float, z: float) -> tuple[float, float]:
        return (cx + x * px_per_m, cy - z * px_per_m)

    # 1) Honed matte obsidian architectural stage backdrop with soft top-left studio falloff
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u_grad = 0.55 * (xx / w) + 0.45 * (yy / h)
    r_ch = 21.0 - 9.0 * u_grad
    g_ch = 25.0 - 11.0 * u_grad
    b_ch = 34.0 - 14.0 * u_grad
    rng = np.random.default_rng(88 + fr)
    grain = rng.normal(0.0, 1.1, (h, w)).astype(np.float32)
    bg = np.stack(
        [np.clip(r_ch + grain, 0, 255), np.clip(g_ch + grain, 0, 255), np.clip(b_ch + grain, 0, 255)],
        axis=2,
    ).astype(np.uint8)
    img = Image.fromarray(bg, mode="RGB").convert("RGBA")

    arena_w = float(sim["arena_w"])
    arena_h = float(sim["arena_h"])
    puck_w = float(sim["puck_w"])
    puck_h = float(sim["puck_h"])
    hw, hh = 0.5 * arena_w, 0.5 * arena_h
    border = 0.058

    # 2) Recessed obsidian groove + interior tray bed
    stage_l = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stage_l)
    gx0, gy0 = w2p(-hw - 0.096, hh + 0.096)
    gx1, gy1 = w2p(hw + 0.096, -hh - 0.096)
    sd.rounded_rectangle((gx0, gy0, gx1, gy1), radius=10, fill=(6, 8, 12, 235), outline=(28, 33, 44, 150), width=2)
    ix0, iy0 = w2p(-hw, hh)
    ix1, iy1 = w2p(hw, -hh)
    sd.rectangle((ix0, iy0, ix1, iy1), fill=(7, 9, 14, 255))
    img = Image.alpha_composite(img, stage_l)

    # 3) Delicate Fading Luminous Geometric Trail Ribbon
    trail_l = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    td = ImageDraw.Draw(trail_l)
    t_pts = sim["trail_pts"][fr]
    t_rgb = sim["trail_rgb"][fr]
    t_alp = sim["trail_alpha"][fr]
    n_pts = len(t_pts)
    for k in range(n_pts - 1):
        a = 0.5 * (float(t_alp[k]) + float(t_alp[k + 1]))
        if a <= 0.015:
            continue
        p0 = w2p(float(t_pts[k, 0]), float(t_pts[k, 1]))
        p1 = w2p(float(t_pts[k + 1, 0]), float(t_pts[k + 1, 1]))
        c = (0.5 * (t_rgb[k] + t_rgb[k + 1]) * 255.0).astype(int)
        u_pos = (k + 0.5) / float(n_pts - 1)
        lw = max(2, int(round(2.0 + 4.5 * u_pos)))
        td.line([p0, p1], fill=(int(c[0]), int(c[1]), int(c[2]), int(min(255, a * 235))), width=lw)
    img = Image.alpha_composite(img, trail_l)

    # 4) 4 Independent 45-deg Mitered 18k Champagne-Gold Bezel Rails + Corner Calipers & Jewel Pins
    rail_l = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rail_l)
    r_fl = sim["rail_flash"][fr]
    rail_polys = [
        [(-hw, -hh), (-hw, hh), (-hw - border, hh + border), (-hw - border, -hh - border)],  # L
        [(hw, -hh), (hw + border, -hh - border), (hw + border, hh + border), (hw, hh)],      # R
        [(-hw, -hh), (-hw - border, -hh - border), (hw + border, -hh - border), (hw, -hh)],  # B
        [(-hw, hh), (hw, hh), (hw + border, hh + border), (-hw - border, hh + border)],      # T
    ]
    base_gold = np.array([220.0, 184.0, 108.0])
    blaze_gold = np.array([255.0, 236.0, 168.0])
    for wi, poly_w in enumerate(rail_polys):
        fl = min(1.0, float(r_fl[wi]) * 0.65)
        col = (base_gold * (1.0 - fl) + blaze_gold * fl).astype(int)
        poly_px = [w2p(x, z) for x, z in poly_w]
        rd.polygon(poly_px, fill=(int(col[0]), int(col[1]), int(col[2]), 255), outline=(246, 224, 178, 255))

    # 4 Corner Target Calipers & Glowing Jewel Pins
    c_gl = sim["corner_glow"][fr]
    for ci, (sx, sz) in enumerate(((-1.0, -1.0), (1.0, -1.0), (-1.0, 1.0), (1.0, 1.0))):
        px_p, py_p = w2p(sx * (hw + 0.029), sz * (hh + 0.029))
        cg = min(1.0, float(c_gl[ci]) * 0.55)
        pr = 7
        pin_c = (int(228 + 27 * cg), int(190 + 58 * cg), int(112 + 95 * cg), 255)
        rd.ellipse((px_p - pr, py_p - pr, px_p + pr, py_p + pr), fill=pin_c, outline=(255, 244, 210, 255))
        # Crisp L-shaped target ticks near inner 90-deg corner
        t0 = w2p(sx * hw, sz * (hh + 0.011))
        t1 = w2p(sx * (hw - 0.068), sz * (hh + 0.011))
        t2 = w2p(sx * (hw + 0.011), sz * hh)
        t3 = w2p(sx * (hw + 0.011), sz * (hh - 0.068))
        rd.line([t0, t1], fill=(252, 236, 194, 235), width=3)
        rd.line([t2, t3], fill=(252, 236, 194, 235), width=3)
    img = Image.alpha_composite(img, rail_l)

    # 5) Hero Chamfered Anodized-Metal & Luminous-Glass Puck
    px_w, pz_w = float(sim["puck_pos"][fr, 0]), float(sim["puck_pos"][fr, 1])
    sq_x, sq_z = float(sim["puck_squash"][fr, 0]), float(sim["puck_squash"][fr, 1])
    p_rgb = (sim["puck_rgb"][fr] * 255.0).astype(int)
    p_cx, p_cy = w2p(px_w, pz_w)
    pw_px = 0.5 * puck_w * sq_x * px_per_m
    ph_px = 0.5 * puck_h * sq_z * px_per_m

    # Soft contact shadow down-right
    sh_l = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh_l).rounded_rectangle(
        (p_cx - pw_px + 10, p_cy - ph_px + 12, p_cx + pw_px + 10, p_cy + ph_px + 12),
        radius=12, fill=(0, 0, 0, 145),
    )
    sh_l = sh_l.filter(ImageFilter.GaussianBlur(radius=8))
    img = Image.alpha_composite(img, sh_l)

    pk_l = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pk_l)
    # Dark titanium body
    pd.rounded_rectangle(
        (p_cx - pw_px, p_cy - ph_px, p_cx + pw_px, p_cy + ph_px),
        radius=12, fill=(32, 38, 50, 255), outline=(105, 118, 142, 255), width=2,
    )
    # 18k gold inner bezel collar
    pd.rounded_rectangle(
        (p_cx - pw_px * 0.88, p_cy - ph_px * 0.82, p_cx + pw_px * 0.88, p_cy + ph_px * 0.82),
        radius=9, fill=(int(p_rgb[0]), int(p_rgb[1]), int(p_rgb[2]), 245), outline=(232, 198, 128, 255), width=3,
    )
    # Gleaming inner center optical stripe
    sw, sh_s = pw_px * 0.55, ph_px * 0.14
    pd.rounded_rectangle(
        (p_cx - sw, p_cy - sh_s, p_cx + sw, p_cy + sh_s),
        radius=5, fill=(min(255, int(p_rgb[0] * 0.45 + 145)), min(255, int(p_rgb[1] * 0.45 + 145)), min(255, int(p_rgb[2] * 0.45 + 145)), 255),
    )
    img = Image.alpha_composite(img, pk_l)

    # 6) Active Shockwaves & Micro-Sparks
    fx_l = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fx_l)
    pal_srgb = sim["palette_srgb"]
    for k in range(sim["wave_rad"].shape[1]):
        rad = float(sim["wave_rad"][fr, k])
        alp = float(sim["wave_alpha"][fr, k])
        if rad > 0.005 and alp > 0.02:
            wx, wz = float(sim["wave_pos"][fr, k, 0]), float(sim["wave_pos"][fr, k, 1])
            wpx, wpy = w2p(wx, wz)
            rpx = rad * px_per_m
            c = (pal_srgb[int(sim["wave_col"][fr, k])] * 255.0).astype(int)
            fd.ellipse(
                (wpx - rpx, wpy - rpx, wpx + rpx, wpy + rpx),
                outline=(int(c[0]), int(c[1]), int(c[2]), int(min(255, alp * 210))),
                width=4,
            )
    for k in range(sim["spark_rad"].shape[1]):
        rad = float(sim["spark_rad"][fr, k])
        alp = float(sim["spark_alpha"][fr, k])
        if rad > 0.001 and alp > 0.03:
            sx, _, sz = [float(v) for v in sim["spark_pos"][fr, k]]
            spx, spy = w2p(sx, sz)
            rpx = max(2.0, rad * px_per_m)
            c = (pal_srgb[int(sim["spark_col"][fr, k])] * 255.0).astype(int)
            fd.ellipse(
                (spx - rpx, spy - rpx, spx + rpx, spy + rpx),
                fill=(int(c[0]), int(c[1]), int(c[2]), int(min(255, alp * 245))),
            )
    img = Image.alpha_composite(img, fx_l)
    return img.convert("RGB")


def generate_hud_previews(sim_path: Path, out_dir: Path) -> list[Path]:
    """Write 3 synthetic 1080x1920 HUD preview PNGs covering near-misses + exact corner hit."""
    sim = np.load(str(sim_path))
    fps = int(sim["fps"])
    hud_fn = make_hud_fn(sim)
    out_dir.mkdir(parents=True, exist_ok=True)

    t_nm1 = float(sim["t_nm1"])
    t_nm3 = float(sim["t_nm3"])
    t_corner = float(sim["t_corner"])

    beats = [
        ("hud_01_nm1_4p2mm.png", int(round((t_nm1 + 0.20) * fps)), "NM1 ('4.2 MM — MISSED')"),
        ("hud_02_nm3_0p4mm.png", int(round((t_nm3 + 0.22) * fps)), "NM3 Peak Torture ('0.4 MM — NO WAY')"),
        ("hud_03_exact_corner_hit.png", int(round((t_corner + 0.30) * fps)), "EXACT 0.00 MM CORNER HIT + Footer"),
    ]

    written: list[Path] = []
    for fname, fr, desc in beats:
        fr_c = max(0, min(int(sim["n_frames"]) - 1, fr))
        base = _render_synthetic_frame(sim, fr_c)
        cfg = hud_fn(fr_c)
        comp = ehud.overlay_clean_hud(base, theme_name=THEME, **cfg)
        out_p = out_dir / fname
        comp.save(str(out_p))
        written.append(out_p)
        print(
            f"[dvd_2d/hud] Wrote {out_p} (f{fr_c:04d}, t={fr_c/fps:.2f}s) — {desc} | "
            f"label={cfg['label_text']!r} cnt={cfg['counter_text']!r} ban={cfg['banner_text']!r} ft={cfg['footer_text']!r}",
            flush=True,
        )
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="HUD compositor & previewer for dvd_2d.")
    parser.add_argument("--preview-hud", action="store_true", help="Write 3 synthetic 1080x1920 HUD preview PNGs.")
    parser.add_argument("args", nargs="*", help="[sim.npz out_dir] or [sim.npz frames_dir audio.wav out.mp4]")
    ns = parser.parse_args()

    if ns.preview_hud:
        sim_p = Path(ns.args[0]) if len(ns.args) >= 1 else Path("/home/lm1/88lab/dvd_2d/sim.npz")
        out_d = Path(ns.args[1]) if len(ns.args) >= 2 else Path("/home/lm1/88lab/dvd_2d/hud_checks")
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
    print(f"[dvd_2d/hud] Encoded final video -> {out_mp4}", flush=True)


if __name__ == "__main__":
    main()
