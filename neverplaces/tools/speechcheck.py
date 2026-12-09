"""Check audio for speech before using it in a Reel (never.places, 2026-12-08).

    python neverplaces/tools/speechcheck.py <audio or video> [...]

Why: an Instagram "original sound" upload of a song can have someone talking
over it (Reel 05's first "snowfall" upload from a physics account had a
voice-over about black holes), and Claude can't listen. Runs Whisper (small,
CPU, via faster-whisper) and prints every stretch it hears as words, with
times. "no speech" = safe. Needs `pip install faster-whisper` (first run
downloads the model).
"""
import subprocess
import sys

import numpy as np
from faster_whisper import WhisperModel


def load(path: str) -> np.ndarray:
    """16 kHz mono float audio via ffmpeg (faster-whisper's own decoder needs a
    specific PyAV version)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def check(model: WhisperModel, path: str) -> list[tuple[float, float, str]]:
    segments, _ = model.transcribe(load(path), language="en", vad_filter=True, beam_size=5,
                                   condition_on_previous_text=False, no_speech_threshold=0.6)
    found = []
    for seg in segments:
        text = seg.text.strip()
        # Whisper invents words over pure music; keep lines it's fairly sure are speech
        if text and seg.no_speech_prob < 0.6 and seg.avg_logprob > -1.0 and len(text.split()) >= 2:
            found.append((seg.start, seg.end, text))
    return found


def main() -> None:
    model = WhisperModel("small", device="cpu", compute_type="int8")
    for path in sys.argv[1:]:
        found = check(model, path)
        if not found:
            print(f"{path}: no speech")
        for start, end, text in found:
            print(f"{path}: {start:6.1f}-{end:6.1f}s  {text}")


if __name__ == "__main__":
    main()
