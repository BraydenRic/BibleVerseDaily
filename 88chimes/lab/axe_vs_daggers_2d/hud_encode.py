"""Minimalist Zero-Bloat Elevated-2.5D HUD Compositor & FFmpeg Encoder for `axe_vs_daggers_2d`.

Uses `elevated_hud.py` (`overlay_clean_hud`, `encode_with_hud`) in `obsidian_gold` theme (`minimal=True`):
  - ZERO boxes, ZERO pills, ZERO borders, ZERO progress bars!
  - Opening hook (0.2s -> fades ~4.0s): "Pick your weapon.\nEvery hit upgrades it."
  - Floating tabular dual-stat line: "AXE 100 · DAGGERS 100" (crimson-gold #E2583E vs emerald #2DD4A4)
  - Brief borderless climax callouts in vacated hook slot / subtle footer:
      * "PARRY!" (brief champagne-gold flash on late/mid blade clashes)
      * "CRITICAL — 1 HP" (crimson-coral flash when Daggers survives on 1 HP!)
      * "DAGGERS WIN — 1 HP" (radiant emerald victory callout below arena at KO!)

CLI:
  1) Preview synthetic 1080x1920 HUD frames (intro, parry, 1-HP critical, winner finale):
     /home/lm1/rifeenv/bin/python hud_encode.py --preview-hud [sim.npz] [out_dir]
  2) Encode rendered Cycles PNGs + mastered WAV -> upload-safe 1080x1920 H.264 MP4:
     /home/lm1/rifeenv/bin/python hud_encode.py <sim.npz> <frames_dir> <audio.wav> <out.mp4>
"""
from __future__ import annotations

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
AXE_RGB = (226, 88, 62)        # Molten crimson-gold #E2583E (lifted cleanly for dark obsidian contrast)
AXE_HUD_RGB = (244, 118, 86)   # Crisp legible crimson-coral on honed obsidian
DAGGERS_RGB = (45, 212, 164)   # Luminous jade-emerald #2DD4A4
GOLD_RGB = (246, 218, 146)     # 18k champagne gold parry/shockwave accent
CRIT_RGB = (255, 102, 88)      # Critical 1-HP alert coral

EV_PARRY = 2


# ---------------------------------------------------------------------------
# Per-Frame Zero-Bloat HUD State Factory
# ---------------------------------------------------------------------------

