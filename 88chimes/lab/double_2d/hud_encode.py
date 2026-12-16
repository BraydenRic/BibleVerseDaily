"""Minimalist Apple/Linear HUD & Upload-Safe H.264 Compositor for `double_2d` (`obsidian_gold`).

Usage:
    # Full encode from rendered Cycles frames + mastered WAV:
    ~/rifeenv/bin/python hud_encode.py <sim.npz> <frames_dir> <audio.wav> <out.mp4>

    # Generate synthetic 1080x1920 HUD preview PNGs (CPU-only, exact 95mm camera geometry!):
    ~/rifeenv/bin/python hud_encode.py --preview-hud [sim.npz] [out_dir]

Defaults for --preview-hud:
    sim.npz -> /home/lm1/88lab/double_2d/sim.npz
    out_dir -> /home/lm1/88lab/double_2d/hud_checks/

Design (`minimal=True` — ZERO boxes, ZERO pills, ZERO progress bars!):
  - Opening hook (0.2s -> fades cleanly out at ~4.0s): "Every bounce, it doubles"
  - Floating tabular stat: BALLS / 1 -> 2 -> 4 -> ... -> 128 (pulses warm champagne-gold
    on every power-of-2 doubling milestone!)
  - Borderless climax accent on shatter: OVERFLOW (cleanly in vacated hook slot above 128).
"""
from __future__ import annotations

import argparse
import math
import subprocess
import sys
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

LAB_DIR = Path(__file__).resolve().parent.parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import elevated_hud as ehud  # noqa: E402

THEME = "obsidian_gold"
HOOK_TEXT = "Every bounce, it doubles"

# Curated obsidian_gold high-contrast typography accents
RGB_GOLD_CLIMAX = (255, 208, 114)
RGB_PULSE_BRIGHT = (255, 240, 196)
RGB_PULSE_GLOW = (255, 194, 78)


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    s = h.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def _smoothstep(u: float) -> float:
    c = max(0.0, min(1.0, float(u)))
    return c * c * (3.0 - 2.0 * c)


def make_hud_fn(sim: np.lib.npyio.NpzFile) -> Callable[[int], tuple[dict, float]]:
    """Build frame-exact HUD callback returning (overlay_clean_hud kwargs, doubling_pulse_0_to_1)."""
    fps = int(sim["fps"])
    n_frames = int(sim["n_frames"])
    shatter_frame = int(sim["shatter_frame"])
    t_shatter = float(sim["t_shatter"])
    ball_count = sim["ball_count"]
    # Power-of-2 doubling milestones (2, 4, 8, 16, 32, 64, 128)
    milestone_t = np.array([float(x) for x in sim["milestone_t"][1:] if float(x) > 0.0], dtype=np.float64)

    def hud_for_frame(fr: int) -> tuple[dict, float]:
        fr_c = max(0, min(n_frames - 1, int(fr)))
        t = fr_c / float(fps)
        cnt = int(ball_count[fr_c])

        # 1) Opening hook: appears at ~0.15s..0.30s, holds cleanly, fades out cleanly by ~4.05s!
        if t < 0.12:
            hook_alpha = 0.0
        elif t < 0.30:
            hook_alpha = _smoothstep((t - 0.12) / 0.18)
        elif t <= 3.20:
            hook_alpha = 1.0
        elif t < 4.05:
            hook_alpha = 1.0 - _smoothstep((t - 3.20) / 0.85)
        else:
            hook_alpha = 0.0

        # 2) Subtle warm-gold numeral pulse on every doubling milestone (2, 4, 8, 16, 32, 64, 128)!
        pulse = 0.0
        for mt in milestone_t:
            dt = t - float(mt)
            if 0.0 <= dt < 0.45:
                pulse = max(pulse, (1.0 - dt / 0.45) ** 1.55)
        # Also pulse softly right on shatter!
        if 0.0 <= (t - t_shatter) < 0.55:
            pulse = max(pulse, (1.0 - (t - t_shatter) / 0.55) ** 1.45)

        # 3) Floating tabular stat (ZERO boxes, ZERO pills, ZERO bars!)
        label_text = "BALLS"
        counter_text = str(cnt)

        # 4) Single borderless climax accent on shatter: OVERFLOW (cleanly in vacated hook slot!)
        banner_text = ""
        banner_rgb = RGB_GOLD_CLIMAX
        banner_alpha = 0.0
        if fr_c >= shatter_frame:
            banner_text = "OVERFLOW"
            banner_rgb = RGB_GOLD_CLIMAX
            banner_alpha = _smoothstep((t - t_shatter) / 0.20)

        cfg = dict(
            minimal=True,
            hook_text=HOOK_TEXT if hook_alpha > 0.02 else "",
            hook_alpha=hook_alpha,
            counter_text=counter_text,
            label_text=label_text,
            progress=None,
            banner_text=banner_text,
            banner_rgb=banner_rgb,
            banner_alpha=banner_alpha,
            footer_text="",
            footer_alpha=0.0,
        )
        return cfg, float(pulse)

    return hud_for_frame


