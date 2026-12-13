"""Outils audio communs (écriture WAV 16 bits mono)."""
import math, random, struct, wave

RATE = 44100


def osc(wave_type: str, phase: float, rng: random.Random) -> float:
    p = phase % 1.0
    if wave_type == "square":
        return 1.0 if p < 0.5 else -1.0
    if wave_type == "saw":
        return 2.0 * p - 1.0
    if wave_type == "triangle":
        return 4.0 * p - 1.0 if p < 0.5 else 3.0 - 4.0 * p
    if wave_type == "noise":
        return rng.uniform(-1.0, 1.0)
    return math.sin(2 * math.pi * p)


def write_wav(path, samples, rate=RATE):
    peak = max(1e-9, max(abs(s) for s in samples)) if samples else 1.0
    gain = 0.9 / peak if peak > 0.9 else 1.0
    frames = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s * gain)) * 32767)) for s in samples)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(frames)