def make_hud_fn(sim_data: np.lib.npyio.NpzFile) -> Callable[[int], dict]:
    fps = int(sim_data["fps"])
    n_frames = int(sim_data["n_frames"])
    t_nearmiss = float(sim_data["t_nearmiss"])
    t_ko = float(sim_data["t_ko"])
    winner = int(sim_data["winner"])
    winner_final_hp = int(sim_data["winner_final_hp"])

    hp = sim_data["hp"]
    ev_t = sim_data["ev_t"]
    ev_type = sim_data["ev_type"]

    # Collect clean mid/late parry timestamps for brief restrained "PARRY!" flashes
    # (never overlapping opening hook < 4.3s, never crowding back-to-back within 2.0s, never overlapping 1-HP banner!)
    raw_parries = [float(t) for t, tp in zip(ev_t, ev_type) if int(tp) == EV_PARRY]
    callout_parries: list[float] = []
    last_pt = -10.0
    for pt in raw_parries:
        if pt < 4.5 or pt >= t_ko - 0.5:
            continue
        if t_nearmiss - 0.35 <= pt <= t_nearmiss + 2.35:
            continue
        if pt - last_pt >= 2.2:
            callout_parries.append(pt)
            last_pt = pt

    winner_name = "AXE" if winner == 0 else "DAGGERS"
    winner_rgb = AXE_HUD_RGB if winner == 0 else DAGGERS_RGB

    fr_nm = max(0, min(n_frames - 1, int(sim_data["fr_nearmiss"])))
    nm_hp = int(min(hp[fr_nm, 0], hp[fr_nm, 1]))

    def smoothstep(edge0: float, edge1: float, x: float) -> float:
        if edge1 <= edge0:
            return 1.0 if x >= edge1 else 0.0
        u = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
        return u * u * (3.0 - 2.0 * u)

    def hud_for_frame(fr: int) -> dict:
        fr_c = max(0, min(n_frames - 1, int(fr)))
        t = fr_c / float(fps)

        hp0 = int(hp[fr_c, 0])
        hp1 = int(hp[fr_c, 1])

        # 1) Opening Hook (0.2s -> fades smoothly out by ~4.0s!)
        hook_text = ""
        hook_alpha = 0.0
        if 0.08 <= t <= 4.05:
            hook_text = "Pick your weapon.\nEvery hit upgrades it."
            fade_in = smoothstep(0.08, 0.24, t)
            fade_out = 1.0 - smoothstep(3.30, 4.05, t)
            hook_alpha = fade_in * fade_out

        # 2) Single sleek borderless dual-stat line: "AXE 100 · DAGGERS 100"
        duel_cards = (
            {
                "name": "AXE",
                "minimal_name": "AXE",
                "rgb": AXE_HUD_RGB,
                "hp_text": f"{hp0}",
                "minimal_val": f"{hp0}",
                "hp_frac": hp0 / 100.0,
            },
            {
                "name": "DAGGERS",
                "minimal_name": "DAGGERS",
                "rgb": DAGGERS_RGB,
                "hp_text": f"{hp1}",
                "minimal_val": f"{hp1}",
                "hp_frac": hp1 / 100.0,
            },
        )

        # 3) Restrained borderless climax callouts: PARRY!, CRITICAL — 1 HP, DAGGERS WIN — 1 HP
        banner_text = ""
        banner_rgb = winner_rgb
        banner_alpha = 0.0
        footer_text = ""
        footer_alpha = 0.0

        if t >= t_ko:
            footer_text = f"{winner_name} WIN — {winner_final_hp} HP" if winner == 1 else f"{winner_name} WINS — {winner_final_hp} HP"
            banner_rgb = winner_rgb
            footer_alpha = smoothstep(t_ko - 0.02, t_ko + 0.08, t)
        elif t_nearmiss <= t < t_nearmiss + 2.15:
            dt_nm = t - t_nearmiss
            banner_text = f"CRITICAL — {nm_hp} HP"
            banner_rgb = CRIT_RGB
            banner_alpha = smoothstep(0.0, 0.06, dt_nm) * (1.0 - smoothstep(1.75, 2.15, dt_nm))
        else:
            # Brief crisp "PARRY!" callout (~0.58s) on select mid/clutch parries
            for pt in callout_parries:
                dt_p = t - pt
                if 0.0 <= dt_p < 0.58:
                    banner_text = "PARRY!"
                    banner_rgb = GOLD_RGB
                    banner_alpha = smoothstep(0.0, 0.04, dt_p) * (1.0 - smoothstep(0.38, 0.58, dt_p))
                    break

        return {
            "minimal": True,
            "hook_text": hook_text,
            "hook_alpha": hook_alpha,
            "label_text": "HP",
            "duel_cards": duel_cards,
            "banner_text": banner_text,
            "banner_rgb": banner_rgb,
            "banner_alpha": banner_alpha,
            "footer_text": footer_text,
            "footer_alpha": footer_alpha,
        }

    return hud_for_frame


# ---------------------------------------------------------------------------
# Synthetic 1080x1920 Exact-Projection Obsidian-Gold Backdrop for `--preview-hud`
# ---------------------------------------------------------------------------

