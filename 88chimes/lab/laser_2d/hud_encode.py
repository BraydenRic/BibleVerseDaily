"""Minimal Zero-Bloat Elevated-2.5D HUD Compositor & Upload-Safe H.264 Encoder for `laser_2d`.

Theme: `obsidian_gold` (`minimal=True` — ZERO boxes, ZERO pills, ZERO progress bars!)
  - Opening hook (0.2s -> fades out cleanly ~4.0s): "One beam. Every prism splits it."
  - Floating rich two-color tabular stat: "BEAMS 1  ·  CORE 100%" -> "BEAMS 24  ·  CORE 0%"
  - Climax accents (strictly anti-duplicated, borderless):
      * Core Critical (<= 15% before shatter): "CORE CRITICAL" in vacated hook slot
      * Shatter Climax (t >= 30.0s): "CORE SHATTERED" subtly below the chamber

CLI:
    # Full encode from rendered Cycles frames + mastered WAV:
    /home/lm1/rifeenv/bin/python hud_encode.py <sim.npz> <frames_dir> <audio.wav> <out.mp4>

    # Generate 4 exact 95mm-projected synthetic 1080x1920 HUD preview PNGs (CPU-only):
    /home/lm1/rifeenv/bin/python hud_encode.py --preview-hud [sim.npz] [out_dir]
"""
from __future__ import annotations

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

THEME_NAME = "obsidian_gold"
HOOK_TEXT = "One beam. Every prism splits it."

# High-contrast obsidian-gold two-color tabular stat accents
RGB_GOLD = (244, 206, 122)      # Champagne gold for BEAMS
RGB_RUBY = (255, 92, 118)       # Vibrant ruby-coral for CORE integrity
RGB_CRIT = (255, 116, 98)       # Hot critical coral-amber
RGB_SHATTER = (250, 218, 138)   # Radiant champagne gold for CORE SHATTERED


def _smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 <= e0:
        return 1.0 if x >= e1 else 0.0
    u = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return u * u * (3.0 - 2.0 * u)


def _lin_to_srgb255(rgb: np.ndarray) -> tuple[int, int, int]:
    out = []
    for c in rgb:
        cf = max(0.0, min(1.0, float(c)))
        s = 12.92 * cf if cf <= 0.0031308 else 1.055 * (cf ** (1.0 / 2.4)) - 0.055
        out.append(int(round(max(0.0, min(1.0, s)) * 255.0)))
    return (out[0], out[1], out[2])


