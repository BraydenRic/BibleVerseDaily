"""Crisp Minimal Chapter-Title HUD & H.264 Compositor for `magnet_escalation_3d`
("50 Magnet Power" -> "250 Magnet Power" -> "1000 Magnet Power").

    ~/rifeenv/bin/python hud_encode.py <sim.npz> <frames_dir> <audio.wav> <out.mp4>
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_CANDS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/mnt/c/Windows/Fonts/segoeuib.ttf",
    "/mnt/c/Windows/Fonts/arialbd.ttf",
]


def load_font(sz: int):
    for fp in FONT_CANDS:
        if Path(fp).exists():
            return ImageFont.truetype(fp, sz)
    return ImageFont.load_default()


def main():
    sim_p, frames_dir, audio_wav, out_mp4 = map(Path, sys.argv[1:5])
    sim = np.load(sim_p)
    fps = int(sim["fps"])
    ch_fr = int(sim["ch_frames"])
    total_fr = int(sim["total_frames"])
    labels = [str(x) for x in sim["labels"]]

    f0 = Image.open(frames_dir / "f_0000.png")
    W, H = f0.size
    f0.close()
    font = load_font(76)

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

    for fr in range(total_fr):
        ci = min(len(labels) - 1, fr // ch_fr)
        lbl = labels[ci]
        im = Image.open(frames_dir / f"f_{fr:04d}.png").convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(ov)
        bbox = dr.textbbox((0, 0), lbl, font=font)
        tw = bbox[2] - bbox[0]
        tx = (W - tw) // 2
        ty = int(H * 0.125)
        # Subtle crisp drop shadow matching @kawaken_3dcg clean typography
        dr.text((tx + 3, ty + 4), lbl, font=font, fill=(0, 0, 0, 120))
        dr.text((tx, ty), lbl, font=font, fill=(255, 255, 255, 250))
        comp = Image.alpha_composite(im, ov).convert("RGB")
        proc.stdin.write(comp.tobytes())

    proc.stdin.close()
    assert proc.wait() == 0, "ffmpeg failed encoding magnet_escalation_3d"
    print(f"[magnet_escalation_3d] Encoded -> {out_mp4} ({out_mp4.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
