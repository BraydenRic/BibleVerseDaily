"""Minimalist Apple/Linear HUD & Upload-Safe H.264 Compositor for `twins_2d` (`travertine_studio`).

Usage:
    # Full encode from rendered Cycles frames + mastered WAV:
    /home/lm1/rifeenv/bin/python hud_encode.py <sim.npz> <frames_dir> <audio.wav> <out.mp4>

    # Generate 3 synthetic 1080x1920 HUD preview PNGs (CPU-only, exact 95mm camera geometry!):
    /home/lm1/rifeenv/bin/python hud_encode.py --preview-hud [sim.npz] [out_dir]

Defaults for --preview-hud:
    sim.npz -> /home/lm1/88lab/twins_2d/sim.npz
    out_dir -> /home/lm1/88lab/twins_2d/hud_checks/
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

THEME = "travertine_studio"
HOOK_TEXT = "Red grows to break it.\nBlue shrinks to escape."

# High-contrast daylight accent RGBs tuned for sunlit travertine_studio cream pills
RGB_RED = (205, 82, 56)       # Terracotta #CD5238
RGB_BLUE = (52, 96, 158)      # Deep Cobalt #34609E
RGB_AMBER = (194, 112, 18)    # Critical Fracture Amber
RGB_CHARCOAL = (38, 43, 52)   # Anodized Titanium Charcoal


def _fade_window(t: float, t0: float, t1: float, fade_in: float = 0.14, fade_out: float = 0.20) -> float:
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
    winner = int(sim["winner"])
    t_intro_end = float(sim["t_intro_end"])
    t_can_fit = float(sim["t_can_fit"])
    t_nm1 = float(sim["t_nm1"])
    t_nm2 = float(sim["t_nm2"])
    t_shatter = float(sim["t_shatter"])
    shatter_frame = int(sim["shatter_frame"])
    blue_margin_ms = float(sim["blue_margin_ms"])

    red_fill = sim["red_fill"]
    blue_gap_ratio = sim["blue_gap_ratio"]
    blue_gap_start = float(blue_gap_ratio[0]) if len(blue_gap_ratio) else 1.63
    red_pct_at_finish = int(round(float(red_fill[min(n_frames - 1, shatter_frame)]) * 100.0))

    def hud_for_frame(fr: int) -> dict:
        fr_c = max(0, min(n_frames - 1, int(fr)))
        t = fr_c / float(fps)
        rf = float(red_fill[fr_c])
        bgr = float(blue_gap_ratio[fr_c])

        # Hook stays crisp across opening + duel, then fades gently after climax so aftermath breathes!
        hook_alpha = 1.0
        if fr_c >= shatter_frame:
            hook_alpha = max(0.0, 1.0 - min(1.0, (t - t_shatter) / 0.24))

        red_pct = 100 if (winner == 1 and fr_c >= shatter_frame) else min(99, int(round(rf * 100.0)))
        blue_pct = int(round(bgr * 100.0))

        # Dual Cards: RED: GROW (XX% RING FILL) vs BLUE: SHRINK (XX% OF GAP WIDTH)
        # Red bar GROWS toward 100% fill; Blue bar SHRINKS visually alongside its diameter!
        ms_s = f"{blue_margin_ms / 1000.0:.2f}s"
        if winner == 1 and fr_c >= shatter_frame:
            red_stat = "RING SHATTERED!"
        else:
            red_stat = "RING FILL"

        if winner == 2 and fr_c >= shatter_frame:
            blue_stat = "ESCAPED THE GAP!"
        elif winner == 1 and fr_c >= shatter_frame:
            blue_stat = f"{ms_s} TOO LATE"
        elif bgr < 1.0:
            blue_stat = "OF GAP · CAN FIT!"
        else:
            blue_stat = "OF GAP WIDTH"

        duel_cards = (
            {
                "name": "RED: GROW",
                "rgb": RGB_RED,
                "hp_text": f"{red_pct}%",
                "hp_frac": min(1.0, rf if fr_c < shatter_frame else (1.0 if winner == 1 else rf)),
                "stat_text": red_stat,
            },
            {
                "name": "BLUE: SHRINK",
                "rgb": RGB_BLUE,
                "hp_text": f"{blue_pct}%",
                "hp_frac": max(0.08, min(1.0, bgr / max(1.0, blue_gap_start))),
                "stat_text": blue_stat,
            },
        )

        # Mutually exclusive narrative tension banners (Y = 492..536, 16px cleanly below duel_cards!)
        banner_text = ""
        banner_rgb = RGB_CHARCOAL
        banner_alpha = 0.0

        if t < t_intro_end - 0.06:
            banner_text = "TEAM RED OR TEAM BLUE?"
            banner_rgb = RGB_CHARCOAL
            banner_alpha = _fade_window(t, 0.04, t_intro_end - 0.06, fade_in=0.16, fade_out=0.18)
        elif fr_c >= shatter_frame:
            if winner == 1:
                ms_s = f"{blue_margin_ms / 1000.0:.2f}s"
                banner_text = f"BLUE WAS {ms_s} FROM ESCAPING"
                banner_rgb = RGB_RED
                banner_alpha = min(1.0, (t - t_shatter) / 0.22)
            else:
                banner_text = f"ESCAPED WITH RED AT {red_pct_at_finish}%!"
                banner_rgb = RGB_BLUE
                banner_alpha = min(1.0, (t - t_shatter) / 0.22)
        elif rf >= 0.94:
            banner_text = f"RED AT {red_pct}%!"
            banner_rgb = RGB_AMBER if red_pct < 98 else RGB_RED
            base_a = min(1.0, (rf - 0.94) / 0.025)
            pulse = 0.86 + 0.14 * math.sin(2.0 * math.pi * 4.5 * t)
            banner_alpha = base_a * pulse
        elif t_nm2 - 0.04 <= t <= t_nm2 + 1.35:
            banner_text = "SO CLOSE!"
            banner_rgb = RGB_BLUE
            banner_alpha = _fade_window(t, t_nm2 - 0.04, t_nm2 + 1.35, fade_in=0.08, fade_out=0.22)
        elif t_nm1 - 0.04 <= t <= t_nm1 + 1.30:
            banner_text = "SO CLOSE!"
            banner_rgb = RGB_BLUE
            banner_alpha = _fade_window(t, t_nm1 - 0.04, t_nm1 + 1.30, fade_in=0.08, fade_out=0.22)
        elif t_can_fit - 0.02 <= t <= t_can_fit + 1.60:
            banner_text = "BLUE CAN FIT NOW!"
            banner_rgb = RGB_BLUE
            banner_alpha = _fade_window(t, t_can_fit - 0.02, t_can_fit + 1.60, fade_in=0.10, fade_out=0.24)

        # Clean Winner Footer Pill (Y = 1442..1496, strictly above TikTok/IG caption block!)
        footer_text = ""
        footer_alpha = 0.0
        if fr_c >= shatter_frame:
            footer_text = "RED SHATTERS IT!" if winner == 1 else f"BLUE ESCAPES AT {red_pct_at_finish}%!"
            footer_alpha = min(1.0, max(0.0, (t - t_shatter - 0.06) / 0.26))
            banner_rgb = RGB_RED if winner == 1 else RGB_BLUE

        return dict(
            hook_text=HOOK_TEXT,
            hook_alpha=hook_alpha,
            duel_cards=duel_cards,
            banner_text=banner_text,
            banner_rgb=banner_rgb,
            banner_alpha=banner_alpha,
            footer_text=footer_text,
            footer_alpha=footer_alpha,
        )

    return hud_for_frame


# ---------------------------------------------------------------------------
# Synthetic 1080x1920 Travertine Studio Preview Renderer (Exact 95mm Camera!)
# ---------------------------------------------------------------------------

def _draw_glossy_marble(
    img: Image.Image,
    bpx: float,
    bpy_: float,
    r_px: float,
    base_rgb: tuple[int, int, int],
    mid_rgb: tuple[int, int, int],
    hi_rgb: tuple[int, int, int],
) -> Image.Image:
    orb = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(orb)
    od.ellipse((bpx - r_px, bpy_ - r_px, bpx + r_px, bpy_ + r_px), fill=(*base_rgb, 255))
    od.ellipse(
        (bpx - r_px * 0.72, bpy_ - r_px * 0.76, bpx + r_px * 0.35, bpy_ + r_px * 0.30),
        fill=(*mid_rgb, 115),
    )
    od.ellipse(
        (bpx - r_px * 0.56, bpy_ - r_px * 0.60, bpx - r_px * 0.14, bpy_ - r_px * 0.18),
        fill=(*hi_rgb, 165),
    )
    return Image.alpha_composite(img, orb)


def _render_synthetic_frame(sim: np.lib.npyio.NpzFile, fr: int, w: int = 1080, h: int = 1920) -> Image.Image:
    """Render an exact 95mm camera-projected synthetic `travertine_studio` frame for HUD QA."""
    H_WORLD = 12.0 * (36.0 / 95.0)       # 4.54737 m vertical span
    px_per_m = h / H_WORLD               # 422.222 px/m
    cx = w * 0.5
    cy = h * 0.5 + 0.030 * h             # shift_y=+0.030 moves z=0 down by 57.6 px -> cy=1017.6 px

    def w2p(x: float, z: float) -> tuple[float, float]:
        return (cx + x * px_per_m, cy - z * px_per_m)

    # 1) Sunlit Roman travertine stone gradient backdrop (#EAE3D7 -> #DDD4C5)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = 0.55 * (xx / w) + 0.45 * (yy / h)
    r_ch = 236.0 - 15.0 * u
    g_ch = 229.0 - 17.0 * u
    b_ch = 217.0 - 19.0 * u
    rng = np.random.default_rng(77 + fr)
    grain = rng.normal(0.0, 1.3, (h, w)).astype(np.float32)
    bg = np.stack([
        np.clip(r_ch + grain, 0, 255),
        np.clip(g_ch + grain, 0, 255),
        np.clip(b_ch + grain, 0, 255),
    ], axis=2).astype(np.uint8)
    img = Image.fromarray(bg, mode="RGB").convert("RGBA")

    sh_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh_draw = ImageDraw.Draw(sh_layer)
    sh_dx, sh_dy = 22.0, 26.0

    r_in = float(sim["r_in"])
    r_out = float(sim["r_out"])
    gap_deg = float(sim["gap_deg"])
    winner = int(sim["winner"])
    shatter_frame = int(sim["shatter_frame"])

    # 2) Recessed Roman travertine circular groove on backplate
    groove_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(groove_layer)
    r_g = 1.00 * px_per_m
    g_draw.ellipse((cx - r_g, cy - r_g, cx + r_g, cy + r_g), outline=(194, 182, 165, 220), width=int(round(0.090 * px_per_m)))
    img = Image.alpha_composite(img, groove_layer)

    def arc_polygon(a0_rad: float, a1_rad: float, rin: float, rout: float, ox: float = 0.0, oz: float = 0.0, steps: int = 120):
        outer = [w2p(ox + rout * math.cos(a), oz + rout * math.sin(a)) for a in np.linspace(a0_rad, a1_rad, steps)]
        inner = [w2p(ox + rin * math.cos(a), oz + rin * math.sin(a)) for a in np.linspace(a1_rad, a0_rad, steps)]
        return outer + inner

    fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(fg)

    # 3) Main Dark-Titanium C-Ring (16° Gap) OR 12 Shattered Titanium Arc Segments!
    shattered_now = (winner == 1) and (fr >= shatter_frame)
    if not shattered_now:
        rang = float(sim["ring_ang"][fr])
        jx, jz = float(sim["ring_jitter"][fr, 0]), float(sim["ring_jitter"][fr, 1])
        stress = float(sim["ring_stress"][fr])
        a0 = rang + math.radians(gap_deg * 0.5)
        a1 = rang + math.radians(360.0 - gap_deg * 0.5)
        poly = arc_polygon(a0, a1, r_in, r_out, jx, jz, steps=120)
        sh_draw.polygon([(px + sh_dx, py + sh_dy) for px, py in poly], fill=(55, 48, 40, 72))
        draw.polygon(poly, fill=(43, 48, 56, 255), outline=(98, 107, 120, 255))
        if stress > 0.10:
            c_alpha = int(min(255, stress * 255))
            for ang_d in sim["shard_split_deg"]:
                aa = rang + math.radians(float(ang_d))
                p0 = w2p(jx + (r_in + 0.005) * math.cos(aa), jz + (r_in + 0.005) * math.sin(aa))
                p1 = w2p(jx + (r_out - 0.005) * math.cos(aa), jz + (r_out - 0.005) * math.sin(aa))
                draw.line([p0, p1], fill=(255, 178, 66, c_alpha), width=4)
    else:
        for k in range(len(sim["shard_a0_deg"])):
            a0_l = math.radians(float(sim["shard_a0_deg"][k]))
            a1_l = math.radians(float(sim["shard_a1_deg"][k]))
            cxl, czl = float(sim["shard_centroid_local"][k, 0]), float(sim["shard_centroid_local"][k, 1])
            px_w, _, pz_w = [float(v) for v in sim["shard_pos"][fr, k]]
            ry = float(sim["shard_rot"][fr, k, 1])
            rot_xz = -ry
            ca, sa = math.cos(rot_xz), math.sin(rot_xz)
            pts_o, pts_i = [], []
            for a in np.linspace(a0_l, a1_l, 18):
                lx_o, lz_o = r_out * math.cos(a) - cxl, r_out * math.sin(a) - czl
                lx_i, lz_i = r_in * math.cos(a) - cxl, r_in * math.sin(a) - czl
                pts_o.append(w2p(px_w + lx_o * ca - lz_o * sa, pz_w + lx_o * sa + lz_o * ca))
                pts_i.append(w2p(px_w + lx_i * ca - lz_i * sa, pz_w + lx_i * sa + lz_i * ca))
            poly = pts_o + pts_i[::-1]
            sh_draw.polygon([(x + sh_dx, y + sh_dy) for x, y in poly], fill=(55, 48, 40, 62))
            draw.polygon(poly, fill=(43, 48, 56, 255), outline=(104, 114, 128, 255))

    # 4) Shadows + Glossy Twin Ceramic Marbles (Terracotta RED + Cobalt BLUE!)
    rx, rz = float(sim["red_pos"][fr, 0]), float(sim["red_pos"][fr, 1])
    rr = float(sim["red_rad"][fr])
    rpx, rpy_ = w2p(rx, rz)
    rr_px = rr * px_per_m

    bx, bz = float(sim["blue_pos"][fr, 0]), float(sim["blue_pos"][fr, 1])
    br = float(sim["blue_rad"][fr])
    bpx, bpy_ = w2p(bx, bz)
    br_px = br * px_per_m

    sh_draw.ellipse((rpx - rr_px + sh_dx, rpy_ - rr_px + sh_dy, rpx + rr_px + sh_dx, rpy_ + rr_px + sh_dy), fill=(62, 46, 36, 76))
    sh_draw.ellipse((bpx - br_px + sh_dx, bpy_ - br_px + sh_dy, bpx + br_px + sh_dx, bpy_ + br_px + sh_dy), fill=(36, 48, 66, 76))
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(radius=14))
    img = Image.alpha_composite(img, sh_layer)
    img = Image.alpha_composite(img, fg)

    img = _draw_glossy_marble(img, rpx, rpy_, rr_px, (217, 99, 74), (235, 130, 102), (255, 236, 224))
    img = _draw_glossy_marble(img, bpx, bpy_, br_px, (71, 110, 164), (108, 150, 206), (230, 242, 255))
    return img.convert("RGB")


def generate_hud_previews(sim_path: Path, out_dir: Path) -> list[Path]:
    """Write 3 synthetic 1080x1920 HUD preview PNGs covering Intro, 99% Climax, and Shatter Finale."""
    sim = np.load(str(sim_path))
    fps = int(sim["fps"])
    n_frames = int(sim["n_frames"])
    shatter_frame = int(sim["shatter_frame"])
    hud_fn = make_hud_fn(sim)
    out_dir.mkdir(parents=True, exist_ok=True)

    beats = [
        ("hud_01_intro.png", 60, "Opening 2.0s Lock-In Hold (Identical Twins + Dual Cards)"),
        ("hud_02_climax_99pct.png", max(0, shatter_frame - 2), "0.28x Climax: Red 99% + Blue HALFWAY OUT Gap!"),
        ("hud_03_shatter_winner.png", min(n_frames - 1, shatter_frame + 28), "Aftermath: 12 Titanium Shards + Winner Footer"),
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
        dc = cfg["duel_cards"]
        print(
            f"[twins_2d/hud] Wrote {out_p} (f{fr_c:04d}, t={fr_c/fps:.2f}s) — {desc} | "
            f"RED={dc[0]['hp_text']} ({dc[0]['stat_text']}) | BLUE={dc[1]['hp_text']} ({dc[1]['stat_text']}) | "
            f"ban={cfg['banner_text']!r} ft={cfg['footer_text']!r}",
            flush=True,
        )
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="HUD compositor & previewer for twins_2d.")
    parser.add_argument("--preview-hud", action="store_true", help="Write 3 synthetic 1080x1920 HUD preview PNGs.")
    parser.add_argument("args", nargs="*", help="Positional args: [sim.npz out_dir] or [sim.npz frames_dir audio.wav out.mp4]")
    ns = parser.parse_args()

    if ns.preview_hud:
        sim_p = Path(ns.args[0]) if len(ns.args) >= 1 else Path("/home/lm1/88lab/twins_2d/sim.npz")
        out_d = Path(ns.args[1]) if len(ns.args) >= 2 else Path("/home/lm1/88lab/twins_2d/hud_checks")
        generate_hud_previews(sim_p, out_d)
        return

    if len(ns.args) < 4:
        parser.error("Full encode requires: <sim.npz> <frames_dir> <audio.wav> <out.mp4>")
    sim_p, frames_d, audio_p, out_mp4 = Path(ns.args[0]), Path(ns.args[1]), Path(ns.args[2]), Path(ns.args[3])
    sim = np.load(str(sim_p))
    hud_fn = make_hud_fn(sim)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    ehud.encode_with_hud(
        frame_dir=frames_d,
        audio_wav=audio_p,
        out_mp4=out_mp4,
        n_frames=int(sim["n_frames"]),
        fps=int(sim["fps"]),
        theme_name=THEME,
        hud_fn=hud_fn,
    )
    print(f"[twins_2d/hud] Encoded final video -> {out_mp4}", flush=True)


if __name__ == "__main__":
    main()