def render_synthetic_frame(sim_data: np.lib.npyio.NpzFile, fr: int) -> Image.Image:
    """Render an exact 95mm camera-projected 1080x1920 obsidian-gold preview for HUD QA."""
    w, h = 1080, 1920
    # Honed obsidian subtle vertical vignette studio backdrop
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    bg = np.zeros((h, w, 3), dtype=np.uint8)
    bg[:, :, 0] = np.clip(14 + 8 * (1.0 - yy), 0, 255).astype(np.uint8)
    bg[:, :, 1] = np.clip(16 + 8 * (1.0 - yy), 0, 255).astype(np.uint8)
    bg[:, :, 2] = np.clip(22 + 9 * (1.0 - yy), 0, 255).astype(np.uint8)
    img = Image.fromarray(bg, mode="RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    # Exact Blender 95mm telephoto camera projection (sensor_width=36, cam_dist=12, shift_y=0.030)
    h_half = 12.0 * (36.0 * 0.5) / 95.0
    w_half = h_half * (w / float(h))
    z_shift = 0.030 * (2.0 * h_half)
    z_top = h_half + z_shift
    z_span = 2.0 * h_half
    x_span = 2.0 * w_half
    px_per_m = h / z_span

    def to_px(xm: float, zm: float) -> tuple[float, float]:
        return (xm + w_half) / x_span * w, (z_top - zm) / z_span * h

    arena_half = float(sim_data["arena_half"])
    arena_lim = float(sim_data["arena_lim"]) if "arena_lim" in sim_data else 0.908
    ball_r = float(sim_data["ball_r"])
    border_m = 0.066

    # Recessed groove + 18k champagne-gold outer chamfered square arena frame
    gx0, gy0 = to_px(-(arena_half + 0.082), arena_half + 0.082)
    gx1, gy1 = to_px(arena_half + 0.082, -(arena_half + 0.082))
    draw.rounded_rectangle((gx0, gy0, gx1, gy1), radius=14, fill=(6, 8, 12, 255))

    fx0, fy0 = to_px(-(arena_half + border_m), arena_half + border_m)
    fx1, fy1 = to_px(arena_half + border_m, -(arena_half + border_m))
    draw.rounded_rectangle((fx0, fy0, fx1, fy1), radius=10, fill=(192, 158, 92, 255), outline=(246, 228, 190, 255), width=3)

    ix0, iy0 = to_px(-arena_half, arena_half)
    ix1, iy1 = to_px(arena_half, -arena_half)
    draw.rectangle((ix0, iy0, ix1, iy1), fill=(15, 18, 24, 255), outline=(120, 98, 56, 220), width=2)

    # Subtle antique-gold center medallion ring
    cx, cy = to_px(0.0, 0.0)
    cr = 0.248 * px_per_m
    draw.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), outline=(92, 74, 42, 165), width=3)

    # Shockwaves
    ring_act = sim_data["ring_active"][fr]
    ring_pos = sim_data["ring_pos"][fr]
    ring_rad = sim_data["ring_radius"][fr]
    ring_cid = sim_data["ring_color_id"][fr]
    pal = (AXE_RGB, DAGGERS_RGB, GOLD_RGB)
    for k in range(len(ring_act)):
        if int(ring_act[k]) == 1:
            rx, ry = to_px(float(ring_pos[k, 0]), float(ring_pos[k, 1]))
            rr = float(ring_rad[k]) * px_per_m
            col = pal[int(ring_cid[k]) % 3]
            draw.ellipse((rx - rr, ry - rr, rx + rr, ry + rr), outline=(*col, 215), width=4)

    # Fighters & Weapons
    pos = sim_data["pos"][fr]
    ang = sim_data["angle"][fr]
    alive = sim_data["alive_scale"][fr]
    axe_r = float(sim_data["axe_reach"][fr])
    axe_hs = float(sim_data["axe_head_scale"][fr])
    dag_r = float(sim_data["dagger_reach"])

    # Fighter 0: Heavy Battle Axe
    s0 = float(alive[0])
    if s0 > 0.05:
        x0, z0 = float(pos[0, 0]), float(pos[0, 1])
        th = float(ang[0])
        c, s = math.cos(th), math.sin(th)
        tip_x = max(-arena_lim, min(arena_lim, x0 + c * (ball_r + axe_r) * s0))
        tip_z = max(-arena_lim, min(arena_lim, z0 + s * (ball_r + axe_r) * s0))
        p0 = to_px(x0, z0)
        pt = to_px(tip_x, tip_z)
        draw.line((p0, pt), fill=(115, 76, 52, 240), width=12)
        # Double crescent axe head silhouette near tip
        hx = x0 + c * (ball_r + axe_r - 0.06) * s0
        hz = z0 + s * (ball_r + axe_r - 0.06) * s0
        span = 0.098 * axe_hs * s0
        p_up = to_px(max(-arena_lim, min(arena_lim, hx - s * span)), max(-arena_lim, min(arena_lim, hz + c * span)))
        p_dn = to_px(max(-arena_lim, min(arena_lim, hx + s * span)), max(-arena_lim, min(arena_lim, hz - c * span)))
        draw.line((p_up, p_dn), fill=(215, 198, 178, 245), width=int(round(18 * axe_hs)))
        draw.line((p_up, p_dn), fill=(*AXE_RGB, 230), width=5)

        rr = ball_r * px_per_m * s0
        draw.ellipse((p0[0] - rr, p0[1] - rr, p0[0] + rr, p0[1] + rr), fill=(*AXE_RGB, 145), outline=(*AXE_RGB, 255), width=4)
        rr_c = rr * 0.48
        draw.ellipse((p0[0] - rr_c, p0[1] - rr_c, p0[0] + rr_c, p0[1] + rr_c), fill=(255, 224, 184, 245))

    # Fighter 1: Twin Opposite Curved Daggers
    s1 = float(alive[1])
    if s1 > 0.05:
        x1, z1 = float(pos[1, 0]), float(pos[1, 1])
        th = float(ang[1])
        c, s = math.cos(th), math.sin(th)
        p1 = to_px(x1, z1)
        for sign in (+1.0, -1.0):
            tx = max(-arena_lim, min(arena_lim, x1 + sign * c * (ball_r + dag_r) * s1))
            tz = max(-arena_lim, min(arena_lim, z1 + sign * s * (ball_r + dag_r) * s1))
            pt = to_px(tx, tz)
            draw.line((p1, pt), fill=(170, 240, 220, 245), width=11)
            draw.line((p1, pt), fill=(*DAGGERS_RGB, 245), width=4)

        rr = ball_r * px_per_m * s1
        draw.ellipse((p1[0] - rr, p1[1] - rr, p1[0] + rr, p1[1] + rr), fill=(*DAGGERS_RGB, 145), outline=(*DAGGERS_RGB, 255), width=4)
        rr_c = rr * 0.48
        draw.ellipse((p1[0] - rr_c, p1[1] - rr_c, p1[0] + rr_c, p1[1] + rr_c), fill=(216, 255, 243, 245))

    # Crimson Shatter Shards
    if "shard_scale" in sim_data:
        sh_pos = sim_data["shard_pos"][fr]
        sh_sc = sim_data["shard_scale"][fr]
        sh_cid = sim_data["shard_color_id"][fr]
        sh_pal = (AXE_RGB, GOLD_RGB, (255, 228, 192))
        for k in range(len(sh_sc)):
            s = float(sh_sc[k])
            if s > 0.05:
                sx, sy = to_px(float(sh_pos[k, 0]), float(sh_pos[k, 2]))
                sr = max(4.0, s * 10.0)
                col = sh_pal[int(sh_cid[k]) % 3]
                draw.polygon([(sx, sy - sr), (sx + sr * 0.7, sy), (sx, sy + sr), (sx - sr * 0.7, sy)], fill=(*col, 240))

    # Micro-sparks
    sp_pos = sim_data["spark_pos"][fr]
    sp_sc = sim_data["spark_scale"][fr]
    sp_cid = sim_data["spark_color_id"][fr]
    for k in range(len(sp_sc)):
        s = float(sp_sc[k])
        if s > 0.05:
            sx, sy = to_px(float(sp_pos[k, 0]), float(sp_pos[k, 2]))
            sr = max(3.0, s * 6.0)
            col = pal[int(sp_cid[k]) % 3]
            draw.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(*col, 235))

    # Subtle safe-zone hairline guide for visual margin audit
    draw.rectangle((65, 252, 875, 1520), outline=(255, 255, 255, 20), width=1)
    return img


