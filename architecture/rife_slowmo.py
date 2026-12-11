"""Slow a clip down with RIFE (AI frame interpolation) on the GPU.

Why: when a Flow clip is shorter than its template slot, the builder stretches
it. ffmpeg's minterpolate does that by blending motion-compensated blocks,
which softens every made-up frame (~15-20% less detail, measured 2026-12-10)
and can warp edges. RIFE predicts each in-between frame properly, so the
slowed clip stays as crisp as the source.

Setup (once per PC, see docs/google-flow.md -> "Slow motion"):
  python3 -m venv ~/rifeenv
  ~/rifeenv/bin/pip install torch numpy --index-url https://download.pytorch.org/whl/cu128 \
      --extra-index-url https://pypi.org/simple
  git clone --depth 1 https://github.com/hzwer/Practical-RIFE.git ~/rife/repo
  RIFE v4.26 weights + train_log code -> ~/rife/repo/train_log/, from the
  AUTHOR's own Hugging Face repo (verified 2026-12-11):
  https://huggingface.co/hzwer/RIFE/resolve/main/RIFEv4.26_0921.zip
  sha256 1fa9b9cda3d9b8c3e301359e2595960902f97bf926c08598b0e9957a3f3f760e
  (matches the LFS id Hugging Face lists; code identical to the reviewed
  copy; MIT). Don't use third-party mirrors.

Usage (the builder calls this; run it with the venv's python):
  ~/rifeenv/bin/python architecture/rife_slowmo.py IN OUT --offset 0.1 \
      --stretch 1.25 --frames 115 --fps 30
"""
import argparse
import math
import os
import subprocess
import sys

import numpy as np
import torch
import torch.nn.functional as F

RIFE_DIR = os.path.expanduser(os.environ.get("RIFE_DIR", "~/rife/repo"))
sys.path.insert(0, RIFE_DIR)
from train_log.IFNet_HDv3 import IFNet  # noqa: E402  (needs RIFE_DIR on the path)


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height,r_frame_rate", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True).stdout.strip().split(",")
    num, den = out[2].split("/")
    return int(out[0]), int(out[1]), float(num) / float(den)


def read_frames(path, width, height):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, height, width, 3)


def load_model(device):
    net = IFNet().to(device).eval()
    # weights_only: the .pkl is a plain state dict; refuse anything that would run code
    state = torch.load(os.path.join(RIFE_DIR, "train_log", "flownet.pkl"),
                       map_location=device, weights_only=True)
    net.load_state_dict({k.replace("module.", ""): v for k, v in state.items()}, strict=False)
    return net


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--offset", type=float, default=0.0, help="seconds skipped at the clip start")
    ap.add_argument("--stretch", type=float, required=True, help="1.25 = play 25%% slower")
    ap.add_argument("--frames", type=int, required=True, help="exact output frame count")
    ap.add_argument("--fps", type=int, default=30)
    args = ap.parse_args()

    width, height, src_fps = probe(args.src)
    frames = read_frames(args.src, width, height)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    net = load_model(device)

    # RIFE wants sizes that are multiples of 128 at scale 1.0
    pad_h = math.ceil(height / 128) * 128 - height
    pad_w = math.ceil(width / 128) * 128 - width

    def to_tensor(frame):
        t = torch.from_numpy(frame.copy()).to(device).permute(2, 0, 1).float().unsqueeze(0) / 255.0
        return F.pad(t, (0, pad_w, 0, pad_h))

    encoder = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{width}x{height}", "-r", str(args.fps), "-i", "-",
         "-c:v", "libx264", "-crf", "12", "-preset", "slow", "-pix_fmt", "yuv420p", args.dst],
        stdin=subprocess.PIPE)

    last = len(frames) - 1
    with torch.no_grad():
        for n in range(args.frames):
            # where this output frame sits in the source, in source-frame units
            pos = (args.offset + n / args.fps / args.stretch) * src_fps
            i = min(int(math.floor(pos)), last)
            frac = pos - i
            if i >= last or frac < 0.02:
                out = frames[i]  # on (or past) a real frame: use it as is
            elif frac > 0.98:
                out = frames[i + 1]
            else:
                imgs = torch.cat((to_tensor(frames[i]), to_tensor(frames[i + 1])), 1)
                _, _, merged = net(imgs, frac, [16, 8, 4, 2, 1])
                pred = merged[-1][0, :, :height, :width].clamp(0, 1)
                out = (pred.permute(1, 2, 0) * 255).round().byte().cpu().numpy()
            encoder.stdin.write(np.ascontiguousarray(out).tobytes())
    encoder.stdin.close()
    if encoder.wait() != 0:
        sys.exit("ffmpeg encode failed")


if __name__ == "__main__":
    main()