def make_hud_fn(sim: np.lib.npyio.NpzFile) -> Callable[[int], dict]:
    """Build frame-exact zero-bloat HUD configuration callback for `elevated_hud.overlay_clean_hud`."""
    fps = int(sim["fps"])
    n_frames = int(sim["n_frames"])
    t_critical = float(sim["t_critical"])
    t_shatter = float(sim["t_shatter"])
    shatter_frame = int(sim["shatter_frame"])

    beam_count = sim["beam_count"]
    core_pct = sim["core_pct"]

    def hud_for_frame(fr: int) -> dict:
        fr_c = max(0, min(n_frames - 1, int(fr)))
        t = fr_c / float(fps)

        beams = int(beam_count[fr_c])
        cpct = int(core_pct[fr_c])

        # 1) Opening hook: appears briskly at ~0.18s and fades out cleanly by 4.0s!
        if t < 0.14:
            hook_alpha = 0.0
        elif t < 0.28:
            hook_alpha = _smoothstep(0.14, 0.28, t)
        elif t <= 3.20:
            hook_alpha = 1.0
        elif t < 4.00:
            hook_alpha = 1.0 - _smoothstep(3.20, 4.00, t)
        else:
            hook_alpha = 0.0

        # 2) Floating rich two-color tabular stat: "BEAMS 1  ·  CORE 100%" -> "BEAMS 24  ·  CORE 0%"
        #    Core color shifts subtly hotter from ruby-rose -> molten gold-coral as integrity falls!
        heat = max(0.0, min(1.0, (100 - cpct) / 100.0))
        core_rgb = (
            int(round(RGB_RUBY[0] + (255 - RGB_RUBY[0]) * heat * 0.4)),
            int(round(RGB_RUBY[1] + (152 - RGB_RUBY[1]) * heat * 0.45)),
            int(round(RGB_RUBY[2] + (96 - RGB_RUBY[2]) * heat * 0.45)),
        )
        if fr_c >= shatter_frame:
            core_rgb = RGB_SHATTER

        duel_cards = (
            {
                "name": "BEAMS",
                "minimal_name": "BEAMS",
                "minimal_val": f"{beams}",
                "rgb": RGB_GOLD,
            },
            {
                "name": "CORE",
                "minimal_name": "CORE",
                "minimal_val": f"{cpct}%",
                "rgb": core_rgb,
            },
        )

        # 3) Climax accent (strictly borderless, ZERO simultaneous top+bottom duplication!):
        #    - "CORE CRITICAL" in vacated hook slot during final critical countdown (<= 15%)
        #    - "CORE SHATTERED" below chamber at & after t_shatter (30.0s)
        banner_text = ""
        banner_rgb = RGB_SHATTER
        banner_alpha = 0.0
        footer_text = ""
        footer_alpha = 0.0

        if fr_c >= shatter_frame:
            footer_text = "CORE SHATTERED"
            banner_rgb = RGB_SHATTER
            footer_alpha = _smoothstep(t_shatter - 0.02, t_shatter + 0.16, t)
        elif t >= t_critical:
            banner_text = "CORE CRITICAL"
            banner_rgb = RGB_CRIT
            banner_alpha = _smoothstep(t_critical, t_critical + 0.22, t)

        return dict(
            minimal=True,
            hook_text=HOOK_TEXT if hook_alpha > 0.02 else "",
            hook_alpha=hook_alpha,
            label_text="",
            duel_cards=duel_cards,
            banner_text=banner_text,
            banner_rgb=banner_rgb,
            banner_alpha=banner_alpha,
            footer_text=footer_text,
            footer_alpha=footer_alpha,
        )

    return hud_for_frame


# ---------------------------------------------------------------------------
# Exact 95mm-Projected Synthetic `obsidian_gold` Preview Renderer for HUD QA
# ---------------------------------------------------------------------------