def composite_frame_hud(
    img: Image.Image,
    cfg: dict,
    pulse: float = 0.0,
) -> Image.Image:
    """Apply `elevated_hud.overlay_clean_hud(..., minimal=True)` + subtle warm-gold doubling pulse."""
    base = ehud.overlay_clean_hud(img, theme_name=THEME, **cfg)
    if pulse <= 0.02 or not cfg.get("counter_text"):
        return base

    # Pure typographic warm-gold brighten + tight soft luminous halo over the floating numeral (ZERO boxes!)
    w, h = base.size
    sc = w / 1080.0
    cx = w // 2
    max_w = 656.0 * sc
    stat_y = int(round(382 * sc))
    cnt_txt = str(cfg["counter_text"])

    glow_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)
    f_cnt = ehud._fit_font_width(gd, cnt_txt, 48.0 * sc, weight=700, max_width=max_w, min_size=30.0 * sc)
    ehud.draw_rich_tabular_centered(
        gd, cx, stat_y,
        [(cnt_txt, (*RGB_PULSE_GLOW, int(round(175 * pulse))))],
        f_cnt, shadow=(0, 0, 0, 0),
    )
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=max(1.0, 6.5 * sc)))

    crisp_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(crisp_layer)
    ehud.draw_rich_tabular_centered(
        cd, cx, stat_y,
        [(cnt_txt, (*RGB_PULSE_BRIGHT, int(round(235 * pulse))))],
        f_cnt, shadow=(0, 0, 0, 0),
    )

    out = Image.alpha_composite(base.convert("RGBA"), glow_layer)
    out = Image.alpha_composite(out, crisp_layer)
    return out.convert("RGB")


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
    rng = np.random.default_rng(8808 + fr)
    grain = rng.normal(0.0, 0.9, (h, w)).astype(np.float32)
    bg = np.stack([
        np.clip(r_ch + grain, 0, 255),
        np.clip(g_ch + grain, 0, 255),
        np.clip(b_ch + grain, 0, 255),
    ], axis=2).astype(np.uint8)
    img = Image.fromarray(bg, mode="RGB").convert("RGBA")

    # 2) Machined recessed circular groove behind ring (r=1.03 +/- 0.045)
    groove_l = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(groove_l)
    rg = 1.03 * px_per_m
    gd.ellipse((cx - rg, cy - rg, cx + rg, cy + rg), outline=(6, 8, 12, 235), width=int(round(0.090 * px_per_m)))
    img = Image.alpha_composite(img, groove_l)

    r_in = float(sim["r_in"])
    r_out = float(sim["r_out"])
    r_mid = r_in + (r_out - r_in) * 0.68
    shatter_frame = int(sim["shatter_frame"])
    fps = int(sim["fps"])
    tv = fr / float(fps)

    sh_l = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh_d = ImageDraw.Draw(sh_l)
    sh_dx, sh_dy = 15.0, 19.0

    fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fg)

    # 3) Two-Tone Obsidian-Gold Ring OR 16 Shattered Chamfered Shards
    if fr < shatter_frame:
        jx = float(sim["ring_jitter"][fr, 0])
        jz = float(sim["ring_jitter"][fr, 1])
        stress = float(sim["ring_stress"][fr])
        r_ang = float(sim["ring_rot"][fr])
        ox, oz = w2p(jx, jz)

        # Contact shadow
        r_sh = 1.03 * px_per_m
        sh_d.ellipse(
            (ox - r_sh + sh_dx, oz - r_sh + sh_dy, ox + r_sh + sh_dx, oz + r_sh + sh_dy),
            outline=(2, 3, 6, 155), width=int(round((r_out - r_in) * px_per_m)),
        )
        # Outer forged obsidian collar + inner 18k brushed gold ring
        r_ob = 0.5 * (r_mid + r_out) * px_per_m
        fd.ellipse(
            (ox - r_ob, oz - r_ob, ox + r_ob, oz + r_ob),
            outline=(36, 43, 56, 255), width=max(4, int(round((r_out - r_mid) * px_per_m))),
        )
        r_au = 0.5 * (r_in + r_mid) * px_per_m
        gold_rgb = (
            min(255, int(223 + 30 * stress)),
            min(255, int(186 + 38 * stress)),
            min(255, int(110 + 20 * stress)),
            255,
        )
        fd.ellipse(
            (ox - r_au, oz - r_au, ox + r_au, oz + r_au),
            outline=gold_rgb, width=max(6, int(round((r_mid - r_in) * px_per_m))),
        )
        # Hairline glowing fracture seams under overflow pressure
        if stress > 0.12:
            c_a = int(min(255, stress * 255))
            for ang_d in sim["shard_split_deg"]:
                aa = r_ang + math.radians(float(ang_d))
                p0 = w2p(jx + (r_in + 0.004) * math.cos(aa), jz + (r_in + 0.004) * math.sin(aa))
                p1 = w2p(jx + (r_out - 0.004) * math.cos(aa), jz + (r_out - 0.004) * math.sin(aa))
                fd.line([p0, p1], fill=(255, 210, 108, c_a), width=3)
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
            for a in np.linspace(a0_l, a1_l, 14):
                lx_o, lz_o = r_out * math.cos(a) - cxl, r_out * math.sin(a) - czl
                lx_i, lz_i = r_in * math.cos(a) - cxl, r_in * math.sin(a) - czl
                pts_o.append(w2p(px_w + lx_o * ca - lz_o * sa, pz_w + lx_o * sa + lz_o * ca))
                pts_i.append(w2p(px_w + lx_i * ca - lz_i * sa, pz_w + lx_i * sa + lz_i * ca))
            poly = pts_o + pts_i[::-1]
            sh_d.polygon([(x + sh_dx, y + sh_dy) for x, y in poly], fill=(2, 3, 6, 130))
            fd.polygon(poly, fill=(223, 186, 110, 255), outline=(56, 66, 84, 255))

    # 4) Active Gold-Amber-Ivory Ceramic Marbles
    gen_rgbs = [_hex_to_rgb(str(hx)) for hx in sim["gen_palette_hex"]]
    pos_f = sim["ball_pos"][fr]
    rad_f = sim["ball_rad"][fr]
    gen_f = sim["ball_gen"][fr]
    n_act = int(sim["ball_count"][fr])

    for i in range(n_act):
        br = float(rad_f[i])
        if br <= 1e-4:
            continue
        bx, bz = float(pos_f[i, 0]), float(pos_f[i, 1])
        bpx, bpy_ = w2p(bx, bz)
        rpx = br * px_per_m
        sh_d.ellipse(
            (bpx - rpx + sh_dx * 0.65, bpy_ - rpx + sh_dy * 0.65,
             bpx + rpx + sh_dx * 0.65, bpy_ + rpx + sh_dy * 0.65),
            fill=(2, 3, 6, 130),
        )

    sh_l = sh_l.filter(ImageFilter.GaussianBlur(radius=11))
    img = Image.alpha_composite(img, sh_l)
    img = Image.alpha_composite(img, fg)

    marbles_l = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    md = ImageDraw.Draw(marbles_l)
    for i in range(n_act):
        br = float(rad_f[i])
        if br <= 1e-4:
            continue
        bx, bz = float(pos_f[i, 0]), float(pos_f[i, 1])
        bpx, bpy_ = w2p(bx, bz)
        rpx = br * px_per_m
        col = gen_rgbs[min(len(gen_rgbs) - 1, int(gen_f[i]))]
        md.ellipse((bpx - rpx, bpy_ - rpx, bpx + rpx, bpy_ + rpx), fill=(*col, 255))
        # Subtle top-left softbox specular highlight
        md.ellipse(
            (bpx - rpx * 0.56, bpy_ - rpx * 0.60, bpx - rpx * 0.10, bpy_ - rpx * 0.14),
            fill=(255, 250, 236, 170),
        )

    # 5) Active Gold Shockwave Rings
    wave_t = sim["wave_t"]
    wave_dur = sim["wave_dur"]
    for k in range(len(wave_t)):
        age = tv - float(wave_t[k])
        wd = float(wave_dur[k])
        if 0.0 <= age < wd:
            u_w = age / wd
            r_now = (float(sim["wave_r0"][k]) + (float(sim["wave_r1"][k]) - float(sim["wave_r0"][k])) * (1.0 - (1.0 - u_w) ** 2.3)) * px_per_m
            wx, wz = w2p(float(sim["wave_x"][k]), float(sim["wave_z"][k]))
            al = int(round(220 * ((1.0 - u_w) ** 1.8)))
            md.ellipse((wx - r_now, wz - r_now, wx + r_now, wz + r_now), outline=(255, 226, 146, al), width=max(2, int(round(6 * (1.0 - 0.6 * u_w)))))

    img = Image.alpha_composite(img, marbles_l)
    return img.convert("RGB")


