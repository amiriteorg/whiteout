#!/usr/bin/env python3
"""How loud the short sounds are beside each other, in dB below full scale: the highest sample, and the loudest twentieth of a second.
Usage: python3 tools/audio/levels.py [name ...]   (a name also finds its other takes; none = everything under three seconds)"""
import math
import struct
import sys
import wave
from pathlib import Path

AUDIO = Path(__file__).resolve().parents[2] / "game" / "assets" / "audio"


def db(x):
    return 20 * math.log10(max(x, 1e-6))


for path in sorted(AUDIO.glob("*.wav")):
    if sys.argv[1:] and path.stem.split("_take")[0] not in sys.argv[1:]:
        continue
    with wave.open(str(path)) as f:
        rate, n = f.getframerate(), f.getnframes()
        x = [v / 32768 for v in struct.unpack(f"<{n}h", f.readframes(n))]
    if n / rate > 3 and not sys.argv[1:]:
        continue
    w = min(rate // 20, n)
    total = here = sum(v * v for v in x[:w])
    for i in range(w, n):
        here += x[i] ** 2 - x[i - w] ** 2
        total = max(total, here)
    start = next((i for i, v in enumerate(x) if abs(v) > 0.05), 0)
    print(f"{path.stem:26} {n / rate:5.2f} s  peak {db(max(map(abs, x))):6.1f}  loudest {db(math.sqrt(total / w)):6.1f}  heard after {1000 * start / rate:4.0f} ms")