def render_synthetic_frame(sim: np.lib.npyio.NpzFile, fr: int, w: int = 1080, h: int = 1920) -> Image.Image:
    """Render an exact 95mm telephoto camera-projected 1080x1920 preview of the optical chamber."""
    # Exact Blender 95mm telephoto camera projection (cam_dist=12.0, sensor=36mm vertical, shift_y=+0.030)
    h_half = 12.0 * (36.0 * 0.5) / 95.0        # 2.2737 m
    w_half = h_half * (w / float(h))           # 1.2789 m
    z_shift = 0.030 * (2.0 * h_half)           # +0.1364 m
    z_top = h_half + z_shift
    z_span = 2.0 * h_half
    x_span = 2.0 * w_half
    px_per_m = h / z_span                      # 422.222 px/m

    def to_px(xm: float, zm: float) -> tuple[float, float]:
        return ((xm + w_half) / x_span * w, (z_top - zm) / z_span * h)

    # 1) Honed obsidian stage gradient backdrop (#0E1117 -> #07090D)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = 0.45 * (xx / w) + 0.55 * (yy / h)
    bg = np.zeros((h, w, 3), dtype=np.uint8)
    bg[:, :, 0] = np.clip(18.0 - 8.0 * u, 0, 255).astype(np.uint8)
    bg[:, :, 1] = np.clip(22.0 - 10.0 * u, 0, 255).astype(np.uint8)
    bg[:, :, 2] = np.clip(30.0 - 13.0 * u, 0, 255).astype(np.uint8)
    img = Image.fromarray(bg, mode="RGB").convert("RGBA")
    draw = ImageDraw.Draw(img, "RGBA")

    arena_half = float(sim["arena_half"])
    ray_lim = float(sim["ray_lim"])
    core_r = float(sim["core_radius"])
    shield_r = float(sim["shield_radius"])
    prism_r = float(sim["prism_radius"])
    border_m = 0.068

    # 2) Recessed groove + chamfered brushed-gold square chamber frame
    gx0, gy0 = to_px(-(arena_half + 0.08), arena_half + 0.08)
    gx1, gy1 = to_px(arena_half + 0.08, -(arena_half + 0.08))
    draw.rounded_rectangle((gx0, gy0, gx1, gy1), radius=14, fill=(6, 8, 12, 255))

    fx0, fy0 = to_px(-(arena_half + border_m), arena_half + border_m)
    fx1, fy1 = to_px(arena_half + border_m, -(arena_half + border_m))
    draw.rounded_rectangle((fx0, fy0, fx1, fy1), radius=10, fill=(214, 178, 102, 255), outline=(246, 228, 190, 255), width=3)

    ix0, iy0 = to_px(-ray_lim, ray_lim)
    ix1, iy1 = to_px(ray_lim, -ray_lim)
    draw.rectangle((ix0, iy0, ix1, iy1), fill=(12, 15, 22, 255), outline=(238, 206, 134, 240), width=4)

    # Subtle recessed optical bench hexagon inlay
    prism_pos = sim["prism_pos"]
    prism_rot = sim["prism_rot"]
    prism_col = sim["prism_color"]
    prism_act = sim["prism_active"][fr]
    hex_order = [3, 1, 4, 5, 2, 0]
    hex_pts = [to_px(float(prism_pos[i, 0]), float(prism_pos[i, 1])) for i in hex_order]
    draw.polygon(hex_pts, outline=(95, 78, 46, 130), width=2)

    cx, cy = to_px(0.0, 0.0)
    r_sh_px = shield_r * px_per_m
    draw.ellipse((cx - r_sh_px, cy - r_sh_px, cx + r_sh_px, cy + r_sh_px), outline=(95, 78, 46, 110), width=2)

    # 3) Emitter prism on bottom-left wall
    ep = sim["emitter_pos"]
    ex_p, ey_p = to_px(float(ep[0]), float(ep[1]))
    draw.ellipse((ex_p - 14, ey_p - 14, ex_p + 14, ey_p + 14), fill=(223, 186, 110, 255), outline=(255, 242, 200, 255), width=3)

    # 4) Soft bloom layer for laser beams, photon tips & shockwaves
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(glow, "RGBA")

    seg_act = sim["seg_active"][fr]
    seg_p0 = sim["seg_p0"][fr]
    seg_p1 = sim["seg_p1"][fr]
    seg_col = sim["seg_color"][fr]
    seg_str = sim["seg_strength"][fr]
    seg_rad = sim["seg_radius"][fr]

    for k in range(len(seg_act)):
        if int(seg_act[k]) == 1 and float(seg_str[k]) > 0.1:
            p0 = to_px(float(seg_p0[k, 0]), float(seg_p0[k, 1]))
            p1 = to_px(float(seg_p1[k, 0]), float(seg_p1[k, 1]))
            rgb = _lin_to_srgb255(seg_col[k])
            alpha = int(min(255, float(seg_str[k]) * 38.0))
            w_core = max(2, int(round(float(seg_rad[k]) * px_per_m * 1.35)))
            g_draw.line([p0, p1], fill=(*rgb, min(195, alpha)), width=w_core + 8)
            draw.line([p0, p1], fill=(*rgb, alpha), width=w_core + 2)
            draw.line([p0, p1], fill=(255, 250, 240, min(255, int(alpha * 0.85))), width=max(1, w_core // 2))

    # Shockwaves
    ring_act = sim["ring_active"][fr]
    ring_p = sim["ring_pos"][fr]
    ring_r = sim["ring_radius"][fr]
    ring_s = sim["ring_strength"][fr]
    ring_c = sim["ring_color"][fr]
    for k in range(len(ring_act)):
        if int(ring_act[k]) == 1 and float(ring_s[k]) > 0.1:
            rx, ry = to_px(float(ring_p[k, 0]), float(ring_p[k, 1]))
            rr = float(ring_r[k]) * px_per_m
            rgb = _lin_to_srgb255(ring_c[k])
            al = int(min(235, float(ring_s[k]) * 52.0))
            draw.ellipse((rx - rr, ry - rr, rx + rr, ry + rr), outline=(*rgb, al), width=4)

    # 5) 6 Faceted Triangular Crystal Prisms
    for pid in range(6):
        px_m, pz_m = float(prism_pos[pid, 0]), float(prism_pos[pid, 1])
        rot = float(prism_rot[pid])
        act = float(prism_act[pid])
        rgb = _lin_to_srgb255(prism_col[pid])
        pts_base = [
            to_px(px_m + prism_r * 1.15 * math.cos(rot + a), pz_m + prism_r * 1.15 * math.sin(rot + a))
            for a in (0.0, 2.0 * math.pi / 3.0, 4.0 * math.pi / 3.0)
        ]
        pts_crys = [
            to_px(px_m + prism_r * math.cos(rot + a), pz_m + prism_r * math.sin(rot + a))
            for a in (0.0, 2.0 * math.pi / 3.0, 4.0 * math.pi / 3.0)
        ]
        draw.polygon(pts_base, fill=(178, 146, 84, 240), outline=(246, 228, 190, 240))
        fill_a = int(min(245, 75 + act * 95))
        draw.polygon(pts_crys, fill=(*rgb, fill_a), outline=(255, 248, 232, 245))
        if act > 0.7:
            g_draw.polygon(pts_crys, fill=(*rgb, int(min(180, act * 75))))

    # 6) Central Core OR 18 Shattered Ruby-Gold Shards
    is_shat = (int(sim["core_shattered"][fr]) == 1)
    if not is_shat:
        jx, jz = float(sim["core_jitter"][fr, 0]), float(sim["core_jitter"][fr, 1])
        ccx, ccy = to_px(jx, jz)
        rc_px = core_r * px_per_m
        # Glowing ruby shield ring
        fl = float(sim["core_flash"][fr])
        draw.ellipse(
            (cx - r_sh_px, cy - r_sh_px, cx + r_sh_px, cy + r_sh_px),
            outline=(255, int(74 + 130 * fl), int(104 + 100 * fl), 225), width=5,
        )
        # Gold collar + obsidian bezel + glowing ruby heart
        draw.ellipse((ccx - rc_px, ccy - rc_px, ccx + rc_px, ccy + rc_px), fill=(214, 178, 102, 255), outline=(246, 228, 190, 255), width=3)
        ro_px = rc_px * 0.85
        draw.ellipse((ccx - ro_px, ccy - ro_px, ccx + ro_px, ccy + ro_px), fill=(20, 25, 36, 255))
        rr_px = rc_px * 0.64
        draw.ellipse((ccx - rr_px, ccy - rr_px, ccx + rr_px, ccy + rr_px), fill=(255, 42, 84, 245), outline=(255, 190, 200, 240), width=3)
        g_draw.ellipse((ccx - rr_px, ccy - rr_px, ccx + rr_px, ccy + rr_px), fill=(255, 48, 92, 145))
    else:
        sh_p = sim["shard_pos"][fr]
        sh_sc = sim["shard_scale"][fr]
        sh_gold = sim["shard_is_gold"]
        for k in range(len(sh_sc)):
            s = float(sh_sc[k])
            if s > 0.05:
                sx, sy = to_px(float(sh_p[k, 0]), float(sh_p[k, 2]))
                sr = 18.0 * s
                ang = float(sim["shard_rot"][fr, k, 1])
                tri = [
                    (sx + sr * math.cos(ang + a), sy + sr * math.sin(ang + a))
                    for a in (0.0, 2.2, 4.3)
                ]
                col_s = (232, 196, 118, 255) if int(sh_gold[k]) == 1 else (255, 54, 96, 255)
                draw.polygon(tri, fill=col_s, outline=(255, 240, 214, 230))

    # Leading photon tips
    tip_act = sim["tip_active"][fr]
    tip_p = sim["tip_pos"][fr]
    tip_c = sim["tip_color"][fr]
    for k in range(len(tip_act)):
        if int(tip_act[k]) == 1:
            tx, ty = to_px(float(tip_p[k, 0]), float(tip_p[k, 1]))
            rgb = _lin_to_srgb255(tip_c[k])
            g_draw.ellipse((tx - 16, ty - 16, tx + 16, ty + 16), fill=(*rgb, 190))
            draw.ellipse((tx - 7, ty - 7, tx + 7, ty + 7), fill=(255, 252, 244, 255))

    glow = glow.filter(ImageFilter.GaussianBlur(radius=9))
    img = Image.alpha_composite(img, glow)

    # Very faint safe-zone reference rectangle (X: 210..870, Y: 252..1520) for visual margin verification
    ref = ImageDraw.Draw(img, "RGBA")
    ref.rectangle((65, 252, 1015, 1520), outline=(255, 255, 255, 18), width=1)
    return img.convert("RGB")


def generate_hud_previews(sim_path: Path, out_dir: Path) -> list[Path]:
    """Write 4 exact 95mm-projected synthetic 1080x1920 HUD preview PNGs spanning all 4 Acts."""
    out_dir.mkdir(parents=True, exist_ok=True)
    sim = np.load(str(sim_path))
    fps = int(sim["fps"])
    n_frames = int(sim["n_frames"])
    hud_fn = make_hud_fn(sim)
    stills = sim["hero_stills"]

    checks = [
        ("hud_01_intro_hook.png", int(stills[0]), "Act 1 Opening Hook + Solo Beam"),
        ("hud_02_mid_lattice.png", int(stills[2]), "Act 2 Spectral Laser Lattice (8 Beams)"),
        ("hud_03_core_critical.png", int(stills[4]), "Act 4 Mandala Lock-In (CORE CRITICAL)"),
        ("hud_04_core_shattered.png", min(n_frames - 1, int(stills[5])), "Act 4 Climax (CORE SHATTERED)"),
    ]

    written: list[Path] = []
    for fname, fr, desc in checks:
        fr_c = max(0, min(n_frames - 1, fr))
        base = render_synthetic_frame(sim, fr_c)
        cfg = hud_fn(fr_c)
        comp = ehud.overlay_clean_hud(base, theme_name=THEME_NAME, **cfg)
        out_p = out_dir / fname
        comp.save(str(out_p))
        written.append(out_p)
        l_c, r_c = cfg["duel_cards"]
        print(
            f"[laser_2d/hud] Wrote {out_p} (f{fr_c:04d}, t={fr_c/fps:.2f}s) — {desc} | "
            f"stat='{l_c['minimal_name']} {l_c['minimal_val']} · {r_c['minimal_name']} {r_c['minimal_val']}' | "
            f"hook={cfg['hook_text']!r} ban={cfg['banner_text']!r} ft={cfg['footer_text']!r}",
            flush=True,
        )
    return written


def main() -> None:
    if "--preview-hud" in sys.argv:
        args = [a for a in sys.argv[1:] if a != "--preview-hud"]
        sim_path = Path(args[0]) if len(args) >= 1 else Path("/home/lm1/88lab/laser_2d/sim.npz")
        out_dir = Path(args[1]) if len(args) >= 2 else Path("/home/lm1/88lab/laser_2d/hud_checks")
        generate_hud_previews(sim_path, out_dir)
        return

    if len(sys.argv) < 5:
        raise SystemExit(
            "Usage:\n"
            "  hud_encode.py --preview-hud [sim.npz] [out_dir]\n"
            "  hud_encode.py <sim.npz> <frames_dir> <audio.wav> <out.mp4>"
        )

    sim_path = Path(sys.argv[1])
    frames_dir = Path(sys.argv[2])
    audio_wav = Path(sys.argv[3])
    out_mp4 = Path(sys.argv[4])

    sim = np.load(str(sim_path))
    hud_fn = make_hud_fn(sim)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    ehud.encode_with_hud(
        frame_dir=frames_dir,
        audio_wav=audio_wav,
        out_mp4=out_mp4,
        n_frames=int(sim["n_frames"]),
        fps=int(sim["fps"]),
        theme_name=THEME_NAME,
        hud_fn=hud_fn,
        minimal=True,
    )
    print(f"[laser_2d/hud] Encoded final video -> {out_mp4}", flush=True)


if __name__ == "__main__":
    main()
