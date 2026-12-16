"""Minimalist Zero-Bloat HUD & Upload-Safe H.264 Compositor for `infect_2d` (`travertine_studio`).

Usage:
    # Full encode from rendered Cycles frames + mastered WAV:
    /home/lm1/rifeenv/bin/python hud_encode.py <sim.npz> <frames_dir> <audio.wav> <out.mp4>

    # Generate synthetic 1080x1920 HUD preview PNGs (CPU-only, exact 95mm camera geometry!):
    /home/lm1/rifeenv/bin/python hud_encode.py --preview-hud [sim.npz] [out_dir]

Defaults for --preview-hud:
    sim.npz -> /home/lm1/88lab/infect_2d/sim.npz
    out_dir -> /home/lm1/88lab/infect_2d/hud_checks/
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
HOOK_TEXT = "1 red vs 60 blue —\ncan one survive?"

# High-contrast daylight pigment RGBs matching the glossy ceramic marbles on sunlit travertine
RGB_BLUE = (52, 96, 158)      # Gallery Cobalt #34609E
RGB_SURV = (38, 108, 212)     # Vibrant Survivor Cobalt #266CD4
RGB_RED = (214, 69, 49)       # Terracotta-Crimson #D64531


def _smoothstep(u: float) -> float:
    u_c = max(0.0, min(1.0, float(u)))
    return u_c * u_c * (3.0 - 2.0 * u_c)


def make_hud_fn(sim: np.lib.npyio.NpzFile):
    """Build frame-exact minimal=True HUD callback for `elevated_hud.overlay_clean_hud`."""
    fps = int(sim["fps"])
    n_frames = int(sim["n_frames"])
    blue_count = sim["blue_count"]
    red_count = sim["red_count"]
    t_last1 = float(sim["t_last1"])
    t_all_red = float(sim["t_all_red"])
    all_red_frame = int(sim["all_red_frame"])

    def hud_for_frame(fr: int) -> dict:
        fr_c = max(0, min(n_frames - 1, int(fr)))
        t = fr_c / float(fps)
        bc = int(blue_count[fr_c])
        rc = int(red_count[fr_c])

        # Opening hook: glides in around 0.2s, holds crisp, fades out cleanly by ~4.0s!
        if t < 0.08:
            hook_alpha = 0.0
        elif t < 0.26:
            hook_alpha = _smoothstep((t - 0.08) / 0.18)
        elif t <= 3.25:
            hook_alpha = 1.0
        elif t < 4.05:
            hook_alpha = 1.0 - _smoothstep((t - 3.25) / 0.80)
        else:
            hook_alpha = 0.0

        # Single compact borderless tabular readout: "BLUE 60  ·  RED 1" -> "BLUE 0  ·  RED 61"
        duel_cards = (
            {
                "name": "BLUE",
                "minimal_name": "BLUE",
                "rgb": RGB_SURV if bc == 1 else RGB_BLUE,
                "hp_text": str(bc),
                "minimal_val": str(bc),
            },
            {
                "name": "RED",
                "minimal_name": "RED",
                "rgb": RGB_RED,
                "hp_text": str(rc),
                "minimal_val": str(rc),
            },
        )

        # Brief borderless climax accent in vacated top hook slot (Y ~ 298px, ZERO boxes/bars,
        # ZERO crowding at the bottom obsidian ring groove!):
        #   - When blue == 1: "LAST SURVIVOR" (vibrant cobalt)
        #   - When blue == 0: "100% INFECTED" (bold terracotta-crimson)
        banner_text = ""
        banner_rgb = RGB_RED
        banner_alpha = 0.0

        if bc == 0 or (all_red_frame >= 0 and fr_c >= all_red_frame):
            banner_text = "100% INFECTED"
            banner_rgb = RGB_RED
            banner_alpha = _smoothstep((t - max(0.0, t_all_red)) / 0.22)
        elif bc == 1:
            banner_text = "LAST SURVIVOR"
            banner_rgb = RGB_SURV
            a_in = _smoothstep((t - max(0.0, t_last1)) / 0.25)
            pulse = 0.86 + 0.14 * math.sin(2.0 * math.pi * 2.2 * t)
            banner_alpha = a_in * pulse

        return dict(
            minimal=True,
            hook_text=HOOK_TEXT if hook_alpha > 0.02 else "",
            hook_alpha=hook_alpha,
            label_text="",
            duel_cards=duel_cards,
            banner_text=banner_text,
            banner_rgb=banner_rgb,
            banner_alpha=banner_alpha,
            footer_text="",
            footer_alpha=0.0,
        )

    return hud_for_frame


# ---------------------------------------------------------------------------
# Synthetic 1080x1920 Travertine Studio Preview Renderer (Exact 95mm Camera!)
# ---------------------------------------------------------------------------

def _draw_glossy_marble(
    draw_orb: ImageDraw.ImageDraw,
    bpx: float,
    bpy_: float,
    r_px: float,
    base_rgb: tuple[int, int, int],
    mid_rgb: tuple[int, int, int],
    hi_rgb: tuple[int, int, int],
) -> None:
    draw_orb.ellipse((bpx - r_px, bpy_ - r_px, bpx + r_px, bpy_ + r_px), fill=(*base_rgb, 255))
    draw_orb.ellipse(
        (bpx - r_px * 0.72, bpy_ - r_px * 0.76, bpx + r_px * 0.35, bpy_ + r_px * 0.30),
        fill=(*mid_rgb, 118),
    )
    draw_orb.ellipse(
        (bpx - r_px * 0.56, bpy_ - r_px * 0.60, bpx - r_px * 0.14, bpy_ - r_px * 0.18),
        fill=(*hi_rgb, 180),
    )


def _render_synthetic_frame(sim: np.lib.npyio.NpzFile, fr: int, w: int = 1080, h: int = 1920) -> Image.Image:
    """Render an exact 95mm camera-projected synthetic `travertine_studio` frame for HUD QA."""
    H_WORLD = 12.0 * (36.0 / 95.0)       # 4.54737 m vertical span
    px_per_m = h / H_WORLD               # 422.222 px/m
    cx = w * 0.5
    cy = h * 0.5 + 0.030 * h             # shift_y=+0.030 -> cy = 1017.6 px

    def w2p(x: float, z: float) -> tuple[float, float]:
        return (cx + x * px_per_m, cy - z * px_per_m)

    fps = int(sim["fps"])
    tv = fr / float(fps)
    r_arena = float(sim["r_arena"])
    radii = sim["radii"]
    pos = sim["pos"][fr]
    is_red = sim["is_red"][fr]
    bc = int(sim["blue_count"][fr])
    sid = int(sim["survivor_id"][fr])

    # 1) Sunlit Roman travertine plaster backdrop (#EAE3D7 -> #DDD4C5)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = 0.55 * (xx / w) + 0.45 * (yy / h)
    r_ch = 236.0 - 15.0 * u
    g_ch = 229.0 - 17.0 * u
    b_ch = 217.0 - 19.0 * u
    rng = np.random.default_rng(101 + fr)
    grain = rng.normal(0.0, 1.2, (h, w)).astype(np.float32)
    bg = np.stack([
        np.clip(r_ch + grain, 0, 255),
        np.clip(g_ch + grain, 0, 255),
        np.clip(b_ch + grain, 0, 255),
    ], axis=2).astype(np.uint8)
    img = Image.fromarray(bg, mode="RGB").convert("RGBA")

    # 2) Recessed travertine circular shadow groove
    groove_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(groove_layer)
    r_g = (r_arena + 0.040) * px_per_m
    g_draw.ellipse((cx - r_g, cy - r_g, cx + r_g, cy + r_g), outline=(196, 184, 167, 220), width=int(round(0.090 * px_per_m)))
    img = Image.alpha_composite(img, groove_layer)

    # 3) Contact shadows for ring & 61 marbles
    sh_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh_draw = ImageDraw.Draw(sh_layer)
    sh_dx, sh_dy = 14.0, 18.0

    r_ring_mid = (r_arena + 0.040) * px_per_m
    ring_w = int(round(0.080 * px_per_m))
    sh_draw.ellipse(
        (cx - r_ring_mid + sh_dx, cy - r_ring_mid + sh_dy, cx + r_ring_mid + sh_dx, cy + r_ring_mid + sh_dy),
        outline=(55, 48, 40, 68),
        width=ring_w,
    )
    for i in range(len(radii)):
        px_i, py_i = w2p(float(pos[i, 0]), float(pos[i, 1]))
        rp = float(radii[i]) * px_per_m
        sh_draw.ellipse((px_i - rp + 8, py_i - rp + 10, px_i + rp + 8, py_i + rp + 10), fill=(52, 46, 40, 66))
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(radius=9))
    img = Image.alpha_composite(img, sh_layer)

    # 4) Sleek full-360° Matte-Obsidian Chamfered Ring
    ring_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    r_draw = ImageDraw.Draw(ring_layer)
    r_draw.ellipse(
        (cx - r_ring_mid, cy - r_ring_mid, cx + r_ring_mid, cy + r_ring_mid),
        outline=(38, 43, 52, 255),
        width=ring_w,
    )
    r_in_px = r_arena * px_per_m
    r_out_px = (r_arena + 0.080) * px_per_m
    r_draw.ellipse((cx - r_in_px, cy - r_in_px, cx + r_in_px, cy + r_in_px), outline=(92, 102, 118, 210), width=3)
    r_draw.ellipse((cx - r_out_px, cy - r_out_px, cx + r_out_px, cy + r_out_px), outline=(88, 98, 114, 210), width=3)
    img = Image.alpha_composite(img, ring_layer)

    # 5) Active Shockwaves + Halos (Patient Zero + Last Survivor Cobalt Halo!)
    fx_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    fx_draw = ImageDraw.Draw(fx_layer)

    wave_t = sim["wave_t"]
    wave_dur = sim["wave_dur"]
    if len(wave_t) > 0:
        dt_w = tv - wave_t
        act_w = np.where((dt_w >= 0.0) & (dt_w < wave_dur))[0]
        w_colors = {0: (224, 70, 50), 1: (214, 69, 49), 2: (224, 84, 54), 3: (221, 160, 38)}
        for idx_w in act_w:
            u_w = float((tv - float(wave_t[idx_w])) / max(1e-4, float(wave_dur[idx_w])))
            wk = int(sim["wave_kind"][idx_w])
            r0_w = 0.046 if wk == 0 else 0.060
            r_now = (r0_w + (float(sim["wave_max_r"][idx_w]) - r0_w) * (1.0 - (1.0 - u_w) ** 2.3)) * px_per_m
            wx, wy = w2p(float(sim["wave_x"][idx_w]), float(sim["wave_z"][idx_w]))
            al = int(round(((1.0 - u_w) ** 1.65) * (230 if wk > 0 else 200)))
            rgb = w_colors.get(wk, (224, 70, 50))
            fx_draw.ellipse((wx - r_now, wy - r_now, wx + r_now, wy + r_now), outline=(*rgb, al), width=7 if wk > 0 else 5)

    # Patient Zero halo
    pz_x, pz_y = w2p(float(pos[0, 0]), float(pos[0, 1]))
    r_pzh = 0.072 * px_per_m
    fx_draw.ellipse((pz_x - r_pzh, pz_y - r_pzh, pz_x + r_pzh, pz_y + r_pzh), outline=(223, 61, 42, 150), width=5)

    # Last Survivor cobalt halo
    if bc == 1 and sid >= 0:
        sx, sy = w2p(float(pos[sid, 0]), float(pos[sid, 1]))
        r_so = 0.082 * px_per_m
        r_si = 0.060 * px_per_m
        fx_draw.ellipse((sx - r_so, sy - r_so, sx + r_so, sy + r_so), outline=(43, 120, 228, 225), width=6)
        fx_draw.ellipse((sx - r_si, sy - r_si, sx + r_si, sy + r_si), outline=(126, 194, 255, 240), width=4)

    img = Image.alpha_composite(img, fx_layer)

    # 6) 61 Glossy Ceramic Marbles (Cobalt #34609E + Terracotta-Crimson #D64531)
    orb_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(orb_layer)
    for i in range(len(radii)):
        px_i, py_i = w2p(float(pos[i, 0]), float(pos[i, 1]))
        rp = float(radii[i]) * px_per_m
        if bool(is_red[i]):
            if i == 0:
                _draw_glossy_marble(od, px_i, py_i, rp, (223, 61, 42), (242, 108, 86), (255, 232, 222))
            else:
                _draw_glossy_marble(od, px_i, py_i, rp, (214, 69, 49), (236, 114, 92), (255, 234, 224))
        else:
            _draw_glossy_marble(od, px_i, py_i, rp, (52, 96, 158), (94, 144, 206), (230, 242, 255))
    img = Image.alpha_composite(img, orb_layer)
    return img.convert("RGB")


def generate_hud_previews(sim_path: Path, out_dir: Path) -> list[Path]:
    """Write 4 synthetic 1080x1920 HUD preview PNGs covering Intro, Outbreak, Last Survivor, and 100% Infected."""
    sim = np.load(str(sim_path))
    fps = int(sim["fps"])
    n_frames = int(sim["n_frames"])
    t_half = float(sim["t_half"])
    t_last1 = float(sim["t_last1"])
    all_red_frame = int(sim["all_red_frame"])
    nms = sim["near_misses"]
    nm_fr = int(round((float(nms[len(nms) // 2, 0]) if len(nms) else (t_last1 + 3.0)) * fps))

    hud_fn = make_hud_fn(sim)
    out_dir.mkdir(parents=True, exist_ok=True)

    beats = [
        ("hud_01_intro.png", 48, "Opening Hook (0.80s): 1 red vs 60 blue"),
        ("hud_02_outbreak.png", int(round(t_half * fps)) + 1, "Mid-Outbreak Flip (BLUE 30 · RED 31)"),
        ("hud_03_last_survivor.png", nm_fr, "LAST SURVIVOR Near-Miss Dodge (BLUE 1 · RED 60)"),
        ("hud_04_infected_100pct.png", min(n_frames - 1, all_red_frame + 15), "Final Capture Grand Shockwave (100% INFECTED)"),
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
            f"[infect_2d/hud] Wrote {out_p} (f{fr_c:04d}, t={fr_c/fps:.2f}s) — {desc} | "
            f"BLUE={dc[0]['minimal_val']} RED={dc[1]['minimal_val']} | "
            f"hook_a={cfg['hook_alpha']:.2f} ban={cfg['banner_text']!r} ft={cfg['footer_text']!r}",
            flush=True,
        )
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Minimal HUD compositor & previewer for infect_2d.")
    parser.add_argument("--preview-hud", action="store_true", help="Write synthetic 1080x1920 HUD preview PNGs.")
    parser.add_argument("args", nargs="*", help="[sim.npz out_dir] or [sim.npz frames_dir audio.wav out.mp4]")
    ns = parser.parse_args()

    if ns.preview_hud:
        sim_p = Path(ns.args[0]) if len(ns.args) >= 1 else Path("/home/lm1/88lab/infect_2d/sim.npz")
        out_d = Path(ns.args[1]) if len(ns.args) >= 2 else Path("/home/lm1/88lab/infect_2d/hud_checks")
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
        minimal=True,
    )
    print(f"[infect_2d/hud] Encoded final video -> {out_mp4}", flush=True)


if __name__ == "__main__":
    main()
