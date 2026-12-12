"""Render a MIDI melody to a WAV with a soft bell / vibraphone tone.

Why: marble-music Reels sound like each hit rings a little glass bell. We
synthesise the tone ourselves (no sample packs, no licences): a few inharmonic
partials with exponential decay, a short attack, a touch of stereo delay.
Usage: python3 marble/synth_notes.py IN.mid OUT.wav [--tail 2.0]
"""
import argparse
import wave

import mido
import numpy as np

RATE = 48000


def bell(freq, seconds):
    t = np.arange(int(seconds * RATE)) / RATE
    # (ratio, amplitude, decay seconds): vibraphone-like, bright then mellow
    partials = [(1.0, 1.0, 1.6), (2.0, 0.35, 0.9), (3.0, 0.12, 0.5), (4.07, 0.10, 0.35), (6.2, 0.04, 0.2)]
    out = np.zeros_like(t)
    for ratio, amp, decay in partials:
        out += amp * np.sin(2 * np.pi * freq * ratio * t) * np.exp(-t / decay)
    attack = np.minimum(1.0, t / 0.004)          # 4 ms attack: no click
    return out * attack


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--tail", type=float, default=2.0)
    args = ap.parse_args()
    mid = mido.MidiFile(args.src)
    notes, now = [], 0.0
    for msg in mid:                      # iterating a MidiFile yields delta times in seconds
        now += msg.time
        if msg.type == "note_on" and msg.velocity > 0:
            notes.append((now, msg.note, msg.velocity / 127))
    total = notes[-1][0] + args.tail
    mix = np.zeros(int(total * RATE) + RATE)
    for start, pitch, vel in notes:
        freq = 440.0 * 2 ** ((pitch - 69) / 12)
        tone = bell(freq, 2.5) * vel
        i = int(start * RATE)
        mix[i:i + len(tone)] += tone[: len(mix) - i]
    mix = mix[: int(total * RATE)]
    # tiny stereo room: right channel delayed 11 ms and softened
    d = int(0.011 * RATE)
    left = mix + 0.25 * np.concatenate([np.zeros(int(0.037 * RATE)), mix])[: len(mix)]
    right = np.concatenate([np.zeros(d), mix])[: len(mix)] + 0.25 * np.concatenate([np.zeros(int(0.051 * RATE)), mix])[: len(mix)]
    stereo = np.stack([left, right], axis=1)
    stereo /= np.abs(stereo).max() / 0.85
    with wave.open(args.dst, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((stereo * 32767).astype("<i2").tobytes())
    print(f"{args.dst}: {len(notes)} notes, {total:.2f} s")


if __name__ == "__main__":
    main()
