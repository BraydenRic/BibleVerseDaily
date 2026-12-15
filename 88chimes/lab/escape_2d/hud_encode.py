"""Minimalist Apple/Linear HUD & Upload-Safe H.264 Compositor for `escape_2d` (`obsidian_gold`).

Usage:
    # Full encode from rendered Cycles frames + mastered WAV:
    /home/lm1/rifeenv/bin/python hud_encode.py <sim.npz> <frames_dir> <audio.wav> <out.mp4>

    # Generate 3 synthetic 1080x1920 HUD preview PNGs (CPU-only, exact 95mm camera geometry!):
    /home/lm1/rifeenv/bin/python hud_encode.py --preview-hud [sim.npz] [out_dir]

Defaults for --preview-hud:
    sim.npz -> /home/lm1/88lab/escape_2d/sim.npz
    out_dir -> /home/lm1/88lab/escape_2d/hud_checks/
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
HOOK_TEXT = "20 rings — wait for the final one"

# Curated obsidian_gold HUD accent RGBs
RGB_GOLD = (248, 206, 114)
RGB_AMBER = (255, 182, 77)
RGB_CYAN = (54, 214, 234)
RGB_URGENT = (255, 108, 88)


def _fade_window(t: float, t0: float, t1: float, fade_in: float = 0.14, fade_out: float = 0.22) -> float:
    if t < t0 or t > t1:
        return 0.0
    a_in = min(1.0, (t - t0) / max(fade_in, 1e-4))
    a_out = min(1.0, (t1 - t) / max(fade_out, 1e-4))
    u = min(a_in, a_out)
    return u * u * (3.0 - 2.0 * u)


def make_hud_fn(sim: np.lib.npyio.NpzFile):
    """Build frame-exact HUD callback for `elevated_hud.overlay_clean_hud`."""
    fps = int(sim["fps"])
    n_frames = int(sim["n_frames"])
    t_nm = float(sim["t_nearmiss"])
    t_split = float(sim["t_split"])
    t_boss_enter = float(sim["t_boss_enter"])
    boss_hit_t = sim["boss_hit_t"]
    t_shatter = float(sim["t_shatter"])
    shatter_frame = int(sim["shatter_frame"])

    hud_rings_left = sim["hud_rings_left"]
    hud_boss_hits_left = sim["hud_boss_hits_left"]
    hud_in_boss = sim["hud_in_boss"]

    t_hit4 = float(boss_hit_t[3])

    def hud_for_frame(fr: int) -> dict:
        fr_c = max(0, min(n_frames - 1, int(fr)))
        t = fr_c / float(fps)
        in_boss = bool(hud_in_boss[fr_c])
        rings_left = int(hud_rings_left[fr_c])
        boss_left = int(hud_boss_hits_left[fr_c])

        # Hook stays crisp through Acts 1-3, fading cleanly on shatter so climax breathes!
        hook_alpha = 1.0
        if fr_c >= shatter_frame:
            hook_alpha = max(0.0, 1.0 - min(1.0, (t - t_shatter) / 0.22))

        # Telemetry counter + hairline bar:
        #   Acts 1-2: RINGS LEFT (20 -> 1), progress fills cleanly 0% -> 95%
        #   Act 3:    BOSS HITS LEFT (5 -> 0), armor integrity bar depletes 100% -> 0% (then 100% gold on clear!)
        if not in_boss:
            label_text = "RINGS LEFT"
            counter_text = f"{rings_left}"
            progress = (20 - rings_left) / 20.0
        else:
            label_text = "BOSS HITS LEFT"
            counter_text = f"{boss_left}"
            progress = 1.0 if fr_c >= shatter_frame else (boss_left / 5.0)

        # Narrative tension & twist banners (mutually exclusive priority!)
        banner_text = ""
        banner_rgb = RGB_GOLD
        banner_alpha = 0.0

        # 1) Victory Climax: ALL 20 BROKEN!
        if fr_c >= shatter_frame:
            banner_text = "ALL 20 BROKEN!"
            banner_rgb = RGB_GOLD
            banner_alpha = min(1.0, (t - t_shatter) / 0.18)
        # 2) Final Hit Tension (0.30x micro-slowmo): 1 HIT LEFT!
        elif in_boss and boss_left == 1:
            banner_text = "1 HIT LEFT!"
            banner_rgb = RGB_URGENT
            a_in = min(1.0, max(0.0, (t - t_hit4) / 0.14))
            pulse = 0.86 + 0.14 * math.sin(2.0 * math.pi * 4.2 * t)
            banner_alpha = a_in * pulse
        # 3) Act 3 Twist Reveal: NO GAP — BREAK IT!
        elif in_boss and t_boss_enter - 0.02 <= t < t_hit4:
            banner_text = "NO GAP — BREAK IT!"
            banner_rgb = RGB_AMBER
            banner_alpha = _fade_window(t, t_boss_enter - 0.02, min(t_hit4, t_boss_enter + 3.20), fade_in=0.12, fade_out=0.22)
        # 4) Act 2 Mid-Video Twist: TWIN SPLIT!
        elif t_split - 0.02 <= t <= t_split + 2.35:
            banner_text = "TWIN SPLIT!"
            banner_rgb = RGB_CYAN
            banner_alpha = _fade_window(t, t_split - 0.02, t_split + 2.35, fade_in=0.10, fade_out=0.26)
        # 5) Act 1 Ring 7 Gap-Lip Near-Miss: SO CLOSE!
        elif t_nm - 0.03 <= t <= t_nm + 1.25:
            banner_text = "SO CLOSE!"
            banner_rgb = RGB_AMBER
            banner_alpha = _fade_window(t, t_nm - 0.03, t_nm + 1.25, fade_in=0.08, fade_out=0.24)

        return dict(
            hook_text=HOOK_TEXT,
            hook_alpha=hook_alpha,
            counter_text=counter_text,
            label_text=label_text,
            progress=progress,
            banner_text=banner_text,
            banner_rgb=banner_rgb,
            banner_alpha=banner_alpha,
            footer_text="",
            footer_alpha=0.0,
        )

    return hud_for_frame


# ---------------------------------------------------------------------------
# Synthetic 1080x1920 `obsidian_gold` Preview Renderer (Exact 95mm Camera!)
# ---------------------------------------------------------------------------

def _render_synthetic_frame(sim: np.lib.npyio.NpzFile, fr: int, w: int = 1080, h: int = 1920) -> Image.Image:
    """Render a geometrically-exact 95mm synthetic `obsidian_gold` frame for CPU-only HUD QA."""
    H_WORLD = 12.0 * (36.0 / 95.0)
    px_per_m = h / H_WORLD  # 422.222 px/m
    cx = w * 0.5
    cy = h * 0.5 + 0.030 * h  # shift_y=+0.030 -> cy=1017.6 px

    def w2p(x: float, z: float) -> tuple[float, float]:
        return (cx + x * px_per_m, cy - z * px_per_m)

    # 1) Honed obsidian stage gradient (#131720 top-left key -> #090C12 bottom-right)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = 0.55 * (xx / w) + 0.45 * (yy / h)
    r_ch = 21.0 - 11.0 * u
    g_ch = 25.0 - 13.0 * u
    b_ch = 34.0 - 17.0 * u
    rng = np.random.default_rng(88 + fr)
    grain = rng.normal(0.0, 1.0, (h, w)).astype(np.float32)
    bg = np.stack([
        np.clip(r_ch + grain, 0, 255),
        np.clip(g_ch + grain, 0, 255),
        np.clip(b_ch + grain, 0, 255),
    ], axis=2).astype(np.uint8)
    img = Image.fromarray(bg, mode="RGB").convert("RGBA")

    # Recessed machined groove behind Boss Ring (r=1.06 +/- 0.045)
    groove_l = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(groove_l)
    rg = 1.06 * px_per_m
    gd.ellipse((cx - rg, cy - rg, cx + rg, cy + rg), outline=(6, 8, 12, 235), width=int(round(0.090 * px_per_m)))
    img = Image.alpha_composite(img, groove_l)

    sh_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh_draw = ImageDraw.Draw(sh_layer)
    sh_dx, sh_dy = 14.0, 18.0

    fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(fg)

    def arc_poly(a0_r: float, a1_r: float, rin: float, rout: float, ox: float = 0.0, oz: float = 0.0, steps: int = 56):
        outer = [w2p(ox + rout * math.cos(a), oz + rout * math.sin(a)) for a in np.linspace(a0_r, a1_r, steps)]
        inner = [w2p(ox + rin * math.cos(a), oz + rin * math.sin(a)) for a in np.linspace(a1_r, a0_r, steps)]
        return outer + inner

    # 2) 19 Chamfered 18k Champagne-Gold C-Rings
    r_gold = sim["r_gold_mid"]
    half_w = 0.5 * float(sim["gold_wall"])
    gap_deg = sim["gap_deg"]
    for k in range(int(sim["n_gold_rings"])):
        st = int(sim["ring_state"][fr, k])
        if st == 2:
            continue
        rk = float(r_gold[k])
        phi = float(sim["ring_phi"][fr, k])
        gh = math.radians(float(gap_deg[k]) * 0.5)
        if st == 0:
            fl = float(sim["ring_flash"][fr, k])
            poly = arc_poly(phi + gh, phi + 2.0 * math.pi - gh, rk - half_w, rk + half_w, steps=72)
            sh_draw.polygon([(x + sh_dx, y + sh_dy) for x, y in poly], fill=(0, 0, 0, 95))
            c_fill = (
                int(min(255, 223 + 32 * fl)),
                int(min(255, 186 + 52 * fl)),
                int(min(255, 110 + 90 * fl)),
                255,
            )
            draw.polygon(poly, fill=c_fill, outline=(246, 228, 190, 255))
        else:
            u_d = float(sim["ring_dissolve"][fr, k])
            ease = 1.0 - (1.0 - u_d) ** 2.2
            sc_r = 1.0 + 0.24 * ease
            alpha = int(max(0, min(255, (1.0 - u_d) * 230)))
            poly = arc_poly(phi + gh + 0.16 * ease, phi + 2.0 * math.pi - gh + 0.16 * ease, (rk - half_w) * sc_r, (rk + half_w) * sc_r, steps=64)
            draw.polygon(poly, fill=(255, 224, 150, alpha), outline=(255, 240, 200, alpha))

    # 3) Solid Titanium Boss Ring OR 16 Shattered Titanium Shards
    b_rin = float(sim["boss_r_in"])
    b_rout = float(sim["boss_r_out"])
    shatter_frame = int(sim["shatter_frame"])

    if fr < shatter_frame:
        bphi = float(sim["boss_phi"][fr])
        jx, jz = float(sim["boss_jitter"][fr, 0]), float(sim["boss_jitter"][fr, 1])
        # Draw seamless 360-deg closed Solid Titanium Boss Ring (zero gap, zero seam!)
        bcx, bcy = w2p(jx, jz)
        r_mid_px = 0.5 * (b_rin + b_rout) * px_per_m
        r_in_px = b_rin * px_per_m
        r_out_px = b_rout * px_per_m
        wall_px = max(2, int(round((b_rout - b_rin) * px_per_m)))
        sh_draw.ellipse(
            (bcx - r_out_px + sh_dx * 1.2, bcy - r_out_px + sh_dy * 1.2,
             bcx + r_out_px + sh_dx * 1.2, bcy + r_out_px + sh_dy * 1.2),
            outline=(0, 0, 0, 130), width=wall_px,
        )
        draw.ellipse((bcx - r_out_px, bcy - r_out_px, bcx + r_out_px, bcy + r_out_px), outline=(78, 86, 100, 255), width=wall_px)
        draw.ellipse((bcx - r_out_px, bcy - r_out_px, bcx + r_out_px, bcy + r_out_px), outline=(146, 158, 178, 255), width=2)
        draw.ellipse((bcx - r_in_px, bcy - r_in_px, bcx + r_in_px, bcy + r_in_px), outline=(146, 158, 178, 255), width=2)
        # Individual glowing molten-gold fracture seams
        for si in range(int(sim["n_shards"])):
            cg = float(sim["boss_crack_glow"][fr, si])
            if cg > 0.05:
                aa = bphi + math.radians(float(sim["shard_split_deg"][si]))
                p0 = w2p(jx + (b_rin + 0.004) * math.cos(aa), jz + (b_rin + 0.004) * math.sin(aa))
                p1 = w2p(jx + (b_rout - 0.004) * math.cos(aa), jz + (b_rout - 0.004) * math.sin(aa))
                draw.line([p0, p1], fill=(255, 192, 82, int(min(255, cg * 240))), width=5)
    else:
        for k in range(int(sim["n_shards"])):
            a0_l = math.radians(float(sim["shard_a0_deg"][k]))
            a1_l = math.radians(float(sim["shard_a1_deg"][k]))
            cxl, czl = float(sim["shard_centroid_local"][k, 0]), float(sim["shard_centroid_local"][k, 1])
            px_w, _, pz_w = [float(v) for v in sim["shard_pos"][fr, k]]
            ry = float(sim["shard_rot"][fr, k, 1])
            rot_xz = -ry
            ca, sa = math.cos(rot_xz), math.sin(rot_xz)
            pts_o, pts_i = [], []
            for a in np.linspace(a0_l, a1_l, 16):
                lxo, lzo = b_rout * math.cos(a) - cxl, b_rout * math.sin(a) - czl
                lxi, lzi = b_rin * math.cos(a) - cxl, b_rin * math.sin(a) - czl
                pts_o.append(w2p(px_w + lxo * ca - lzo * sa, pz_w + lxo * sa + lzo * ca))
                pts_i.append(w2p(px_w + lxi * ca - lzi * sa, pz_w + lxi * sa + lzi * ca))
            poly = pts_o + pts_i[::-1]
            sh_draw.polygon([(x + sh_dx, y + sh_dy) for x, y in poly], fill=(0, 0, 0, 115))
            draw.polygon(poly, fill=(84, 93, 108, 255), outline=(240, 184, 96, 220))

    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(radius=10))
    img = Image.alpha_composite(img, sh_layer)
    img = Image.alpha_composite(img, fg)

    # 4) Active Shockwaves & Dual-Shell Jewel Orbs (Gold + Glacier Cyan)
    orb_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(orb_layer)
    tv = fr / float(sim["fps"])

    for wi in range(len(sim["wave_t"])):
        age = tv - float(sim["wave_t"][wi])
        wdur = float(sim["wave_dur"][wi])
        if 0.0 <= age < wdur:
            u_w = age / wdur
            r_now = (float(sim["wave_r0"][wi]) + (float(sim["wave_r1"][wi]) - float(sim["wave_r0"][wi])) * (1.0 - (1.0 - u_w) ** 2.3)) * px_per_m
            wx, wy = w2p(float(sim["wave_x"][wi]), float(sim["wave_z"][wi]))
            wk = int(sim["wave_kind"][wi])
            col_w = (54, 214, 234) if wk == 1 else ((255, 240, 200) if wk == 2 else (255, 186, 82))
            aw = int(max(0, min(255, ((1.0 - u_w) ** 1.6) * 210)))
            od.ellipse((wx - r_now, wy - r_now, wx + r_now, wy + r_now), outline=(*col_w, aw), width=4)

    ball_r_px = float(sim["ball_r"]) * px_per_m
    orb_colors = [
        ((255, 182, 77), (255, 235, 185)),   # Amber Gold
        ((54, 214, 234), (195, 248, 255)),   # Glacier Cyan
    ]
    for oi in range(2):
        if not bool(sim["orb_active"][fr, oi]):
            continue
        col_core, col_hi = orb_colors[oi]
        # Motion trail
        for ti in range(sim["orb_trail"].shape[2]):
            tx, tz = float(sim["orb_trail"][fr, oi, ti, 0]), float(sim["orb_trail"][fr, oi, ti, 1])
            tpx, tpy = w2p(tx, tz)
            frac = 1.0 - (ti + 1) / (sim["orb_trail"].shape[2] + 1.0)
            tr = ball_r_px * 0.45 * frac
            od.ellipse((tpx - tr, tpy - tr, tpx + tr, tpy + tr), fill=(*col_core, int(130 * frac)))
        ox, oz = float(sim["orb_pos"][fr, oi, 0]), float(sim["orb_pos"][fr, oi, 1])
        bpx, bpy_ = w2p(ox, oz)
        # Translucent glass shell + glowing jewel core + softbox catchlight
        od.ellipse((bpx - ball_r_px, bpy_ - ball_r_px, bpx + ball_r_px, bpy_ + ball_r_px), fill=(*col_core, 175), outline=(*col_hi, 235), width=2)
        cr = ball_r_px * 0.52
        od.ellipse((bpx - cr, bpy_ - cr, bpx + cr, bpy_ + cr), fill=(*col_hi, 245))

    img = Image.alpha_composite(img, orb_layer)
    return img.convert("RGB")


def generate_hud_previews(sim_path: Path, out_dir: Path) -> list[Path]:
    """Write 3 synthetic 1080x1920 HUD preview PNGs covering all 3 Acts + safe-zone geometry."""
    sim = np.load(str(sim_path))
    fps = int(sim["fps"])
    hud_fn = make_hud_fn(sim)
    out_dir.mkdir(parents=True, exist_ok=True)

    t_nm = float(sim["t_nearmiss"])
    t_split = float(sim["t_split"])
    t_shatter = float(sim["t_shatter"])

    beats = [
        ("hud_01_act1_nearmiss.png", int(round((t_nm + 0.08) * fps)), "Act 1 Ring 7 Near-Miss ('SO CLOSE!')"),
        ("hud_02_act2_twinsplit.png", int(round((t_split + 0.16) * fps)), "Act 2 Ring 10 Twin Split ('TWIN SPLIT!')"),
        ("hud_03_act3_boss_shatter.png", int(round((t_shatter + 0.38) * fps)), "Act 3 Boss Shatter ('ALL 20 BROKEN!' + 16 shards)"),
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
            f"[escape_2d/hud] Wrote {out_p} (f{fr_c:04d}, t={fr_c/fps:.2f}s) — {desc} | "
            f"label={cfg['label_text']!r} cnt={cfg['counter_text']!r} ban={cfg['banner_text']!r} ft={cfg['footer_text']!r}",
            flush=True,
        )
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="HUD compositor & previewer for escape_2d.")
    parser.add_argument("--preview-hud", action="store_true", help="Write 3 synthetic 1080x1920 HUD preview PNGs.")
    parser.add_argument("args", nargs="*", help="Positional args: [sim.npz out_dir] or [sim.npz frames_dir audio.wav out.mp4]")
    ns = parser.parse_args()

    if ns.preview_hud:
        sim_p = Path(ns.args[0]) if len(ns.args) >= 1 else Path("/home/lm1/88lab/escape_2d/sim.npz")
        out_d = Path(ns.args[1]) if len(ns.args) >= 2 else Path("/home/lm1/88lab/escape_2d/hud_checks")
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
    print(f"[escape_2d/hud] Encoded final video -> {out_mp4}", flush=True)


if __name__ == "__main__":
    main()
