"""Minimalist Apple/Linear HUD & H.264 Compositor for `double_honest_2d` (100% Honest Doubling).

- Opening hook (0.15s -> fades cleanly out by 3.6s): "Every bounce, it doubles"
- Live frame-exact floating counter: BALLS / 1 -> 2 -> 3 -> ... -> 256
  (updates on the EXACT frame of every genuine wall split!)
- ZERO forced shatter banners, ZERO boxes, ZERO progress bars.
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

THEME = "obsidian_gold"
HOOK_TEXT = "Every bounce, it doubles"


def _smoothstep(u: float) -> float:
    c = max(0.0, min(1.0, float(u)))
    return c * c * (3.0 - 2.0 * c)


def encode_video(sim_path: Path, frames_dir: Path, audio_wav: Path, out_mp4: Path) -> None:
    sim = np.load(sim_path, allow_pickle=True)
    fps = int(sim["fps"])
    n_frames = int(sim["n_frames"])
    ball_count = sim["ball_count"]

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen([
        "ffmpeg", "-nostdin", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(fps), "-i", "pipe:0",
        "-i", str(audio_wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart",
        str(out_mp4),
    ], stdin=subprocess.PIPE)

    for fr in range(n_frames):
        t = fr / float(fps)
        cnt = int(ball_count[fr])
        if t < 0.12:
            hook_a = 0.0
        elif t < 0.30:
            hook_a = _smoothstep((t - 0.12) / 0.18)
        elif t <= 3.00:
            hook_a = 1.0
        elif t < 3.70:
            hook_a = 1.0 - _smoothstep((t - 3.00) / 0.70)
        else:
            hook_a = 0.0

        im = Image.open(frames_dir / f"frame_{fr:04d}.png").convert("RGB")
        # Clean minimalist hook ONLY ("Every bounce, it doubles" fades out at ~3.5s) — NO counter!
        if hook_a > 0.02:
            im = ehud.overlay_clean_hud(
                im,
                theme_name=THEME,
                minimal=True,
                hook_text=HOOK_TEXT,
                hook_alpha=hook_a,
                counter_text="",
                label_text="",
                progress=None,
                banner_text="",
                banner_alpha=0.0,
                footer_text="",
                footer_alpha=0.0,
            )
        ff.stdin.write(im.tobytes())

    ff.stdin.close()
    rc = ff.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed with exit code {rc}")
    print(f"[double_honest_2d] Encoded final video -> {out_mp4} ({out_mp4.stat().st_size / 1e6:.2f} MB)")


def main() -> None:
    sim_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/double_honest_2d/sim.npz")
    frames_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/mnt/c/Users/brays/AppData/Local/Temp/double_honest_2d/frames")
    audio_wav = Path(sys.argv[3]) if len(sys.argv) > 3 else Path("/home/lm1/88lab/double_honest_2d/double_honest_2d.wav")
    out_mp4 = Path(sys.argv[4]) if len(sys.argv) > 4 else Path("/home/lm1/88lab/double_honest_2d/double_honest_2d_FINAL.mp4")
    encode_video(sim_path, frames_dir, audio_wav, out_mp4)


if __name__ == "__main__":
    main()
