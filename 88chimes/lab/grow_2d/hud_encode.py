"""Minimalist Apple/Linear HUD & Upload-Safe H.264 Compositor for `grow_2d` (`travertine_studio`).

Usage:
    # Full encode from rendered Cycles frames + mastered WAV:
    ~/rifeenv/bin/python hud_encode.py <sim.npz> <frames_dir> <audio.wav> <out.mp4>

    # Generate 3 synthetic 1080x1920 HUD preview PNGs (CPU-only, exact 95mm camera geometry!):
    ~/rifeenv/bin/python hud_encode.py --preview-hud [sim.npz] [out_dir]

Defaults for --preview-hud:
    sim.npz -> /home/lm1/88lab/grow_2d/sim.npz
    out_dir -> /home/lm1/88lab/grow_2d/hud_checks/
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
HOOK_TEXT = "Every bounce it grows —\ncan it escape?"

# High-contrast daylight accent RGBs tuned for warm cream travertine HUD pills
RGB_TERRA = (205, 82, 56)
RGB_CRIMSON = (186, 48, 36)
RGB_AMBER = (188, 108, 18)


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
    t_nm1 = float(sim["t_nm1"])
    t_nm2 = float(sim["t_nm2"])
    t_wedge_hit = float(sim["t_wedge_hit"])
    t_wedge_pop = float(sim["t_wedge_pop"])
    t_shatter = float(sim["t_shatter"])
    shatter_frame = int(sim["shatter_frame"])

    hud_mode = sim["hud_mode"]
    hud_gap_ratio = sim["hud_gap_ratio"]
    hud_ring_fill = sim["hud_ring_fill"]

    def hud_for_frame(fr: int) -> dict:
        fr_c = max(0, min(n_frames - 1, int(fr)))
        t = fr_c / float(fps)
        mode = int(hud_mode[fr_c])
        gap_r = float(hud_gap_ratio[fr_c])
        fill_r = float(hud_ring_fill[fr_c])

        # Hook stays crisp across Acts 1-3, then fades cleanly on shatter so climax breathes!
        hook_alpha = 1.0
        if fr_c >= shatter_frame:
            hook_alpha = max(0.0, 1.0 - min(1.0, (t - t_shatter) / 0.22))

        # Telemetry counter + hairline bar: GAP RATIO -> flips after wedge pop to RING FILL!
        # Note: insert a single space before '%' so elevated_hud's narrow punct_adv never overlaps!
        if mode == 0:
            label_text = "GAP RATIO"
            pct = int(round(gap_r * 100.0))
            counter_text = f"{pct} %"
            progress = min(1.0, gap_r)
        elif mode == 1:
            label_text = "RING FILL"
            pct = min(99, int(round(fill_r * 100.0)))
            counter_text = f"{pct} %"
            progress = min(0.995, fill_r)
        else:
            label_text = "RING FILL"
            counter_text = "100 %"
            progress = 1.0

        # Narrative tension & twist banners (mutually exclusive priority!)
        banner_text = ""
        banner_rgb = RGB_TERRA
        banner_alpha = 0.0

        # 1) Post-Shatter triumph banner
        if fr_c >= shatter_frame:
            banner_text = "100% — SHATTERED"
            banner_rgb = RGB_TERRA
            banner_alpha = min(1.0, (t - t_shatter) / 0.20)
        # 2) Claustrophobic Peak: PRESSURE CRITICAL (fill >= 84% up to shatter)
        elif mode == 1 and fill_r >= 0.84:
            banner_text = "PRESSURE CRITICAL"
            banner_rgb = RGB_AMBER
            # Subtle urgent breathing pulse as fill approaches 99.4%
            base_a = min(1.0, (fill_r - 0.84) / 0.04)
            pulse = 0.86 + 0.14 * math.sin(2.0 * math.pi * 4.5 * t)
            banner_alpha = base_a * pulse
        # 3) Mid-Video Twist: TOO BIG TO ESCAPE during slow-mo wedge pinch!
        elif t_wedge_hit - 0.02 <= t <= t_wedge_pop + 0.30:
            banner_text = "TOO BIG TO ESCAPE"
            banner_rgb = RGB_CRIMSON
            banner_alpha = _fade_window(t, t_wedge_hit - 0.02, t_wedge_pop + 0.30, fade_in=0.14, fade_out=0.22)
        # 4) Gambling Near-Miss #1 & #2: SO CLOSE!
        elif t_nm1 - 0.04 <= t <= t_nm1 + 1.15:
            banner_text = "SO CLOSE!"
            banner_rgb = RGB_TERRA
            banner_alpha = _fade_window(t, t_nm1 - 0.04, t_nm1 + 1.15, fade_in=0.10, fade_out=0.24)
        elif t_nm2 - 0.06 <= t <= t_nm2 + 1.10:
            banner_text = "SO CLOSE!"
            banner_rgb = RGB_TERRA
            banner_alpha = _fade_window(t, t_nm2 - 0.06, t_nm2 + 1.10, fade_in=0.10, fade_out=0.22)

        # Clean bottom result footer strictly above TikTok/IG caption block!
        footer_text = ""
        footer_alpha = 0.0
        if fr_c >= shatter_frame:
            footer_text = "RING SHATTERED"
            footer_alpha = min(1.0, max(0.0, (t - t_shatter - 0.08) / 0.28))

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
# Synthetic 1080x1920 Travertine Studio Preview Renderer (Exact 95mm Camera!)
# ---------------------------------------------------------------------------

def _render_synthetic_frame(sim: np.lib.npyio.NpzFile, fr: int, w: int = 1080, h: int = 1920) -> Image.Image:
    """Render a clean, geometrically-exact 95mm synthetic `travertine_studio` backdrop for HUD QA."""
    # Exact Blender 95mm telephoto camera projection (dist=12.0, sensor_width=36mm vertical, shift_y=+0.030)
    H_WORLD = 12.0 * (36.0 / 95.0)       # 4.54737 m vertical span
    px_per_m = h / H_WORLD               # 422.222 px/m
    cx = w * 0.5
    cy = h * 0.5 + 0.030 * h             # shift_y=+0.030 moves z=0 down by 57.6 px -> cy=1017.6 px

    def w2p(x: float, z: float) -> tuple[float, float]:
        return (cx + x * px_per_m, cy - z * px_per_m)

    # 1) Sunlit Roman travertine stone gradient backdrop (#EAE3D7 top-left -> #DDD4C5 bottom-right)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = 0.55 * (xx / w) + 0.45 * (yy / h)
    r_ch = 236.0 - 15.0 * u
    g_ch = 229.0 - 17.0 * u
    b_ch = 217.0 - 19.0 * u
    rng = np.random.default_rng(42 + fr)
    grain = rng.normal(0.0, 1.3, (h, w)).astype(np.float32)
    bg = np.stack([
        np.clip(r_ch + grain, 0, 255),
        np.clip(g_ch + grain, 0, 255),
        np.clip(b_ch + grain, 0, 255),
    ], axis=2).astype(np.uint8)
    img = Image.fromarray(bg, mode="RGB").convert("RGBA")

    # Shadow layer (top-left raking softbox casts subtle shadow down-and-right!)
    sh_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh_draw = ImageDraw.Draw(sh_layer)
    sh_dx, sh_dy = 22.0, 26.0

    r_in = float(sim["r_in"])
    r_out = float(sim["r_out"])
    gap_deg = float(sim["gap_deg"])
    shatter_frame = int(sim["shatter_frame"])

    # 2) Recessed Roman travertine circular groove on backplate
    groove_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(groove_layer)
    for r_g, col, width_px in ((1.00 * px_per_m, (194, 182, 165, 220), int(round(0.090 * px_per_m))),):
        g_draw.ellipse((cx - r_g, cy - r_g, cx + r_g, cy + r_g), outline=col, width=width_px)
    img = Image.alpha_composite(img, groove_layer)

    def arc_polygon(a0_rad: float, a1_rad: float, rin: float, rout: float, ox: float = 0.0, oz: float = 0.0, steps: int = 36):
        outer = [w2p(ox + rout * math.cos(a), oz + rout * math.sin(a)) for a in np.linspace(a0_rad, a1_rad, steps)]
        inner = [w2p(ox + rin * math.cos(a), oz + rin * math.sin(a)) for a in np.linspace(a1_rad, a0_rad, steps)]
        return outer + inner

    fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(fg)

    # 3) Main Titanium C-Ring OR 12 Shattered Titanium Arc Segments!
    if fr < shatter_frame:
        rang = float(sim["ring_ang"][fr])
        jx, jz = float(sim["ring_jitter"][fr, 0]), float(sim["ring_jitter"][fr, 1])
        stress = float(sim["ring_stress"][fr])
        a0 = rang + math.radians(gap_deg * 0.5)
        a1 = rang + math.radians(360.0 - gap_deg * 0.5)
        poly = arc_polygon(a0, a1, r_in, r_out, jx, jz, steps=120)
        poly_sh = [(px + sh_dx, py + sh_dy) for px, py in poly]
        sh_draw.polygon(poly_sh, fill=(55, 48, 40, 72))
        draw.polygon(poly, fill=(46, 51, 59, 255), outline=(98, 107, 120, 255))
        # Glowing stress cracks along 11 shard split seams when stress > 0.1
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
            rot_xz = -ry  # exact inverse of Blender rot_y = -ang!
            ca, sa = math.cos(rot_xz), math.sin(rot_xz)
            pts_o, pts_i = [], []
            for a in np.linspace(a0_l, a1_l, 18):
                lx_o, lz_o = r_out * math.cos(a) - cxl, r_out * math.sin(a) - czl
                lx_i, lz_i = r_in * math.cos(a) - cxl, r_in * math.sin(a) - czl
                pts_o.append(w2p(px_w + lx_o * ca - lz_o * sa, pz_w + lx_o * sa + lz_o * ca))
                pts_i.append(w2p(px_w + lx_i * ca - lz_i * sa, pz_w + lx_i * sa + lz_i * ca))
            poly = pts_o + pts_i[::-1]
            sh_draw.polygon([(x + sh_dx, y + sh_dy) for x, y in poly], fill=(55, 48, 40, 62))
            draw.polygon(poly, fill=(46, 51, 59, 255), outline=(104, 114, 128, 255))

    # 4) Glossy Terracotta Ceramic Marble (exact ball_pos & ball_rad!)
    bx, bz = float(sim["ball_pos"][fr, 0]), float(sim["ball_pos"][fr, 1])
    br = float(sim["ball_rad"][fr])
    bpx, bpy_ = w2p(bx, bz)
    r_px = br * px_per_m

    sh_draw.ellipse((bpx - r_px + sh_dx, bpy_ - r_px + sh_dy, bpx + r_px + sh_dx, bpy_ + r_px + sh_dy), fill=(62, 46, 36, 78))
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(radius=14))
    img = Image.alpha_composite(img, sh_layer)
    img = Image.alpha_composite(img, fg)

    # Shaded glossy terracotta orb overlay with top-left studio softbox highlight
    orb = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(orb)
    od.ellipse((bpx - r_px, bpy_ - r_px, bpx + r_px, bpy_ + r_px), fill=(217, 99, 74, 255))
    # Subtle warm sunlit gradient & softbox specular catchlight
    od.ellipse(
        (bpx - r_px * 0.72, bpy_ - r_px * 0.76, bpx + r_px * 0.35, bpy_ + r_px * 0.30),
        fill=(233, 126, 100, 115),
    )
    od.ellipse(
        (bpx - r_px * 0.56, bpy_ - r_px * 0.60, bpx - r_px * 0.14, bpy_ - r_px * 0.18),
        fill=(255, 236, 224, 155),
    )
    img = Image.alpha_composite(img, orb)
    return img.convert("RGB")


def generate_hud_previews(sim_path: Path, out_dir: Path) -> list[Path]:
    """Write 3 synthetic 1080x1920 HUD preview PNGs covering all 3 Acts + safe-zone geometry."""
    sim = np.load(str(sim_path))
    fps = int(sim["fps"])
    hud_fn = make_hud_fn(sim)
    out_dir.mkdir(parents=True, exist_ok=True)

    t_nm2 = float(sim["t_nm2"])
    t_wedge_hit = float(sim["t_wedge_hit"])
    t_shatter = float(sim["t_shatter"])

    beats = [
        ("hud_01_act1_nearmiss.png", int(round((t_nm2 - 0.01) * fps)), "Act 1 Near-Miss ('SO CLOSE!')"),
        ("hud_02_act2_wedge.png", int(round((t_wedge_hit + 0.65) * fps)), "Act 2 Slow-Mo Wedge ('TOO BIG TO ESCAPE')"),
        ("hud_03_act3_shatter.png", int(round((t_shatter + 0.55) * fps)), "Act 3 Shatter ('100% — SHATTERED' + footer)"),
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
            f"[grow_2d/hud] Wrote {out_p} (f{fr_c:04d}, t={fr_c/fps:.2f}s) — {desc} | "
            f"label={cfg['label_text']!r} cnt={cfg['counter_text']!r} ban={cfg['banner_text']!r} ft={cfg['footer_text']!r}",
            flush=True,
        )
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="HUD compositor & previewer for grow_2d.")
    parser.add_argument("--preview-hud", action="store_true", help="Write 3 synthetic 1080x1920 HUD preview PNGs.")
    parser.add_argument("args", nargs="*", help="Positional args: [sim.npz out_dir] or [sim.npz frames_dir audio.wav out.mp4]")
    ns = parser.parse_args()

    if ns.preview_hud:
        sim_p = Path(ns.args[0]) if len(ns.args) >= 1 else Path("/home/lm1/88lab/grow_2d/sim.npz")
        out_d = Path(ns.args[1]) if len(ns.args) >= 2 else Path("/home/lm1/88lab/grow_2d/hud_checks")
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
    print(f"[grow_2d/hud] Encoded final video -> {out_mp4}", flush=True)


if __name__ == "__main__":
    main()
