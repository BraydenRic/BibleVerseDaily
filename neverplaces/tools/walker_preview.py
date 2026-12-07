# Preview builder from 2026-12-07 (scratch tool, kept for reference).
# Inputs: images downloaded from the Flow collection never.places into a local folder next to this script
# ("walker/np-walker-1..7.jpg" or "side/np-side-NN.jpg"); paths below are relative to that folder.
# The sideways version here still uses the old intro and transpose=2: switch to transpose=1 and
# neverplaces/intro.py (counterclockwise) before reusing it.
"""Preview: walker images switching on the shader song's beats (static images, no video credits)."""
import subprocess, pathlib
D = pathlib.Path(__file__).parent / "walker"
SONG = str(pathlib.Path(__file__).resolve().parents[1] / "sounds" / "shader.m4a")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FPS, TOTAL = 30, 27.42
FIRST, BEAT = 4.69, 1.335            # first big hit, then one hit per beat (beats.py)
imgs = [D / f"np-walker-{i}.jpg" for i in range(1, 8)]
cuts = [0.0, FIRST]
while cuts[-1] + BEAT < TOTAL - 0.2:
    cuts.append(round(cuts[-1] + BEAT, 3))
frames = [round(c * FPS) for c in cuts] + [round(TOTAL * FPS)]
order = [imgs[0]] + [imgs[1 + (k % 6)] if k < 6 else imgs[k % 7] for k in range(len(cuts) - 1)]
parts = []
for k in range(len(cuts)):
    n = frames[k + 1] - frames[k]
    out = D / f"seg{k:02d}.mp4"
    # Slow push-in over the intro, a small zoom "kick" on each beat cut.
    zoom = "1+0.06*on/%d" % n if k == 0 else "1.05-0.05*min(on/6\\,1)"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(order[k]), "-vf",
                    f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
                    f"zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x1920:fps={FPS},format=yuv420p",
                    "-frames:v", str(n), "-c:v", "libx264", "-crf", "18", str(out)], check=True)
    parts.append(out)
(D / "list.txt").write_text("".join(f"file '{p}'\n" for p in parts))
text = ("drawtext=fontfile=%s:text='choose your character':fontcolor=white:fontsize=78:"
        "x=(w-text_w)/2:y=h*0.14:shadowcolor=black@0.6:shadowx=3:shadowy=3:enable='lt(t,%.2f)'" % (FONT, FIRST))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(D / "list.txt"),
                "-i", SONG, "-vf", text, "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-16.5:TP=-1.5", "-t", str(TOTAL),
                "-movflags", "+faststart", str(D.parent / "walker-preview.mp4")], check=True)
print("cuts:", cuts)