def generate_hud_previews(sim_path: Path, out_dir: Path) -> list[Path]:
    """Write 4 synthetic 1080x1920 HUD preview PNGs covering all key pacing & climax beats."""
    sim = np.load(str(sim_path))
    fps = int(sim["fps"])
    n_frames = int(sim["n_frames"])
    hud_fn = make_hud_fn(sim)
    out_dir.mkdir(parents=True, exist_ok=True)

    ms_f = sim["milestone_frames"]
    sh_f = int(sim["shatter_frame"])

    beats = [
        ("hud_01_act1_hook_double.png", int(ms_f[1]) + 4, "Act 1 Opening Hook + 1->2 Gold Pulse"),
        ("hud_02_act2_cascade16.png", int(ms_f[4]) + 4, "Act 2 Escalating Cascade (16 Balls Pulse)"),
        ("hud_03_act3_overflow128.png", sh_f - 10, "Act 3 Critical Overflow (128 Balls + Cracks)"),
        ("hud_04_act4_shatter_overflow.png", sh_f + 30, "Act 4 Shatter Climax (16 Shards + OVERFLOW)"),
    ]

    written: list[Path] = []
    for fname, fr, desc in beats:
        fr_c = max(0, min(n_frames - 1, fr))
        base = _render_synthetic_frame(sim, fr_c)
        cfg, pulse = hud_fn(fr_c)
        comp = composite_frame_hud(base, cfg, pulse=pulse)
        out_p = out_dir / fname
        comp.save(str(out_p))
        written.append(out_p)
        print(
            f"[double_2d/hud] Wrote {out_p} (f{fr_c:04d}, t={fr_c/fps:.2f}s) — {desc} | "
            f"hook={cfg['hook_text']!r} a={cfg['hook_alpha']:.2f} | "
            f"cnt={cfg['counter_text']!r} pulse={pulse:.2f} | ban={cfg['banner_text']!r}",
            flush=True,
        )
    return written


