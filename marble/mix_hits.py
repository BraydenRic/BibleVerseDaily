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
import json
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
# song_arrangement.py --groove beds, levelled like the pad (active RMS) so they
# never compete with the hits: bass channel 7, GM drums channel 9.
BED_UNDER_DB = {7: 12.0, 9: 10.0}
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
TRANSPOSE = {"glock": 12, "marimba": 0, "steelpan": -12, "musicbox": 0, "crystal": 0}
RING_S = {"glock": 2.2, "marimba": 1.6, "steelpan": 1.6, "musicbox": 1.4, "crystal": 2.4}

# v10 (2026-12-12, user: "if it will make it look better we should do it"): real
# recordings for the last three soundfont instruments. Roots: steel drum names are
# right; hand chimes sound one octave ABOVE their names; the Tanzanian kalimba is
# tuned between Western notes, so it uses the MEASURED pitch (roots.json from
# sample_roots.py) and only samples whose name and measurement agree (pYIN octave
# errors and odd overtones otherwise).
NAME_PC = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7,
           "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}


def _name_midi(token):
    import re
    m = re.match(r"([A-G](?:#|b)?)(-?\d)", token)
    return 12 * (int(m.group(2)) + 1) + NAME_PC[m.group(1)]


def _bank_from_names(folder, pattern, octave_fix=0):
    import re
    bank = {}
    for f in sorted(Path(folder).glob("*")):
        m = re.search(pattern, f.name)
        if m:
            bank[_name_midi(m.group(1)) + octave_fix] = f
    return bank


def _bank_from_measured(folder, pattern):
    import re
    roots = json.load(open(Path(folder) / "roots.json"))
    bank = {}
    for name, measured in roots.items():
        m = re.search(pattern, name)
        if not m:
            continue
        named = _name_midi(m.group(1))
        off = (measured - named) % 12
        if min(off, 12 - off) < 0.8:                 # name and measurement agree (any octave)
            bank[measured] = Path(folder) / name
    return bank


def _fine_tune(bank):
    """Shift each named root by the sample's measured offset (fraction of a semitone,
    octave ignored), so slightly sharp/flat recordings land in tune."""
    out = {}
    for root, path in bank.items():
        rj = Path(path).parent / "roots.json"
        meas = json.load(open(rj)).get(Path(path).name) if rj.exists() else None
        frac = 0.0 if meas is None else (meas - root + 6) % 12 - 6
        out[root + (frac if abs(frac) < 0.5 else 0.0)] = path
    return out


SAMPLERS["glock"] = _fine_tune(SAMPLERS["glock"])
SAMPLERS["marimba"] = _fine_tune(SAMPLERS["marimba"])
SAMPLERS["steelpan"] = _bank_from_names(HOME / "samples/steeldrum", r"SteelDrum_\d+_+([A-G]b?\d)_4\.flac")
SAMPLERS["crystal"] = _bank_from_names(HOME / "samples/vcsl/handchimes", r"sus_([A-G]#?\d)_", octave_fix=12)
SAMPLERS["steelpan"] = _fine_tune(SAMPLERS["steelpan"])
SAMPLERS["crystal"] = _fine_tune(SAMPLERS["crystal"])
SAMPLERS["musicbox"] = _bank_from_measured(HOME / "samples/vcsl/kalimba", r"Main_([A-G]#?\d)_")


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
    # "under7=14" overrides a bed's level (dB under the hits) for one song
    for a in [a for a in sys.argv[3:] if a.startswith("under")]:
        BED_UNDER_DB[int(a[5:].split("=")[0])] = float(a.split("=")[1])
    chmap = {int(a.split("=")[0]): a.split("=")[1] for a in sys.argv[3:] if not a.startswith("under")}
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
        if ch == PAD_CH or ch in BED_UNDER_DB:
            continue
        mix += y * (target / hit_level(y, notes[ch]))
    if PAD_CH in stems:
        mix += stems[PAD_CH] * (target * 10 ** (-PAD_UNDER_DB / 20) / active_rms(stems[PAD_CH]))
    for ch, under_db in BED_UNDER_DB.items():
        if ch in stems:
            mix += stems[ch] * (target * 10 ** (-under_db / 20) / active_rms(stems[ch]))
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
