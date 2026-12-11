"""Upscale a clip with Real-ESRGAN (realesr-general-x4v3) on the GPU.

Why: Instagram keeps Reels up to 1440x2560 (reelpost/README.md), but Flow
only gives us 1080p. A plain resize just blurs the 1080p up; Real-ESRGAN
cleans compression blotches and sharpens edges without inventing new
objects (tested 2026-12-11 on the moon Reel: crisper tree edges, clean moon
surface). The model runs x4, then we area-downscale to the target size,
which also averages out any frame-to-frame noise from the per-frame model.

Weights: the author's own GitHub release (xinntao/Real-ESRGAN v0.2.5.0,
realesr-general-x4v3.pth, sha256 8dc7edb9…bece96292), in ~/rife/esrgan-w/.
Loaded with weights_only=True (plain tensors; nothing executes).
Run with the RIFE venv: ~/rifeenv/bin/python architecture/sr_upscale.py IN OUT --size 1440x2560
"""
import argparse
import os
import subprocess
import sys

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

WEIGHTS = os.path.expanduser(os.environ.get("ESRGAN_WEIGHTS", "~/rife/esrgan-w/realesr-general-x4v3.pth"))


class SRVGGNetCompact(nn.Module):
    """Real-ESRGAN's compact network (copied from xinntao/Real-ESRGAN
    realesrgan/archs/srvgg_arch.py, prelu variant, without basicsr)."""

    def __init__(self, num_in_ch=3, num_out_ch=3, num_feat=64, num_conv=32, upscale=4):
        super().__init__()
        self.upscale = upscale
        self.body = nn.ModuleList([nn.Conv2d(num_in_ch, num_feat, 3, 1, 1), nn.PReLU(num_parameters=num_feat)])
        for _ in range(num_conv):
            self.body.append(nn.Conv2d(num_feat, num_feat, 3, 1, 1))
            self.body.append(nn.PReLU(num_parameters=num_feat))
        self.body.append(nn.Conv2d(num_feat, num_out_ch * upscale * upscale, 3, 1, 1))
        self.upsampler = nn.PixelShuffle(upscale)

    def forward(self, x):
        out = x
        for layer in self.body:
            out = layer(out)
        return self.upsampler(out) + F.interpolate(x, scale_factor=self.upscale, mode="nearest")


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout.strip().split(",")
    return int(out[0]), int(out[1]), out[2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--size", default="1440x2560")
    args = ap.parse_args()
    out_w, out_h = map(int, args.size.split("x"))
    width, height, rate = probe(args.src)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    state = torch.load(WEIGHTS, map_location=device, weights_only=True)
    net = SRVGGNetCompact().to(device).eval()
    net.load_state_dict(state.get("params", state))
    if device.type == "cuda":
        net = net.half()

    reader = subprocess.Popen(["ffmpeg", "-v", "error", "-i", args.src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                              stdout=subprocess.PIPE)
    writer = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                               "-s", f"{out_w}x{out_h}", "-r", rate, "-i", "-",
                               "-c:v", "libx264", "-crf", "12", "-preset", "slow", "-pix_fmt", "yuv420p", args.dst],
                              stdin=subprocess.PIPE)
    frame_bytes = width * height * 3
    count = 0
    with torch.no_grad():
        while True:
            buf = reader.stdout.read(frame_bytes)
            if len(buf) < frame_bytes:
                break
            img = torch.from_numpy(np.frombuffer(buf, np.uint8).reshape(height, width, 3).copy())
            x = img.to(device).permute(2, 0, 1)[None].float() / 255.0
            if device.type == "cuda":
                x = x.half()
            y = net(x).float().clamp(0, 1)
            # area resize: an exact average of the x4 pixels, no ringing
            y = F.interpolate(y, size=(out_h, out_w), mode="area")
            writer.stdin.write((y[0].permute(1, 2, 0) * 255).round().byte().cpu().numpy().tobytes())
            count += 1
    writer.stdin.close()
    if writer.wait() != 0 or reader.wait() != 0:
        sys.exit("ffmpeg failed")
    print(f"{args.dst}: {count} frames at {out_w}x{out_h}")


if __name__ == "__main__":
    main()