def encode_final_mp4(
    sim_path: Path,
    frame_dir: Path,
    audio_wav: Path,
    out_mp4: Path,
) -> None:
    """Stream rendered Cycles PNG frames + minimal obsidian_gold HUD directly into upload-safe H.264 MP4."""
    sim = np.load(str(sim_path))
    n_frames = int(sim["n_frames"])
    fps = int(sim["fps"])
    hud_fn = make_hud_fn(sim)

    first = Image.open(frame_dir / "f_0000.png")
    w, h = first.size
    first.close()

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
        "-i", str(audio_wav),
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-maxrate", "22M", "-bufsize", "11M",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    for fr in range(n_frames):
        im = Image.open(frame_dir / f"f_{fr:04d}.png").convert("RGB")
        cfg, pulse = hud_fn(fr)
        im = composite_frame_hud(im, cfg, pulse=pulse)
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg HUD encode failed with code {ret}")
    print(f"[double_2d/hud] Encoded final video -> {out_mp4}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Minimalist HUD compositor & previewer for double_2d.")
    parser.add_argument("--preview-hud", action="store_true", help="Write synthetic 1080x1920 HUD preview PNGs.")
    parser.add_argument("args", nargs="*", help="[sim.npz out_dir] or [sim.npz frames_dir audio.wav out.mp4]")
    ns = parser.parse_args()

    if ns.preview_hud:
        sim_p = Path(ns.args[0]) if len(ns.args) >= 1 else Path("/home/lm1/88lab/double_2d/sim.npz")
        out_d = Path(ns.args[1]) if len(ns.args) >= 2 else Path("/home/lm1/88lab/double_2d/hud_checks")
        generate_hud_previews(sim_p, out_d)
        return

    if len(ns.args) < 4:
        parser.error("Full encode requires: <sim.npz> <frames_dir> <audio.wav> <out.mp4>")
    encode_final_mp4(Path(ns.args[0]), Path(ns.args[1]), Path(ns.args[2]), Path(ns.args[3]))


if __name__ == "__main__":
    main()
