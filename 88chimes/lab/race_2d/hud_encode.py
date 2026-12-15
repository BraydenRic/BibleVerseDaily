"""Minimalist Apple/Linear-grade HUD Compositor & FFmpeg Encoder for 88chimes/lab/race_2d/.

Encode full rendered frames + audio to upload-safe 1080x1920 @ 60fps MP4:
    /home/lm1/rifeenv/bin/python hud_encode.py \
        --sim /home/lm1/88lab/race_2d/sim.npz \
        --frames /home/lm1/88lab/race_2d/frames \
        --audio /home/lm1/88lab/race_2d/race_2d.wav \
        --out /home/lm1/88lab/race_2d/race_2d_final.mp4

Generate 3 synthetic 1080x1920 HUD verification PNGs (CPU-only, exact camera projection):
    /home/lm1/rifeenv/bin/python hud_encode.py --preview-hud \
        --sim /home/lm1/88lab/race_2d/sim.npz \
        --preview-dir /home/lm1/88lab/race_2d/hud_checks
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

LAB_DIR = Path(__file__).resolve().parent.parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import elevated_hud as eh  # noqa: E402

THEME_NAME = "obsidian_gold"
HOOK_TEXT = "Pick your color before it opens"

BANNER_LABELS = {
    0: "",
    1: "4 ELIMINATED — FINAL 4",
    2: "SO CLOSE!",
    3: "FINAL RING",
    4: "PHOTO FINISH",
}

BANNER_COLORS = {
    1: (255, 112, 116),  # crisp elimination coral-red
    2: (255, 208, 108),  # champagne-gold near-miss highlight
    3: (244, 206, 122),  # 18k champagne gold
    4: (255, 226, 148),  # luminous photo-finish gold
}


def make_hud_fn(sim_data: dict):
    """Build per-frame HUD configuration function compatible with `elevated_hud.encode_with_hud`."""
    names = [str(n) for n in sim_data["names"]]
    short_names = [str(n) for n in sim_data["short_names"]]
    orb_rgb_255 = [
        (int(round(c[0] * 255)), int(round(c[1] * 255)), int(round(c[2] * 255)))
        for c in sim_data["orb_rgb"]
    ]

    video_t = sim_data["video_t"]
    alive = sim_data["alive"]
    rings_left = sim_data["rings_left"]
    progress = sim_data["progress"]
    banner_id = sim_data["banner_id"]
    banner_alpha = sim_data["banner_alpha"]
    banner_orb = sim_data["banner_orb"]
    t_win = float(sim_data["t_win"])
    winner = int(sim_data["winner"])
    winner_name = names[winner]
    winner_rgb = orb_rgb_255[winner]

    def hud_fn(fr: int) -> dict:
        tv = float(video_t[fr])
        rl = int(rings_left[fr])
        prog = float(np.clip(progress[fr], 0.0, 1.0))

        # 1) Hook fades out cleanly after 4.2s once viewers locked in their color
        if tv <= 3.10:
            hook_a = 1.0
        elif tv <= 4.15:
            hook_a = max(0.0, 1.0 - (tv - 3.10) / 1.05)
        else:
            hook_a = 0.0

        # 2) Tabular counter pill: RINGS LEFT: 10 -> 01 -> 00
        counter_txt = f"{rl:02d}"
        label_txt = "RINGS LEFT"

        # 3) Sleek hairline-framed progress bar via `segments` (Y=468..482) so chips sit cleanly
        #    below at Y=492..524 with zero overlap!
        fill_col = winner_rgb if tv >= t_win else (244, 198, 102)
        track_col = (18, 22, 31)
        p_vis = max(0.012, prog) if prog > 0.002 else 0.0
        if p_vis <= 0.0:
            segs = [(1.0, track_col)]
        elif p_vis >= 0.995:
            segs = [(1.0, fill_col)]
        else:
            segs = [(p_vis, fill_col), (1.0 - p_vis, track_col)]

        # 4) Tension banner OR compact 8-color alive chip roster (mutually exclusive in Y=492..536!)
        bid = int(banner_id[fr])
        b_alpha = float(banner_alpha[fr])
        b_orb = int(banner_orb[fr])

        show_banner = (bid > 0) and (b_alpha > 0.04) and (tv < t_win + 0.15)
        if show_banner:
            b_text = BANNER_LABELS.get(bid, "")
            if bid == 2 and 0 <= b_orb < len(orb_rgb_255):
                b_rgb = orb_rgb_255[b_orb]
            else:
                b_rgb = BANNER_COLORS.get(bid, (244, 206, 122))
            chips = None
        else:
            b_text = ""
            b_alpha = 0.0
            b_rgb = None
            chips = [
                (short_names[k], orb_rgb_255[k], bool(alive[fr, k]))
                for k in range(len(short_names))
            ]

        # 5) Winner Reveal Footer Pill (Y=1442..1496, strictly above TikTok/IG caption block!)
        footer_txt = ""
        footer_a = 0.0
        if tv >= t_win + 0.08:
            footer_txt = f"{winner_name} WINS!"
            footer_a = min(1.0, (tv - (t_win + 0.08)) / 0.28)
            if b_rgb is None:
                # Brighten slightly for dark pill legibility
                b_rgb = tuple(min(255, int(c * 0.85 + 38)) for c in winner_rgb)

        return dict(
            hook_text=HOOK_TEXT if hook_a > 0.02 else "",
            hook_alpha=hook_a,
            label_text=label_txt,
            counter_text=counter_txt,
            segments=segs,
            chips=chips,
            banner_text=b_text,
            banner_rgb=b_rgb,
            banner_alpha=b_alpha,
            footer_text=footer_txt,
            footer_alpha=footer_a,
        )

    return hud_fn


def render_synthetic_frame(sim_data: dict, fr: int, w: int = 1080, h: int = 1920) -> Image.Image:
    """Render an exact camera-projected 1080x1920 synthetic obsidian_gold preview frame (CPU-only!).

    Matches Blender's `cam_lens=95.0, cam_dist=12.0, shift_y=0.030` portrait projection:
      scale = 422.22 px/m, arena center = (540, 1018).
    """
    im = Image.new("RGB", (w, h), (14, 17, 23))  # #0E1117 honed obsidian
    draw = ImageDraw.Draw(im, "RGBA")

    px_per_m = (h * 95.0) / (12.0 * 36.0)  # 422.222 px/m
    cx = w * 0.5
    cy = h * 0.5 + 0.030 * h               # 1017.6 px

    def to_px(x_m: float, z_m: float) -> tuple[float, float]:
        return cx + x_m * px_per_m, cy - z_m * px_per_m

    # Subtle recessed circular groove behind outer ring (r = 1.03m)
    r_gr = 1.03 * px_per_m
    draw.ellipse(
        (cx - r_gr, cy - r_gr, cx + r_gr, cy + r_gr),
        fill=(10, 12, 18, 255),
        outline=(28, 33, 44, 180),
        width=18,
    )

    # 10 Concentric Champagne-Gold C-Rings at exact sim angles & scales
    r_rings = sim_data["r_rings"]
    gap_deg = sim_data["gap_deg"]
    phi = sim_data["phi"][fr]
    r_scale = sim_data["ring_scale"][fr]
    r_flash = sim_data["ring_flash"][fr]
    r_locked = sim_data["ring_locked"][fr]
    elim_ring = int(sim_data["elim_ring"])
    gate_open = float(sim_data["gate_open"][fr])
    shutter_close = float(sim_data["shutter_close"][fr])

    for ri in range(len(r_rings)):
        sc_r = float(r_scale[ri])
        if sc_r < 0.02:
            continue
        rad_px = float(r_rings[ri]) * sc_r * px_per_m
        bbox = (cx - rad_px, cy - rad_px, cx + rad_px, cy + rad_px)
        fl = float(r_flash[ri])
        base_col = (
            min(255, int(223 + 32 * fl)),
            min(255, int(186 + 52 * fl)),
            min(255, int(110 + 90 * fl)),
            245,
        )
        # Convert sim gap angle phi (CCW in +X/+Z) to PIL clockwise screen angle (-deg)
        gap_c_pil = -math.degrees(float(phi[ri]))
        gh_deg = float(gap_deg[ri]) * 0.5
        start_deg = gap_c_pil + gh_deg
        end_deg = gap_c_pil + 360.0 - gh_deg
        draw.arc(bbox, start=start_deg, end=end_deg, fill=base_col, width=7)

        # Draw closed gate shutter (Ring 0) or elimination shutter (Ring 5)
        if ri == 0 and gate_open < 0.95:
            draw.arc(bbox, start=gap_c_pil - gh_deg, end=gap_c_pil + gh_deg, fill=(248, 218, 146, 255), width=7)
        if ri == elim_ring and bool(r_locked[ri]) and shutter_close > 0.05:
            draw.arc(bbox, start=gap_c_pil - gh_deg, end=gap_c_pil + gh_deg, fill=(255, 108, 108, 255), width=8)

    # Active Shockwaves
    tv = float(sim_data["video_t"][fr])
    sw_t = sim_data["sw_t"]
    sw_dt = tv - sw_t
    orb_rgb_255 = [
        (int(round(c[0] * 255)), int(round(c[1] * 255)), int(round(c[2] * 255)))
        for c in sim_data["orb_rgb"]
    ]
    pal_255 = orb_rgb_255 + [(246, 217, 140), (255, 92, 104)]
    for idx_s in np.where((sw_dt >= 0.0) & (sw_dt < sim_data["sw_life"]))[0]:
        u = float(sw_dt[idx_s] / max(1e-4, sim_data["sw_life"][idx_s]))
        ease = 1.0 - (1.0 - u) ** 2.4
        r_s = (float(sim_data["sw_r0"][idx_s]) + (float(sim_data["sw_r1"][idx_s]) - float(sim_data["sw_r0"][idx_s])) * ease) * px_per_m
        sx, sy = to_px(float(sim_data["sw_x"][idx_s]), float(sim_data["sw_z"][idx_s]))
        col = pal_255[int(sim_data["sw_col"][idx_s])]
        a = int(round(((1.0 - u) ** 1.8) * 210))
        draw.ellipse((sx - r_s, sy - r_s, sx + r_s, sy + r_s), outline=(*col, a), width=4)

    # Active Micro-Sparks
    sp_t = sim_data["sp_t"]
    sp_dt = tv - sp_t
    for idx_p in np.where((sp_dt >= 0.0) & (sp_dt < sim_data["sp_life"]))[0]:
        dm = float(sp_dt[idx_p])
        u = dm / float(sim_data["sp_life"][idx_p])
        drag = (1.0 - math.exp(-2.3 * dm)) / 2.3
        px_m = float(sim_data["sp_x"][idx_p]) + float(sim_data["sp_vx"][idx_p]) * drag
        pz_m = float(sim_data["sp_z"][idx_p]) + float(sim_data["sp_vz"][idx_p]) * drag - 0.5 * 0.95 * dm * dm
        sx, sy = to_px(px_m, pz_m)
        sr = max(1.5, float(sim_data["sp_r"][idx_p]) * (1.0 - u * u) * px_per_m)
        col = pal_255[int(sim_data["sp_c"][idx_p])]
        a = int(round((1.0 - u) * 235))
        draw.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(*col, a))

    # 8 Vivid Marbles
    pos = sim_data["pos"][fr]
    radii = sim_data["radii"][fr]
    alive = sim_data["alive"][fr]
    for k in range(int(sim_data["n_orbs"])):
        rk = float(radii[k]) * px_per_m
        if rk < 1.0:
            continue
        mx, my = to_px(float(pos[k, 0]), float(pos[k, 1]))
        col = orb_rgb_255[k]
        if not bool(alive[k]):
            col = tuple(int(c * 0.28 + 18) for c in col)
        # Contact shadow
        draw.ellipse((mx - rk + 4, my - rk + 5, mx + rk + 4, my + rk + 5), fill=(0, 0, 0, 120))
        # Marble body + specular dot
        draw.ellipse((mx - rk, my - rk, mx + rk, my + rk), fill=(*col, 255), outline=(255, 255, 255, 110 if bool(alive[k]) else 30), width=2)
        if bool(alive[k]):
            draw.ellipse((mx - rk * 0.45, my - rk * 0.50, mx - rk * 0.05, my - rk * 0.12), fill=(255, 255, 255, 185))

    return im


def generate_hud_previews(sim_path: Path, preview_dir: Path) -> list[Path]:
    """Write 3 synthetic 1080x1920 HUD preview PNGs verifying lock-in, elimination twist & winner reveal."""
    sim_data = dict(np.load(str(sim_path)))
    fps = int(sim_data["fps"])
    n_frames = int(sim_data["n_frames"])
    t_elim = float(sim_data["t_elim"])
    t_win = float(sim_data["t_win"])

    hud_fn = make_hud_fn(sim_data)
    preview_dir.mkdir(parents=True, exist_ok=True)

    targets = [
        ("hud_01_lockin.png", int(round(0.80 * fps))),
        ("hud_02_elimination.png", int(np.clip(round((t_elim + 0.55) * fps), 0, n_frames - 1))),
        ("hud_03_victory.png", int(np.clip(round((t_win + 0.45) * fps), 0, n_frames - 1))),
    ]

    out_paths: list[Path] = []
    for fname, fr in targets:
        base = render_synthetic_frame(sim_data, fr)
        cfg = hud_fn(fr)
        comp = eh.overlay_clean_hud(base, theme_name=THEME_NAME, **cfg)
        out_p = preview_dir / fname
        comp.save(str(out_p))
        out_paths.append(out_p)
        print(
            f"[hud] wrote {out_p} (fr={fr}, t={fr/fps:.2f}s, counter={cfg['counter_text']!r}, "
            f"banner={cfg['banner_text']!r}, chips={len(cfg['chips']) if cfg['chips'] else 0}, "
            f"footer={cfg['footer_text']!r})",
            flush=True,
        )
    return out_paths


def main() -> None:
    ap = argparse.ArgumentParser(description="HUD compositor & FFmpeg encoder for race_2d.")
    ap.add_argument("--sim", type=Path, default=Path("/home/lm1/88lab/race_2d/sim.npz"))
    ap.add_argument("--frames", type=Path, default=Path("/home/lm1/88lab/race_2d/frames"))
    ap.add_argument("--audio", type=Path, default=Path("/home/lm1/88lab/race_2d/race_2d.wav"))
    ap.add_argument("--out", type=Path, default=Path("/home/lm1/88lab/race_2d/race_2d_final.mp4"))
    ap.add_argument("--preview-hud", action="store_true", help="Write 3 synthetic 1080x1920 HUD preview PNGs.")
    ap.add_argument("--preview-dir", type=Path, default=Path("/home/lm1/88lab/race_2d/hud_checks"))
    args = ap.parse_args()

    if args.preview_hud:
        generate_hud_previews(args.sim, args.preview_dir)
        return

    sim_data = dict(np.load(str(args.sim)))
    fps = int(sim_data["fps"])
    n_frames = int(sim_data["n_frames"])
    hud_fn = make_hud_fn(sim_data)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    eh.encode_with_hud(
        frame_dir=args.frames,
        audio_wav=args.audio,
        out_mp4=args.out,
        n_frames=n_frames,
        fps=fps,
        theme_name=THEME_NAME,
        hud_fn=hud_fn,
    )
    print(f"[hud] encoded final MP4: {args.out}", flush=True)


if __name__ == "__main__":
    main()