def generate_hud_previews(sim_path: Path, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    d = np.load(sim_path)
    hud_fn = make_hud_fn(d)
    stills = d["hero_stills"]
    fr_ko = int(d["fr_ko"])
    n_frames = int(d["n_frames"])

    checks = [
        ("01_intro.png", int(stills[0])),
        ("02_mid_parry.png", int(stills[2]) + 4),
        ("03_critical_1hp.png", int(stills[3]) + 6),
        ("04_winner_finale.png", min(n_frames - 1, fr_ko + 36)),
    ]

    written: list[Path] = []
    for fname, fr in checks:
        base = render_synthetic_frame(d, fr)
        cfg = hud_fn(fr)
        comp = ehud.overlay_clean_hud(base, theme_name=THEME_NAME, **cfg)
        out_p = out_dir / fname
        comp.save(out_p)
        written.append(out_p)
        print(
            f"[axe_vs_daggers_2d/hud] Wrote {out_p} (fr={fr}, hook={cfg['hook_text']!r}, "
            f"banner={cfg['banner_text']!r}, footer={cfg['footer_text']!r})",
            flush=True,
        )
    return written


def main() -> None:
    if "--preview-hud" in sys.argv:
        args = [a for a in sys.argv[1:] if a != "--preview-hud"]
        sim_path = Path(args[0]) if len(args) > 0 else Path("/home/lm1/88lab/axe_vs_daggers_2d/sim.npz")
        out_dir = Path(args[1]) if len(args) > 1 else Path("/home/lm1/88lab/axe_vs_daggers_2d/hud_checks")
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

    d = np.load(sim_path)
    n_frames = int(d["n_frames"])
    fps = int(d["fps"])
    hud_fn = make_hud_fn(d)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    ehud.encode_with_hud(
        frame_dir=frames_dir,
        audio_wav=audio_wav,
        out_mp4=out_mp4,
        n_frames=n_frames,
        fps=fps,
        theme_name=THEME_NAME,
        hud_fn=hud_fn,
    )
    print(f"[axe_vs_daggers_2d/hud] Encoded {out_mp4}", flush=True)


if __name__ == "__main__":
    main()
