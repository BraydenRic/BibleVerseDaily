"""Put a never.places walker Reel together (sideways, 1440x2560).

    python -m neverplaces.build_walker neverplaces/reels/01 [edit-<version>.json]

Reads <folder>/edit.json (or the edit file named):
  "song"        sound file in neverplaces/sounds/
  "cuts"        SONG times (s) of the cuts (from `python -m
                neverplaces.beatgrid`): the first is where the intro ends and
                the first world hits; the last is where the Reel ends
  "song_start"  song time at Reel time 0 (default 0). Set it to
                first_cut - 5.2 so every version's intro is 5.2 s; a
                negative value puts that much silence before the song.
  "pace"        multiplies every section's speed (default 1): walk faster
                for a faster version of the song, slower for a slowed one
  "gain_db"     loudness fix for the song (default 0); aim for about -16.5
                LUFS like The Endless Place (a limiter keeps peaks under -1 dB)
  "fade_in"     seconds of music fade-in from Reel time 0 (default 0 = none).
                Set it to the first cut's Reel time so the song swells under
                the intro and is at full volume exactly when the first world
                hits (user's idea, Reel 02, 2026-12-07)
  "fade_from_db" where that fade starts (default -24 dB). The level rises in
                a straight line in dB, which the ear hears as a steady swell;
                an afade "cub" curve was tried first and left the first ~2 s
                of the intro silent (-80..-40 dB)
  "out"         output file name (default reel.mp4)
  "sections"    one per gap between cuts: {"clip": "clips/NN-x.mp4",
                "start": s | "end": s, "speed": x}. "start" picks where in
                the clip the section begins; "end" instead fixes where it
                ends (stride matching into the next clip). "speed" evens out
                walking pace between clips (1.0 = as generated; keep within
                about 0.9-1.1).

Every cut is snapped to the nearest 30 fps frame. Clips (Flow 1080p
upscales, 16:9) are scaled to 2560x1440 with lanczos and turned clockwise
(transpose=1) so the scene is upright when the phone is turned
counterclockwise, the same way the intro asks.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FPS = 30


def frame(t: float) -> int:
    return round(t * FPS)


def build(folder: Path, edit_name: str = "edit.json") -> Path:
    edit = json.loads((folder / edit_name).read_text())
    song_start = float(edit.get("song_start", 0.0))
    pace = float(edit.get("pace", 1.0))
    cuts = edit["cuts"]
    sections = edit["sections"]
    if len(sections) != len(cuts) - 1:
        raise SystemExit(f"{len(cuts)} cuts need {len(cuts) - 1} sections, got {len(sections)}")
    frames = [frame(t - song_start) for t in cuts]
    out = folder / edit.get("out", "reel.mp4")
    with tempfile.TemporaryDirectory() as tmp:
        intro = Path(tmp) / "intro.mp4"
        subprocess.run([sys.executable, str(HERE / "intro.py"), str(intro), f"{frames[0] / FPS:.4f}"], check=True)
        inputs = ["-i", str(intro)]
        chains = [f"[0:v]fps={FPS},trim=end_frame={frames[0]},setpts=PTS-STARTPTS,setsar=1[v0]"]
        for i, section in enumerate(sections, start=1):
            count = frames[i] - frames[i - 1]
            speed = float(section.get("speed", 1.0)) * pace
            used = count / FPS * speed
            start = section["start"] if "start" in section else section["end"] - used
            clip = folder / section["clip"]
            length = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                           "csv=p=0", str(clip)], capture_output=True, text=True).stdout)
            if start < 0 or start + used > length + 0.05:
                raise SystemExit(f"{section['clip']}: needs {start:.2f}..{start + used:.2f} s but is {length:.2f} s "
                                 "long; lower the speed or pace")
            need = used + 0.1
            inputs += ["-i", str(clip)]
            chains.append(
                f"[{i}:v]trim=start={start:.4f}:duration={need:.4f},setpts=(PTS-STARTPTS)/{speed:.4f},"
                f"fps={FPS},tpad=stop_mode=clone:stop_duration=1,trim=end_frame={count},setpts=PTS-STARTPTS,"
                f"scale=2560:1440:flags=lanczos,transpose=1,setsar=1[v{i}]")
        song = HERE / "sounds" / edit["song"]
        audio_index = len(sections) + 1
        inputs += ["-i", str(song)]
        total = frames[-1] / FPS
        fade = 0.25
        fade_in = float(edit.get("fade_in", 0.0))
        # After the limiter, so the limiter can't flatten the swell back up.
        floor = float(edit.get("fade_from_db", -24.0))
        swell = (f"volume='pow(10,({floor}*(1-min(t/{fade_in:.4f},1)))/20)':eval=frame,"
                 if fade_in > 0 else "")
        concat = "".join(f"[v{i}]" for i in range(len(sections) + 1))
        if song_start >= 0:
            audio = f"[{audio_index}:a]atrim=start={song_start:.4f}:duration={total:.4f},asetpts=PTS-STARTPTS,"
        else:                                  # silence first, then the song from its start
            delay = int(round(-song_start * 1000))
            audio = f"[{audio_index}:a]adelay={delay}|{delay},atrim=0:{total:.4f},asetpts=PTS-STARTPTS,"
        graph = ";".join(chains + [
            f"{concat}concat=n={len(sections) + 1}:v=1:a=0,format=yuv420p[v]",
            audio + f"volume={float(edit.get('gain_db', 0.0)):.2f}dB,alimiter=limit=0.891:level=false,"
                    f"{swell}afade=t=out:st={total - fade:.4f}:d={fade}[a]",
        ])
        subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
                        "-r", str(FPS), "-c:v", "libx264", "-preset", "slow", "-crf", "14",
                        # Instagram's upload limit is 25 Mbps (third-party specs; Meta only says
                        # "1080x1920 recommended, 300 MB max"); CRF 14 alone peaked at 34.5 Mbps.
                        "-maxrate", "22M", "-bufsize", "11M", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                        "-movflags", "+faststart", str(out)], check=True)
    return out


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    print(build(Path(sys.argv[1]), *sys.argv[2:]))
