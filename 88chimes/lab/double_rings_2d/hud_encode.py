"""Minimalist Apple/Linear HUD & Upload-Safe H.264 Compositor for `double_rings_2d` (`midnight_jewel`).

    ~/rifeenv/bin/python hud_encode.py <sim.npz> <frames_dir> <audio.wav> <out.mp4>
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

LAB_DIR = Path(__file__).resolve().parent.parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import elevated_hud as ehud  # noqa: E402

THEME = "midnight_jewel"
HOOK_TEXT = "Every bounce, it doubles"


def smoothstep(u: float) -> float:
    c = max(0.0, min(1.0, float(u)))
    return c * c * (3.0 - 2.0 * c)


def main():
    sim_p, frames_dir, audio_wav, out_mp4 = map(Path, sys.argv[1:5])
    sim = np.load(sim_p)
    fps = int(sim["fps"])
    n_frames = int(sim["n_frames"])
    ball_count = sim["ball_count"]
    t_sh = sim["t_ring_shatter"]
    mile_t = [float(x) for x in sim["milestone_t"][1:] if float(x) > 0.0]

    # Probe frame dimensions from f_0000.png
    f0 = Image.open(frames_dir / "f_0000.png")
    W, H = f0.size
    f0.close()

    cmd = [
        "ffmpeg", "-nostdin", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
        "-i", str(audio_wav),
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-maxrate", "20M", "-bufsize", "40M",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest", str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    for fr in range(n_frames):
        t = fr / float(fps)
        cnt = int(ball_count[fr])
        im = Image.open(frames_dir / f"f_{fr:04d}.png").convert("RGBA")

        if t < 0.12:
            hook_a = 0.0
        elif t < 0.30:
            hook_a = smoothstep((t - 0.12) / 0.18)
        elif t <= 3.30:
            hook_a = 1.0
        elif t < 4.10:
            hook_a = 1.0 - smoothstep((t - 3.30) / 0.80)
        else:
            hook_a = 0.0

        # Banner callout on each of the 3 ring shatters!
        banner_text = ""
        banner_rgb = (130, 232, 255)
        banner_a = 0.0
        if t >= float(t_sh[2]):
            banner_text = "ALL 3 RINGS SHATTERED"
            banner_rgb = (232, 245, 255)
            banner_a = smoothstep((t - float(t_sh[2])) / 0.22)
        elif float(t_sh[1]) <= t < float(t_sh[1]) + 2.2:
            banner_text = "RING 2 BROKEN"
            banner_rgb = (224, 146, 255)
            dt = t - float(t_sh[1])
            banner_a = smoothstep(dt / 0.18) if dt < 1.5 else (1.0 - smoothstep((dt - 1.5) / 0.7))
        elif float(t_sh[0]) <= t < float(t_sh[0]) + 2.2:
            banner_text = "RING 1 BROKEN"
            banner_rgb = (124, 238, 255)
            dt = t - float(t_sh[0])
            banner_a = smoothstep(dt / 0.18) if dt < 1.5 else (1.0 - smoothstep((dt - 1.5) / 0.7))

        # Active ring indicator label
        if t < float(t_sh[0]):
            lbl = "RING 1 / 3  ·  BALLS"
        elif t < float(t_sh[1]):
            lbl = "RING 2 / 3  ·  BALLS"
        elif t < float(t_sh[2]):
            lbl = "RING 3 / 3  ·  BALLS"
        else:
            lbl = "BALLS"

        im = ehud.overlay_clean_hud(
            im,
            theme_name=THEME,
            minimal=True,
            hook_text=HOOK_TEXT if hook_a > 0.02 else "",
            hook_alpha=hook_a,
            counter_text=str(cnt),
            label_text=lbl,
            progress=None,
            banner_text=banner_text if banner_a > 0.02 else "",
            banner_rgb=banner_rgb,
            banner_alpha=banner_a,
            footer_text="",
            footer_alpha=0.0,
        )
        proc.stdin.write(im.convert("RGB").tobytes())

    proc.stdin.close()
    assert proc.wait() == 0, "ffmpeg failed encoding double_rings_2d"
    print(f"[double_rings_2d] Encoded final video -> {out_mp4} ({out_mp4.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
