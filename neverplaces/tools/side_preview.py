# Preview builder from 2026-12-07 (scratch tool, kept for reference).
# Inputs: images downloaded from the Flow collection never.places into a local folder next to this script
# ("walker/np-walker-1..7.jpg" or "side/np-side-NN.jpg"); paths below are relative to that folder.
# The sideways version here still uses the old intro and transpose=2: switch to transpose=1 and
# neverplaces/intro.py (counterclockwise) before reusing it.
import subprocess, pathlib
D = pathlib.Path(__file__).parent / "side"
SONG = str(pathlib.Path(__file__).resolve().parents[1] / "sounds" / "shader.m4a")
FPS = 30
picks = ["np-side-02.jpg", "np-side-06.jpg", "np-side-10.jpg", "np-side-04.jpg", "np-side-11.jpg"]
# Card 0-2 s, then scenes cut on the song's beats (two beats each after the first hit at 4.69 s).
cuts = [2.0, 4.69, 7.36, 10.03, 12.70, 15.37]
def rotated(src, out, dur):
    n = round(dur * FPS)
    # Pan across the landscape, then turn it 90 degrees counterclockwise: upright once the phone is turned clockwise.
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", str(FPS), "-i", str(src), "-vf",
                    f"scale=2200:-2,crop=1920:1080:x='(iw-1920)*n/{n}':y='(ih-1080)/2',transpose=2,setsar=1,format=yuv420p",
                    "-frames:v", str(n), "-c:v", "libx264", "-crf", "18", str(out)], check=True)
parts = []
first = D / "first.png"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(D / picks[0]), "-vf", "scale=2200:-2,crop=1920:1080:0:(ih-1080)/2,transpose=2", "-frames:v", "1", str(first)], check=True)
subprocess.run(["python3", str(D.parent / "make_intro.py"), str(first), str(D / "p00.mp4"), "2.0"], check=True)
parts.append(D / "p00.mp4")
for k, name in enumerate(picks):
    out = D / f"p{k+1:02d}.mp4"; rotated(D / name, out, cuts[k + 1] - cuts[k]); parts.append(out)
(D / "list.txt").write_text("".join(f"file '{p}'\n" for p in parts))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(D / "list.txt"), "-i", SONG,
                "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-16.5:TP=-1.5,afade=t=out:st=14.4:d=0.97",
                "-t", str(cuts[-1]), "-movflags", "+faststart", str(D.parent / "sideways-preview.mp4")], check=True)
print("ok")
