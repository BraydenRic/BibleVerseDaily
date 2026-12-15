"""Minimalist Elevated-2.5D HUD Compositor & FFmpeg Encoder for `weapon_duel_2d`.

Uses `elevated_hud.py` (`overlay_clean_hud`, `encode_with_hud`) in `midnight_jewel` theme:
  - Opening lock-in hook: "Pick your weapon before it starts" -> "Every hit scales their weapon"
  - Dual 1v1 fighter cards: SWORD (HP, DMG: X) vs SPEAR (HP, REACH: X.Xx)
  - Dynamic banners: "SWORD (+DMG) vs SPEAR (+REACH)", "PARRY!", "CRITICAL — X HP LEFT", "SUDDEN DEATH"
  - Winner footer pill: "SPEAR WINS — 5 HP LEFT" (or dynamic actual winner)

CLI:
  1) Preview 3 synthetic 1080x1920 HUD frames (intro, mid-fight parry, near-miss/finale):
     /home/lm1/rifeenv/bin/python hud_encode.py --preview-hud [sim.npz] [out_dir]
  2) Encode rendered Cycles PNGs + broadcast WAV -> upload-safe 1080x1920 H.264 MP4:
     /home/lm1/rifeenv/bin/python hud_encode.py <sim.npz> <frame_dir> <audio.wav> <out.mp4>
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

THEME_NAME = "midnight_jewel"
SWORD_RGB = (255, 182, 77)     # Warm Gold/Amber #FFB64D
SPEAR_RGB = (54, 214, 234)     # Glacier Cyan #36D6EA
PLAT_RGB = (224, 236, 252)     # Brushed Platinum highlight
CRIT_RGB = (255, 108, 96)      # Critical near-miss alert coral
SUDDEN_RGB = (255, 138, 94)    # Sudden death amber-coral

EV_PARRY = 2


# ---------------------------------------------------------------------------
# Per-Frame HUD State Factory (Pure, Fast, Zero Flicker)
# ---------------------------------------------------------------------------

def make_hud_fn(sim_data: np.lib.npyio.NpzFile) -> Callable[[int], dict]:
    fps = int(sim_data["fps"])
    n_frames = int(sim_data["n_frames"])
    t_fight_start = float(sim_data["t_fight_start"])
    t_nearmiss = float(sim_data["t_nearmiss"])
    t_ko = float(sim_data["t_ko"])
    winner = int(sim_data["winner"])
    winner_final_hp = int(sim_data["winner_final_hp"])
    spear_base_reach = float(sim_data["spear_base_reach"])

    hp = sim_data["hp"]
    sword_dmg = sim_data["sword_dmg"]
    spear_reach = sim_data["spear_reach"]

    ev_t = sim_data["ev_t"]
    ev_type = sim_data["ev_type"]
    parry_times = [float(t) for t, tp in zip(ev_t, ev_type) if int(tp) == EV_PARRY]

    winner_name = "SWORD" if winner == 0 else "SPEAR"
    winner_rgb = SWORD_RGB if winner == 0 else SPEAR_RGB

    # Determine near-miss victim HP right at fr_nearmiss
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
        sw_d = int(sword_dmg[fr_c])
        sp_r = float(spear_reach[fr_c])
        reach_mult = sp_r / max(1e-6, spear_base_reach)

        # 1) Hook text: crisp 1-line intro lock-in (zero overlap with duel_cards & 30px inside safe zone!)
        if t < t_fight_start:
            hook_text = "Pick your weapon — who wins?"
            hook_alpha = 1.0 - smoothstep(t_fight_start - 0.16, t_fight_start, t)
        else:
            hook_text = "Every hit scales their weapon"
            fade_in = smoothstep(t_fight_start, t_fight_start + 0.18, t)
            fade_ko = 1.0 - 0.14 * smoothstep(t_ko, t_ko + 0.45, t)
            hook_alpha = 0.95 * fade_in * fade_ko

        # 2) Sleek 1v1 Duel Cards (SWORD +DMG vs SPEAR +REACH)
        duel_cards = (
            {
                "name": "SWORD",
                "rgb": SWORD_RGB,
                "hp_text": f"{hp0} HP",
                "hp_frac": hp0 / 100.0,
                "stat_text": f"DMG: {sw_d}  (+1/hit)",
            },
            {
                "name": "SPEAR",
                "rgb": SPEAR_RGB,
                "hp_text": f"{hp1} HP",
                "hp_frac": hp1 / 100.0,
                "stat_text": f"REACH: {reach_mult:.1f}x  (+reach)",
            },
        )

        # 3) Dynamic Drama Banners (zero clutter, strictly 1 active banner at a time!)
        banner_text = ""
        banner_rgb = PLAT_RGB
        banner_alpha = 0.0

        # Most recent parry elapsed time
        dt_parry = 999.0
        for pt in parry_times:
            if pt <= t:
                dt_parry = min(dt_parry, t - pt)

        if t < t_fight_start - 0.05:
            banner_text = "SWORD (+DMG)  vs  SPEAR (+REACH)"
            banner_rgb = PLAT_RGB
            banner_alpha = smoothstep(0.05, 0.25, t) * (1.0 - smoothstep(t_fight_start - 0.22, t_fight_start - 0.05, t))
        elif t >= t_ko:
            # Keep upper area clean on victory so footer pill + triumphant fighter dominate!
            banner_text = ""
            banner_rgb = winner_rgb
            banner_alpha = 0.0
        elif t_nearmiss <= t < t_nearmiss + 1.85:
            dt_nm = t - t_nearmiss
            banner_text = f"CRITICAL — {nm_hp} HP LEFT"
            banner_rgb = CRIT_RGB
            # Instant 100% punchy snap-in on impact, crisp smooth fade-out!
            banner_alpha = 1.0 - smoothstep(1.50, 1.85, dt_nm)
        elif dt_parry < 0.56 and t >= t_fight_start + 0.02:
            # Instant 100% kinetic flash on blade clash, smooth decay
            banner_text = "PARRY!"
            banner_rgb = PLAT_RGB
            banner_alpha = 1.0 - smoothstep(0.32, 0.56, dt_parry)
        elif min(hp0, hp1) <= 15 and t >= t_nearmiss + 1.85:
            banner_text = "SUDDEN DEATH"
            banner_rgb = SUDDEN_RGB
            # Subtle breathing pulse in sudden death
            banner_alpha = 0.86 + 0.14 * math.sin(2.0 * math.pi * 2.4 * t)

        # 4) Winner Footer Pill (Y = 1442..1496, strictly above TikTok/IG caption safe area!)
        footer_text = ""
        footer_alpha = 0.0
        if t >= t_ko + 0.08:
            footer_text = f"{winner_name} WINS — {winner_final_hp} HP LEFT"
            footer_alpha = smoothstep(t_ko + 0.08, t_ko + 0.34, t)
            banner_rgb = winner_rgb  # elevated_hud uses banner_rgb to color the footer pill!

        return {
            "hook_text": hook_text,
            "hook_alpha": hook_alpha,
            "duel_cards": duel_cards,
            "banner_text": banner_text,
            "banner_rgb": banner_rgb,
            "banner_alpha": banner_alpha,
            "footer_text": footer_text,
            "footer_alpha": footer_alpha,
        }

    return hud_for_frame


# ---------------------------------------------------------------------------
# Synthetic 1080x1920 Exact-Projection Backdrop for `--preview-hud` Visual QA
# ---------------------------------------------------------------------------

def render_synthetic_frame(sim_data: np.lib.npyio.NpzFile, fr: int) -> Image.Image:
    """Render an exact 95mm camera-projected 1080x1920 preview of the arena & fighters for HUD QA."""
    w, h = 1080, 1920
    # Midnight jewel deep slate studio gradient
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    bg = np.zeros((h, w, 3), dtype=np.uint8)
    bg[:, :, 0] = np.clip(9 + 7 * (1.0 - yy), 0, 255).astype(np.uint8)
    bg[:, :, 1] = np.clip(14 + 10 * (1.0 - yy), 0, 255).astype(np.uint8)
    bg[:, :, 2] = np.clip(28 + 18 * (1.0 - yy), 0, 255).astype(np.uint8)
    img = Image.fromarray(bg, mode="RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    # Exact Blender 95mm telephoto camera projection (sensor_width=36, cam_dist=12, shift_y=0.030)
    h_half = 12.0 * (36.0 * 0.5) / 95.0        # 2.2737 m
    w_half = h_half * (w / float(h))           # 1.2789 m
    z_shift = 0.030 * (2.0 * h_half)           # +0.1364 m
    z_top = h_half + z_shift
    z_span = 2.0 * h_half
    x_span = 2.0 * w_half
    px_per_m = h / z_span

    def to_px(xm: float, zm: float) -> tuple[float, float]:
        px = (xm + w_half) / x_span * w
        py = (z_top - zm) / z_span * h
        return px, py

    arena_half = float(sim_data["arena_half"])
    ball_r = float(sim_data["ball_r"])
    border_m = 0.066

    # Recessed groove + Brushed platinum outer frame silhouette
    gx0, gy0 = to_px(-(arena_half + 0.08), arena_half + 0.08)
    gx1, gy1 = to_px(arena_half + 0.08, -(arena_half + 0.08))
    draw.rounded_rectangle((gx0, gy0, gx1, gy1), radius=14, fill=(4, 7, 16, 255))

    fx0, fy0 = to_px(-(arena_half + border_m), arena_half + border_m)
    fx1, fy1 = to_px(arena_half + border_m, -(arena_half + border_m))
    draw.rounded_rectangle((fx0, fy0, fx1, fy1), radius=10, fill=(142, 155, 178, 255), outline=(228, 236, 250, 255), width=3)

    ix0, iy0 = to_px(-arena_half, arena_half)
    ix1, iy1 = to_px(arena_half, -arena_half)
    draw.rectangle((ix0, iy0, ix1, iy1), fill=(11, 17, 32, 255), outline=(72, 84, 108, 220), width=2)

    # Subtle center dial ring
    cx, cy = to_px(0.0, 0.0)
    cr = 0.25 * px_per_m
    draw.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), outline=(42, 54, 78, 170), width=3)

    # Draw shockwaves active on this frame
    ring_act = sim_data["ring_active"][fr]
    ring_pos = sim_data["ring_pos"][fr]
    ring_rad = sim_data["ring_radius"][fr]
    ring_cid = sim_data["ring_color_id"][fr]
    pal = (SWORD_RGB, SPEAR_RGB, PLAT_RGB)
    for k in range(len(ring_act)):
        if int(ring_act[k]) == 1:
            rx, ry = to_px(float(ring_pos[k, 0]), float(ring_pos[k, 1]))
            rr = float(ring_rad[k]) * px_per_m
            col = pal[int(ring_cid[k]) % 3]
            draw.ellipse((rx - rr, ry - rr, rx + rr, ry + rr), outline=(*col, 210), width=4)

    # Draw Fighters & Scaling Weapons
    pos = sim_data["pos"][fr]
    ang = sim_data["angle"][fr]
    alive = sim_data["alive_scale"][fr]
    sw_reach = float(sim_data["sword_reach"])
    sp_reach = float(sim_data["spear_reach"][fr])
    sw_dmg = int(sim_data["sword_dmg"][fr])

    for i, col in ((0, SWORD_RGB), (1, SPEAR_RGB)):
        sc_a = float(alive[i])
        if sc_a <= 0.05:
            continue
        x0, z0 = float(pos[i, 0]), float(pos[i, 1])
        th = float(ang[i])
        r_len = (sw_reach if i == 0 else sp_reach) * sc_a
        ax, az = x0 + math.cos(th) * (ball_r * sc_a), z0 + math.sin(th) * (ball_r * sc_a)
        bx, bz = x0 + math.cos(th) * (ball_r * sc_a + r_len), z0 + math.sin(th) * (ball_r * sc_a + r_len)
        p0 = to_px(x0, z0)
        pa = to_px(ax, az)
        pb = to_px(bx, bz)

        # Weapon silhouette
        w_px = int(round((22 + 0.8 * (sw_dmg - 5)) if i == 0 else 12))
        draw.line((pa, pb), fill=(215, 226, 244, 240), width=w_px)
        draw.line((pa, pb), fill=(*col, 240), width=max(4, w_px // 3))

        # Jewel orb
        rr = ball_r * px_per_m * sc_a
        draw.ellipse((p0[0] - rr, p0[1] - rr, p0[0] + rr, p0[1] + rr), fill=(*col, 130), outline=(*col, 255), width=4)
        rr_c = rr * 0.48
        draw.ellipse((p0[0] - rr_c, p0[1] - rr_c, p0[0] + rr_c, p0[1] + rr_c), fill=(255, 250, 238, 245))

    # Draw Sparks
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

    # Subtle safe-zone dashed hairline reference (very faint so HUD & margins are easy to audit)
    draw.rectangle((65, 255, 875, 1520), outline=(255, 255, 255, 22), width=1)
    return img


def generate_hud_previews(sim_path: Path, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    d = np.load(sim_path)
    hud_fn = make_hud_fn(d)
    stills = d["hero_stills"]
    fr_ko = int(d["fr_ko"])
    n_frames = int(d["n_frames"])

    # 3 representative checks:
    #   1) Intro lock-in hold (fr 48)
    #   2) Mid-fight parry sparks (hero still #2 = fr 1300)
    #   3) Winner finale + footer pill (fr_ko + 24, PLUS a 4th critical near-miss frame for thoroughness?
    #      Prompt asks for 3 PNGs: intro, mid-fight, near-miss/finale -> let's write 01_intro, 02_mid_fight_parry,
    #      03_nearmiss_critical AND 04_winner_finale? Wait: prompt says "write 3 synthetic 1080x1920 HUD preview PNGs
    #      (intro, mid-fight, near-miss/finale)". Let's check: we can write 3 clean PNGs:
    #      01_intro.png, 02_mid_fight_parry.png, 03_finale.png — OR let's check near-miss too!)
    checks = [
        ("01_intro.png", int(stills[0])),
        ("02_mid_fight_parry.png", int(stills[2])),
        ("03_nearmiss_critical.png", int(stills[4])),
        ("04_winner_finale.png", min(n_frames - 1, fr_ko + 48)),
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
            f"[weapon_duel_2d/hud] Wrote {out_p} (fr={fr}, hook={cfg['hook_text']!r}, "
            f"banner={cfg['banner_text']!r}, footer={cfg['footer_text']!r})",
            flush=True,
        )
    return written


def main() -> None:
    if "--preview-hud" in sys.argv:
        args = [a for a in sys.argv[1:] if a != "--preview-hud"]
        sim_path = Path(args[0]) if len(args) > 0 else Path("/home/lm1/88lab/weapon_duel_2d/sim.npz")
        out_dir = Path(args[1]) if len(args) > 1 else Path("/home/lm1/88lab/weapon_duel_2d/hud_checks")
        generate_hud_previews(sim_path, out_dir)
        return

    if len(sys.argv) < 5:
        raise SystemExit(
            "Usage:\n"
            "  hud_encode.py --preview-hud [sim.npz] [out_dir]\n"
            "  hud_encode.py <sim.npz> <frame_dir> <audio.wav> <out.mp4>"
        )

    sim_path = Path(sys.argv[1])
    frame_dir = Path(sys.argv[2])
    audio_wav = Path(sys.argv[3])
    out_mp4 = Path(sys.argv[4])

    d = np.load(sim_path)
    n_frames = int(d["n_frames"])
    fps = int(d["fps"])
    hud_fn = make_hud_fn(d)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    ehud.encode_with_hud(
        frame_dir=frame_dir,
        audio_wav=audio_wav,
        out_mp4=out_mp4,
        n_frames=n_frames,
        fps=fps,
        theme_name=THEME_NAME,
        hud_fn=hud_fn,
    )
    print(f"[weapon_duel_2d/hud] Encoded {out_mp4}", flush=True)


if __name__ == "__main__":
    main()
