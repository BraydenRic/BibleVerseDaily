"""Render a marble arrangement with the best free sounds we have, each instrument
levelled to the same loudness, the pad well underneath.

Why (2026-12-12): FluidR3_GM's glockenspiel / marimba are thin General MIDI
patches. Real recorded ones exist under CC0 (VSCO 2 Community Edition,
github.com/sgossner/VSCO-2-CE), and MuseScore_General.sf2 (MIT) has a sampled
Steinway for the piano. Instruments with no real recording (celesta, music
box, steel drums) still come from the soundfont.

Inputs: the arrangement MIDI from snowman/instrument_arrangement.py (one channel
per instrument, the pad on PAD_CH) and a {channel: sampler instrument} map.

    ~/rifeenv/bin/python marble/mix_hits.py <arrangement.mid> <out.wav> [ch=glock ch=marimba ...]

Sample files (download once, outside the repo):
    ~/samples/vsco2ce/glock_medium_{G4,C5,G5,C6,G6}.wav
    ~/samples/vsco2ce/Marimba_hit_Outrigger_{F1,C2,G2,B2,F3,C4,G4,B4,F5,C6}_loud_01.wav
    from raw.githubusercontent.com/sgossner/VSCO-2-CE/master/Percussion/{Glock,Marimba}/
NOTE: every VSCO file sounds ONE OCTAVE ABOVE its name (measured with pYIN:
"C4" marimba = 526 Hz = C5), so the maps below add 12.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import librosa
import mido
import numpy as np
import soundfile as sf

SR = 48000
PAD_CH = 5
PAD_UNDER_DB = 20.0          # pad this far under the melody (user: "background … overpowering")
HOME = Path.home()
SF2 = next(p for p in (HOME / "sf2/msg/MuseScore_General.sf2",
                       HOME / "sf2/x/usr/share/sounds/sf2/FluidR3_GM.sf2") if p.exists())
FLUID = HOME / "fsenv/bin/fluidsynth"
VS = HOME / "samples/vsco2ce"
NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi_of(name):                       # "G4" -> 67, +12 for the VSCO octave offset
    return 12 * (int(name[1:]) + 1) + NOTE[name[0]] + 12


SAMPLERS = {
    "glock": {midi_of(n): VS / f"glock_medium_{n}.wav" for n in ("G4", "C5", "G5", "C6", "G6")},
    "marimba": {midi_of(n): VS / f"Marimba_hit_Outrigger_{n}_loud_01.wav"
                for n in ("F1", "C2", "G2", "B2", "F3", "C4", "G4", "B4", "F5", "C6")},
}
TRANSPOSE = {"glock": 12, "marimba": 0}   # glock an octave up: real glockenspiels sound high
RING_S = {"glock": 2.2, "marimba": 1.6}   # let each hit ring this long, then a short fade


def notes_by_channel(mid):
    """{channel: [(t_seconds, pitch, velocity)]} from note_on events."""
    out, t, tempo = {}, 0.0, 500000
    for msg in mido.merge_tracks(mid.tracks):
        t += mido.tick2second(msg.time, mid.ticks_per_beat, tempo)
        if msg.type == "set_tempo":
            tempo = msg.tempo
        elif msg.type == "note_on" and msg.velocity:
            out.setdefault(msg.channel, []).append((t, msg.note, msg.velocity))
    return out


_cache = {}


def sample(path):
    if path not in _cache:
        y, _ = librosa.load(path, sr=SR, mono=False)
        y = np.atleast_2d(y)
        if y.shape[0] == 1:
            y = np.vstack([y, y])
        lead = int(np.argmax(np.abs(y).max(0) > 0.02 * np.abs(y).max()))   # trim silence before the hit
        _cache[path] = y[:, max(0, lead - int(0.002 * SR)):]
    return _cache[path]


def render_sampler(name, notes, length):
    out = np.zeros((2, length), dtype=np.float32)
    bank = SAMPLERS[name]
    for t, pitch, vel in notes:
        p = pitch + TRANSPOSE[name]
        root = min(bank, key=lambda r: abs(r - p))
        y = sample(bank[root])
        ratio = 2 ** ((p - root) / 12)
        if abs(ratio - 1) > 1e-4:                     # resample = pitch shift (acoustic hits: fine within a fourth)
            y = librosa.resample(y, orig_sr=SR * ratio, target_sr=SR)
        n = min(y.shape[1], int(RING_S[name] * SR))
        y = y[:, :n].copy()
        fade = int(0.25 * SR)
        y[:, -fade:] *= np.linspace(1, 0, fade)
        a = int(t * SR)
        b = min(length, a + n)
        out[:, a:b] += y[:, :b - a] * (vel / 127) ** 1.5
    return out


def render_soundfont(mid, channels, length, tmp):
    """Fluidsynth render of only these channels."""
    keep = mido.MidiFile(ticks_per_beat=mid.ticks_per_beat)
    for tr in mid.tracks:
        nt, carry = mido.MidiTrack(), 0
        for msg in tr:
            if msg.type in ("note_on", "note_off") and msg.channel not in channels:
                carry += msg.time
                continue
            nt.append(msg.copy(time=msg.time + carry))
            carry = 0
        keep.tracks.append(nt)
    mpath, wpath = tmp / "part.mid", tmp / "part.wav"
    keep.save(mpath)
    subprocess.run([str(FLUID), "-ni", "-g", "0.6", "-r", str(SR), "-F", str(wpath), str(SF2), str(mpath)],
                   check=True, capture_output=True)
    y, _ = sf.read(wpath, always_2d=True)
    y = y.T.astype(np.float32)
    z = np.zeros((2, length), dtype=np.float32)
    z[:, :min(length, y.shape[1])] = y[:, :length]
    return z


def active_rms(y):
    """RMS over the loud part only (hits are short; silence would skew a plain RMS)."""
    m = np.abs(y).max(0)
    win = int(0.05 * SR)
    env = np.sqrt(np.convolve(m ** 2, np.ones(win) / win, mode="same"))
    on = env > 0.1 * env.max()
    return float(np.sqrt((y[:, on] ** 2).mean())) if on.any() else 1e-9


def hit_level(y, notes):
    """Median RMS of the first 150 ms after each hit: what the ear compares between
    instruments (a whole-stem RMS let the marimba come out 5 dB quiet)."""
    mono = y.mean(0)
    lv = [np.sqrt((mono[int(t * SR):int((t + 0.15) * SR)] ** 2).mean()) for t, _, _ in notes]
    return float(np.median(lv)) if lv else 1e-9


def main():
    mid_path, out_path = sys.argv[1], sys.argv[2]
    chmap = {int(a.split("=")[0]): a.split("=")[1] for a in sys.argv[3:]}
    mid = mido.MidiFile(mid_path)
    notes = notes_by_channel(mid)
    length = int((mid.length + 3.0) * SR)
    stems = {}
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for ch in sorted(notes):
            if ch in chmap:
                stems[ch] = render_sampler(chmap[ch], notes[ch], length)
            else:
                stems[ch] = render_soundfont(mid, {ch}, length, tmp)
    # every melody instrument to the same loudness; the pad PAD_UNDER_DB under them
    target = 0.1
    mix = np.zeros((2, length), dtype=np.float32)
    for ch, y in stems.items():
        if ch == PAD_CH:
            continue
        mix += y * (target / hit_level(y, notes[ch]))
    if PAD_CH in stems:
        mix += stems[PAD_CH] * (target * 10 ** (-PAD_UNDER_DB / 20) / active_rms(stems[PAD_CH]))
    mix /= max(1.0, np.abs(mix).max() / 0.89)                 # -1 dBFS ceiling before loudnorm
    raw = Path(out_path).with_suffix(".raw.wav")
    sf.write(raw, mix.T, SR, subtype="PCM_24")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", "loudnorm=I=-14:TP=-1.5",
                    "-ar", str(SR), out_path], check=True)
    raw.unlink()
    print(f"mixed {len(stems)} stems ({', '.join(chmap.get(c, f'sf{c}') for c in sorted(stems))}) "
          f"with {SF2.name} -> {out_path}")


if __name__ == "__main__":
    main()
