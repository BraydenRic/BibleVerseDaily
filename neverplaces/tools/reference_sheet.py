"""Download reel thumbnails listed as 'code views url' lines and tile them into one labeled sheet."""
import subprocess, sys, pathlib, urllib.request
name, listing = sys.argv[1], pathlib.Path(sys.argv[2])
out = listing.parent / name
out.mkdir(exist_ok=True)
tiles = []
for n, line in enumerate(l for l in listing.read_text().splitlines() if l.strip()):
    code, views, url = line.split(" ", 2)
    path = out / f"{n:02d}.jpg"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    path.write_bytes(urllib.request.urlopen(req, timeout=30).read())
    tiles.append((path, views))
inputs, filters = [], []
for i, (path, views) in enumerate(tiles):
    inputs += ["-i", str(path)]
    filters.append(f"[{i}:v]scale=240:360:force_original_aspect_ratio=increase,crop=240:360,"
                   f"drawbox=y=330:w=240:h=30:color=black@0.7:t=fill,"
                   f"drawtext=text='{views}':x=8:y=336:fontsize=20:fontcolor=white[t{i}]")
cols = min(len(tiles), 8)
layout = "|".join(f"{(i % cols) * 240}_{(i // cols) * 360}" for i in range(len(tiles)))
filters.append("".join(f"[t{i}]" for i in range(len(tiles))) + f"xstack=inputs={len(tiles)}:layout={layout}[o]")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filters),
                "-map", "[o]", "-frames:v", "1", str(listing.parent / f"{name}.jpg")], check=True)
print(listing.parent / f"{name}.jpg")
