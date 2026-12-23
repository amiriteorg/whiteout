#!/usr/bin/env python3
"""Synthesises every sound in the game from noise and sine waves. Standard library only, original work, deterministic.
Usage: python3 tools/audio/make_audio.py   (writes 22.05 kHz mono WAV files to game/assets/audio)"""
import math
import random
import struct
import wave
from pathlib import Path

RATE = 22050
OUT = Path(__file__).resolve().parents[2] / "game" / "assets" / "audio"
rng = random.Random(1412)


def save(name, data, peak=0.85):
    top = max(1e-6, max(abs(x) for x in data))
    with wave.open(str(OUT / f"{name}.wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, x / top * peak)) * 32767)) for x in data))


def noise(n):
    return [rng.uniform(-1, 1) for _ in range(n)]


def lowpass(x, cutoff):
    """One-pole; cutoff is a number or a function of time in seconds."""
    y, out = 0.0, []
    for i, v in enumerate(x):
        c = cutoff(i / RATE) if callable(cutoff) else cutoff
        a = 1 - math.exp(-2 * math.pi * c / RATE)
        y += a * (v - y)
        out.append(y)
    return out


def highpass(x, cutoff):
    return [a - b for a, b in zip(x, lowpass(x, cutoff))]


def band(x, lo, hi):
    return highpass(lowpass(lowpass(x, hi), hi), lo)


def env(x, attack, decay):
    return [v * min(1, i / RATE / attack) * math.exp(-max(0, i / RATE - attack) / decay) for i, v in enumerate(x)]


def mix(*parts):
    n = max(len(p) for p in parts)
    return [sum(p[i] for p in parts if i < len(p)) for i in range(n)]


def gain(x, g):
    return [v * g for v in x]


def sweep(f0, f1, dur, curve=1.0):
    out, phase = [], 0.0
    n = int(dur * RATE)
    for i in range(n):
        f = f0 + (f1 - f0) * (i / n) ** curve
        phase += 2 * math.pi * f / RATE
        out.append(math.sin(phase))
    return out


def loop(x, fade):
    """Crossfades the tail into the head so the file loops without a seam."""
    n = int(fade * RATE)
    head = x[:n]
    body = x[n:-n]
    tail = x[-n:]
    joint = [t * math.cos(i / n * math.pi / 2) + h * math.sin(i / n * math.pi / 2) for i, (t, h) in enumerate(zip(tail, head))]
    return body + joint


def reverb(x, seconds, wet=0.3):
    out = x + [0.0] * int(seconds * RATE)
    for delay, g in ((0.0297, 0.77), (0.0371, 0.74), (0.0411, 0.71), (0.0437, 0.69)):
        d = int(delay * RATE)
        line = list(x) + [0.0] * int(seconds * RATE)
        for i in range(d, len(line)):
            line[i] += line[i - d] * g
        for i, v in enumerate(line):
            out[i] += v * wet * 0.25
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    s = lambda t: int(t * RATE)

    wind = lowpass(lowpass(noise(s(13)), lambda t: 420 + 260 * math.sin(t * 0.97) + 150 * math.sin(t * 2.3)), 900)
    whistle = band(noise(s(13)), 520, 640)
    save("wind", loop(mix(wind, [v * 0.5 * max(0, math.sin(i / RATE * 0.6)) for i, v in enumerate(whistle)]), 2.0), 0.7)
    save("storm", loop(mix(lowpass(noise(s(9)), lambda t: 900 + 500 * math.sin(t * 1.7) + 250 * math.sin(t * 4.1)), gain(band(noise(s(9)), 700, 900), 0.6)), 1.5), 0.8)
    save("rush", loop(band(noise(s(5)), 250, 1500), 1.0), 0.7)

    for i in range(4):  # snow: a crunch of many small grains
        n = s(0.2)
        grain = [v * (1 if rng.random() < 0.22 else 0.12) for v in noise(n)]
        save(f"step_snow_{i}", env(mix(band(grain, 700 + 120 * i, 4200), gain(lowpass(noise(n), 210), 1.2)), 0.012, 0.055), 0.6)
    for i in range(3):
        n = s(0.16)
        save(f"step_ice_{i}", env(mix(band(noise(n), 1700, 5200), gain(sweep(1250 + 160 * i, 900, 0.16), 0.25)), 0.002, 0.03), 0.5)
    save("jump", env(band(noise(s(0.25)), 300, 1700), 0.02, 0.07), 0.45)
    save("land", env(mix(lowpass(noise(s(0.35)), 260), gain(band(noise(s(0.35)), 800, 3500), 0.35)), 0.004, 0.08), 0.8)
    save("air_jump", env(mix(band(noise(s(0.5)), 500, 2600), gain(sweep(420, 880, 0.5), 0.25)), 0.03, 0.14), 0.6)
    save("dash", env(lowpass(noise(s(0.6)), lambda t: 5200 * math.exp(-t * 6) + 250), 0.015, 0.17), 0.75)
    save("wings", env(mix(lowpass(noise(s(0.6)), lambda t: 300 + 2600 * min(1, t * 6)), gain(band(noise(s(0.6)), 1500, 4000), 0.3)), 0.05, 0.16), 0.7)
    save("flap", env(lowpass(noise(s(0.45)), lambda t: 1500 * math.exp(-t * 7) + 160), 0.045, 0.11), 0.8)
    save("slide", loop(band([v * (1 if rng.random() < 0.5 else 0.3) for v in noise(s(2.4))], 500, 3200), 0.5), 0.5)

    shot = mix(env(noise(s(0.5)), 0.0008, 0.035), gain(env(sweep(260, 55, 0.5, 0.4), 0.001, 0.09), 1.3))
    save("shot_burst", reverb(shot, 0.5, 0.25), 0.8)
    heavy = mix(env(noise(s(0.9)), 0.0008, 0.06), gain(env(sweep(190, 32, 0.9, 0.35), 0.001, 0.2), 1.8))
    save("shot_rifle", reverb(heavy, 1.6, 0.5), 0.95)
    save("reload", mix(env(band(noise(s(0.8)), 1800, 5000), 0.001, 0.018), [0.0] * s(0.42) + gain(env(band(noise(s(0.2)), 900, 4000), 0.001, 0.025), 1.2)), 0.5)
    save("hit_stone", env(mix(band(noise(s(0.3)), 900, 5000), gain(sweep(680, 420, 0.3), 0.6)), 0.001, 0.05), 0.7)
    save("hurt", env(mix(lowpass(noise(s(0.4)), 500), sweep(150, 60, 0.4)), 0.003, 0.1), 0.85)
    save("down", reverb(env(mix(lowpass(noise(s(1.2)), 700), gain(sweep(220, 50, 1.2, 0.5), 0.6)), 0.01, 0.35), 1.0, 0.4), 0.8)

    tone = []  # the relay: two low sines beating slowly, with a throat to it
    for i in range(s(8)):
        t = i / RATE
        tone.append(math.sin(2 * math.pi * 55 * t) + 0.8 * math.sin(2 * math.pi * 55.5 * t) + 0.35 * math.sin(2 * math.pi * 110.25 * t) * (0.6 + 0.4 * math.sin(2 * math.pi * 0.25 * t)) + 0.12 * math.sin(2 * math.pi * 165.5 * t))
    save("relay_tone", loop(tone, 1.0), 0.7)
    stare = []
    for i in range(s(2.6)):  # something has noticed you
        t = i / RATE
        e = min(1, t / 0.7) * math.exp(-max(0, t - 0.7) / 0.6)
        stare.append(e * (math.sin(2 * math.pi * (196 + 4 * math.sin(t * 9)) * t) * 0.5 + math.sin(2 * math.pi * 207.6 * t) * 0.5 + rng.uniform(-1, 1) * 0.05))
    save("notice", reverb(stare, 1.2, 0.5), 0.6)
    save("wake", reverb(env(mix(sweep(48, 74, 1.6), gain(band(noise(s(1.6)), 200, 900), 0.5)), 0.25, 0.5), 1.0, 0.5), 0.9)
    save("throw", env(lowpass(noise(s(0.5)), lambda t: 700 + 3800 * math.exp(-((t - 0.12) * 12) ** 2)), 0.06, 0.12), 0.7)
    save("shatter", env(mix(*[gain(env(sweep(f, f * 0.97, 0.7), 0.001, 0.04 + 0.1 * rng.random()), 0.5) for f in (1870, 2433, 3120, 3981, 5210)], env(highpass(noise(s(0.3)), 2500), 0.001, 0.04)), 0.001, 0.25), 0.55)

    def bell(freqs, decay, dur):
        return mix(*[[g * math.sin(2 * math.pi * f * i / RATE) * math.exp(-i / RATE / (decay / (k + 1) ** 0.6)) for i in range(s(dur))] for k, (f, g) in enumerate(freqs)])
    save("clue", reverb(mix(bell([(587.3, 1), (1174.6, 0.3), (1763, 0.12)], 0.5, 1.4), [0.0] * s(0.14) + bell([(880, 0.8), (1760, 0.2)], 0.6, 1.4)), 1.2, 0.4), 0.55)
    save("sight", reverb(mix(bell([(293.7, 1), (440, 0.7), (659.3, 0.4)], 1.1, 2.4), env(band(noise(s(2)), 1500, 5000), 0.4, 0.4)), 1.4, 0.5), 0.6)
    save("ui", bell([(740, 1), (1480, 0.2)], 0.05, 0.16), 0.3)
    save("bell", reverb(bell([(174.6, 1), (349.8, 0.6), (416, 0.45), (524, 0.3), (698, 0.18)], 2.6, 6.0), 2.5, 0.5), 0.6)
    save("howl", reverb([math.sin(2 * math.pi * (310 + 150 * math.sin(min(1, i / RATE / 0.9) * math.pi / 2)) * i / RATE * (1 if i / RATE < 2 else 1)) * min(1, i / RATE / 0.35) * max(0, 1 - i / RATE / 2.8) for i in range(s(2.8))], 2.2, 0.8), 0.35)
    creak = []
    for i in range(s(1.8)):
        t = i / RATE
        creak.append(math.sin(2 * math.pi * (95 - 28 * t) * t + 5 * math.sin(2 * math.pi * 7 * t)) * math.exp(-t * 2.2) + rng.uniform(-1, 1) * 0.04 * math.exp(-t * 6))
    save("ice_creak", reverb(creak, 2.0, 0.8), 0.6)

    # Music: slow suspended chords in D minor, bowed-glass timbre. One calm bed and one uneasy bed of equal length.
    def pad(chords, seconds, detune, bright):
        total = [0.0] * s(seconds * len(chords))
        for c, notes in enumerate(chords):
            start = s(seconds * c)
            length = s(seconds * 1.5)
            for note in notes:
                f = 440 * 2 ** ((note - 69) / 12)
                for d in (-detune, detune):
                    phase = rng.random() * 6.28
                    for i in range(length):
                        t = i / RATE
                        e = math.sin(math.pi * i / length) ** 1.4
                        w = 2 * math.pi * f * (1 + d) * t + phase
                        total[(start + i) % len(total)] += e * (math.sin(w) + bright * math.sin(2 * w) + bright * 0.4 * math.sin(3 * w)) * (0.5 if note > 60 else 0.8)
        return total
    save("music_calm", pad([(38, 57, 62, 65), (34, 58, 62, 65), (41, 57, 60, 67), (36, 55, 62, 64)], 7.0, 0.0016, 0.16), 0.6)
    save("music_dread", pad([(38, 50, 56, 63), (37, 49, 56, 62), (38, 50, 57, 63), (36, 48, 54, 61)], 7.0, 0.0034, 0.28), 0.6)

    # The old powers and the creatures that have them.
    freeze = mix(*[[0.0] * s(0.03 * k) + gain(env(sweep(900 + 310 * k, 1500 + 420 * k, 0.5), 0.004, 0.09), 0.5 - 0.04 * k) for k in range(8)],
                 env(band(noise(s(0.9)), 1200, 6000), 0.01, 0.16), gain(env(lowpass(noise(s(0.9)), 240), 0.02, 0.2), 1.6))
    save("bloom", reverb(freeze, 1.0, 0.4), 0.7)
    save("veil", reverb([v * math.sin(math.pi * min(1, i / RATE / 1.9)) for i, v in enumerate(lowpass(noise(s(1.9)), lambda t: 500 + 2600 * math.sin(math.pi * min(1, t / 1.9)) ** 2))], 0.8, 0.3), 0.7)
    save("thread", reverb(env(mix(*[gain(sweep(f, f * 1.006, 3.0), g) for f, g in ((293.7, 0.8), (440, 0.6), (587.3, 0.5), (880.9, 0.25), (1318.5, 0.12))]), 0.8, 0.9), 1.4, 0.5), 0.45)
    save("seal", reverb(mix(env(lowpass(noise(s(3.4)), lambda t: 130 + 60 * math.sin(t * 17)), 0.3, 1.3), gain(env(sweep(52, 41, 3.4), 0.2, 1.4), 0.7), [0.0] * s(0.3) + gain(bell([(146.8, 1), (293.7, 0.5), (440, 0.35)], 1.8, 3.0), 0.5)), 1.8, 0.5), 0.85)
    whisper = []
    for i, v in enumerate(band(noise(s(3.2)), 1400, 4200)):  # voices with the words taken out
        t = i / RATE
        whisper.append(v * max(0, math.sin(t * 9.1) * math.sin(t * 2.3 + 1)) * math.sin(math.pi * t / 3.2))
    save("echo", reverb(mix(whisper, gain(env(sweep(233, 220, 3.2), 1.0, 0.8), 0.12)), 1.6, 0.7), 0.5)
    save("owl", reverb(mix(*[[0.0] * s(at) + env([math.sin(2 * math.pi * (232 - 14 * i / s(d)) * i / RATE) + 0.25 * math.sin(4 * math.pi * 232 * i / RATE) for i in range(s(d))], 0.07, d * 0.45) for at, d in ((0.0, 0.32), (0.45, 0.2), (0.72, 0.9))]), 1.6, 0.6), 0.6)
    bugle = []
    phase = 0.0
    for i in range(s(2.6)):
        t = i / RATE
        phase += 2 * math.pi * (240 + 620 * min(1, t / 0.7) ** 1.5 - 260 * max(0, t - 1.7)) / RATE
        bugle.append((math.sin(phase) + 0.3 * math.sin(2 * phase)) * min(1, t / 0.1) * max(0, 1 - t / 2.6))
    save("elk", reverb(bugle, 2.0, 0.7), 0.45)
    song = []
    phase = 0.0
    for i in range(s(5.0)):
        t = i / RATE
        phase += 2 * math.pi * (98 + 26 * math.sin(t * 1.25) + 8 * math.sin(t * 3.7)) / RATE
        song.append((math.sin(phase) + 0.45 * math.sin(2.01 * phase) + 0.2 * math.sin(3.02 * phase)) * math.sin(math.pi * t / 5.0))
    save("manta", reverb(song, 2.4, 0.8), 0.6)
    save("stone", reverb(mix(env(lowpass([v * (1 if rng.random() < 0.3 else 0.1) for v in noise(s(2.8))], 600), 0.2, 1.0), gain(env(sweep(64, 38, 2.8), 0.1, 0.9), 0.9)), 1.4, 0.5), 0.9)
    save("breach", reverb(mix(env(lowpass(noise(s(4.0)), lambda t: 260 + 1800 * math.exp(-((t - 0.9) * 2.2) ** 2)), 0.5, 1.4), gain(env(sweep(36, 92, 4.0, 0.6), 0.6, 1.3), 1.2)), 2.2, 0.6), 0.95)
    save("growl", env([math.sin(2 * math.pi * 74 * i / RATE + 2.2 * math.sin(2 * math.pi * 23 * i / RATE)) * (0.7 + 0.3 * rng.random()) for i in range(s(1.4))], 0.2, 0.5), 0.6)
    # Weapons that aren't guns, and what stops them.
    save("draw", env([v * (0.4 + 0.6 * (1 if rng.random() < 0.25 else 0.2)) for v in band(noise(s(0.7)), 500, 1900)], 0.3, 0.3), 0.35)
    save("bow", mix(env(sweep(190, 120, 0.4), 0.001, 0.05), gain(env(band(noise(s(0.4)), 900, 5200), 0.004, 0.05), 0.7)), 0.6)
    save("crossbow", reverb(mix(env(sweep(120, 70, 0.5), 0.001, 0.05), env(band(noise(s(0.3)), 700, 6000), 0.001, 0.03), [0.0] * s(0.03) + gain(env(band(noise(s(0.3)), 2000, 6000), 0.001, 0.012), 0.8)), 0.4, 0.2), 0.8)
    save("staff", reverb(mix(env(sweep(900, 300, 0.5), 0.004, 0.09), gain(env(highpass(noise(s(0.5)), 3000), 0.01, 0.08), 0.5), gain(env(sweep(1760, 1700, 0.6), 0.001, 0.12), 0.3)), 0.8, 0.4), 0.6)
    noise(s(0.4))  # one swing for every weapon was here; the draw stays, so that everything after it comes out as it always did
    save("thunk", env(mix(sweep(230, 110, 0.25), gain(band(noise(s(0.2)), 700, 3200), 0.6)), 0.001, 0.035), 0.65)
    save("block", mix(env(sweep(320, 170, 0.35), 0.001, 0.06), gain(env(band(noise(s(0.3)), 500, 2600), 0.001, 0.04), 0.8)), 0.75)
    save("parry", reverb(mix(bell([(1046, 1), (1567, 0.6), (2637, 0.4), (3951, 0.2)], 0.35, 1.0), env(highpass(noise(s(0.2)), 3000), 0.001, 0.02)), 1.0, 0.4), 0.6)
    save("horn", reverb([sum(math.sin(2 * math.pi * f * i / RATE) / k for k, f in ((1, 73.4), (2, 146.9), (3, 220.3), (4, 294))) * min(1, i / RATE / 0.5) * max(0, 1 - i / RATE / 2.6) * (0.85 + 0.15 * math.sin(i / RATE * 31)) for i in range(s(2.6))], 2.4, 0.7), 0.8)
    # A weapon meets the steel catch on the back: a pull, a knock, a short ring.
    save("snap", mix(env(sweep(260, 120, 0.2), 0.001, 0.028), gain(env(band(noise(s(0.12)), 1400, 5200), 0.001, 0.009), 0.7), gain(bell([(2210, 1), (3340, 0.5), (5120, 0.25)], 0.05, 0.3), 0.35)), 0.6)

    # The Gaunt. Gristle and knuckles: dry pops in a clump, a long run of them, and air dragged in through something wet.

    def pops(count, over):
        parts = []
        for k in range(count):
            at = s(over * (k + rng.random() * 0.7) / count)
            f = rng.uniform(150, 420)
            loud = rng.uniform(0.35, 1.0)
            pop = mix(env(sweep(f * 2.2, f * 0.6, 0.07), 0.0006, 0.007 + 0.008 * rng.random()), gain(env(band(noise(s(0.07)), 700, 4200), 0.0005, 0.004), 1.1))
            parts.append([0.0] * at + gain(pop, loud))
        return mix(*parts)
    save("joint", reverb(pops(4, 0.13), 0.35, 0.16), 0.8)
    save("joints", reverb(pops(19, 0.85), 0.6, 0.22), 0.85)
    gasp = band(noise(s(1.5)), 350, 2600)
    save("gasp", reverb([v * (i / len(gasp)) ** 2.2 * (0.55 + 0.45 * math.sin(2 * math.pi * (19 + 16 * i / len(gasp)) * i / RATE)) for i, v in enumerate(gasp)], 0.5, 0.25), 0.7)

    # Being hunted: a heart, a drum under the dread, and things that are close by for a moment and then aren't.
    beat = []
    for at, g in ((0.0, 1.0), (0.24, 0.72), (0.92, 1.0), (1.16, 0.72)):
        beat.append([0.0] * s(at) + gain(env(mix(sweep(72, 38, 0.3), gain(lowpass(noise(s(0.3)), 120), 1.4)), 0.006, 0.07), g))
    beat = mix(*beat, [0.0] * s(1.84))
    save("heart", beat[:s(1.84)], 0.9)

    def drum(f, long, skin):
        return mix(env(sweep(f * 1.7, f, long, 0.3), 0.002, long * 0.32), gain(env(band(noise(s(0.16)), 160, 1500), 0.001, 0.03), skin))
    step = 0.28  # sixteen to a bar, eight bars; it leans on the wrong foot so nobody settles into it
    bars = [0.0] * s(step * 16 * 6)
    for bar in range(6):
        for at, f, g in ((0, 52, 1.0), (3, 70, 0.5), (6, 52, 0.8), (7, 98, 0.28), (10, 52, 0.95), (11, 70, 0.4), (14, 88, 0.45)) + (((13, 98, 0.4), (15, 98, 0.55)) if bar % 2 else ()):
            hit = gain(drum(f, 0.9, 0.5), g)
            start = s(step * (16 * bar + at))
            for i, v in enumerate(hit):
                bars[(start + i) % len(bars)] += v
        for i in range(s(step * 16)):  # one long bowed note a bar, sour against the next
            t = i / RATE
            f = 73.4 * (1, 1, 1.0595, 1, 0.9439, 1)[bar]
            bars[(s(step * 16 * bar) + i) % len(bars)] += 0.2 * math.sin(math.pi * i / s(step * 16)) * (math.sin(2 * math.pi * f * t) + 0.5 * math.sin(2 * math.pi * f * 2.005 * t) + 0.3 * math.sin(2 * math.pi * f * 3.01 * t) * (0.6 + 0.4 * math.sin(t * 21)))
    save("music_fight", bars, 0.75)
    save("music_rite", mix(pad([(26, 38, 45, 50), (26, 38, 46, 53), (24, 36, 45, 51), (26, 38, 44, 50)], 6.5, 0.0052, 0.42),
        *[[0.0] * s(6.5 * k) + gain(bell([(146.8, 1), (293, 0.4), (349, 0.5), (587, 0.15)], 2.2, 5.0), 1.6) for k in range(4)]), 0.7)
    save("music_dawn", pad([(38, 57, 62, 66), (43, 59, 62, 67), (35, 59, 62, 66), (45, 57, 61, 64)], 6.0, 0.0012, 0.13), 0.55)

    breath = []
    for i, v in enumerate(band(noise(s(2.6)), 260, 1500)):  # in, held, and out again, close to the ear
        t = i / RATE
        e = math.sin(math.pi * min(1, t / 0.9)) ** 1.5 * 0.7 if t < 0.9 else (math.sin(math.pi * min(1, (t - 1.15) / 1.4)) if t > 1.15 else 0.0)
        breath.append(v * e * (0.8 + 0.2 * math.sin(2 * math.pi * 27 * t)))
    save("breath", breath, 0.5)
    sob = []
    phase = 0.0
    for i in range(s(4.2)):  # somebody a long way off
        t = i / RATE
        catch = max(0.0, math.sin(2 * math.pi * 1.35 * t)) ** 0.6 if t > 1.2 else 1.0
        phase += 2 * math.pi * (520 - 95 * (t % 0.74) - 22 * t + 9 * math.sin(t * 34)) / RATE
        sob.append((math.sin(phase) + 0.22 * math.sin(2 * phase) + 0.12 * rng.uniform(-1, 1)) * catch * math.sin(math.pi * t / 4.2) ** 0.8)
    save("weep", reverb(lowpass(sob, 1500), 2.4, 0.9), 0.32)
    knock = mix(*[[0.0] * s(at) + gain(env(mix(sweep(168, 118, 0.2), gain(band(noise(s(0.1)), 300, 1900), 0.7)), 0.001, 0.03), g) for at, g in ((0.0, 0.8), (0.52, 0.9), (1.04, 1.0))])
    save("knock", reverb(knock, 0.6, 0.3), 0.7)
    for i in range(3):  # a boot on planks: a dull knock with the board answering under it
        thud = env(mix(sweep(150 + 18 * i, 92 + 8 * i, 0.22), gain(band(noise(s(0.22)), 180, 900 + 140 * i), 0.8)), 0.003, 0.035)
        heel = env(band(noise(s(0.05)), 900, 2600), 0.001, 0.008)
        save(f"step_wood_{i}", mix(thud, gain(heel, 0.35), [0.0] * s(0.05) + gain(env(sweep(236 + 30 * i, 205, 0.15), 0.004, 0.03), 0.22)), 0.6)

    fighting(s, bell)


def fighting(s, bell):
    """What strikes and what is struck. Everything comes in two or three takes (Sound.TAKE): the same make, other grains, a few per cent apart."""
    def takes(name, count, make, peak):
        for i in range(count):
            save(name + (f"_take{i + 1}" if i else ""), make(i, 1 + (0, 0.07, -0.06)[i]), peak)

    def after(t, x):
        return [0.0] * s(t) + x

    def ring(freqs, decay, dur):  # struck solids: partials that aren't whole multiples, the high ones gone first
        return bell(freqs, decay, dur)

    def grit(dur, lo, hi, decay, share=1.0):
        return env(band([v * (1 if rng.random() < share else 0.08) for v in noise(s(dur))], lo, hi), 0.0008, decay)

    def air(dur, low, high, peak_at, sharp):  # an edge going by: noise that opens and closes again
        n = noise(s(dur))
        body = lowpass(lowpass(n, lambda t: low + high * math.exp(-((t - peak_at) * sharp) ** 2)), 7000)
        return [v * math.exp(-((i / RATE - peak_at) * sharp * 0.72) ** 2) for i, v in enumerate(body)]
    # Thin and quick; broad with a flutter in it; heavy, low, with the bell in its head just stirring.
    takes("swing_sword", 3, lambda i, k: mix(air(0.26, 900 * k, 5200, 0.09, 21), gain(air(0.26, 3000, 3000, 0.10, 26), 0.35)), 0.42)
    takes("swing_sword_heavy", 2, lambda i, k: mix(air(0.40, 600 * k, 4300, 0.17, 12), gain(air(0.40, 2600, 3200, 0.18, 16), 0.3)), 0.52)
    takes("swing_axe", 3, lambda i, k: [v * (0.8 + 0.2 * math.sin(2 * math.pi * 34 * k * j / RATE)) for j, v in enumerate(air(0.34, 330 * k, 2300, 0.12, 14))], 0.52)
    takes("swing_axe_heavy", 2, lambda i, k: [v * (0.75 + 0.25 * math.sin(2 * math.pi * 26 * k * j / RATE)) for j, v in enumerate(air(0.52, 230 * k, 1900, 0.22, 8.5))], 0.62)
    takes("swing_mace", 3, lambda i, k: mix(air(0.40, 190 * k, 1200, 0.15, 11), gain(env(ring([(523 * k, 1), (1190 * k, 0.4)], 0.12, 0.40), 0.10, 0.12), 0.035)), 0.55)
    takes("swing_mace_heavy", 2, lambda i, k: mix(air(0.58, 140 * k, 1000, 0.25, 7.5), gain(env(ring([(415 * k, 1), (988 * k, 0.4)], 0.2, 0.58), 0.18, 0.16), 0.05)), 0.65)

    takes("hit_snow", 3, lambda i, k: mix(grit(0.26, 500 * k, 3400, 0.045, 0.3), gain(env(lowpass(noise(s(0.26)), 230 * k), 0.003, 0.05), 2.4)), 0.55)
    takes("hit_ice", 3, lambda i, k: mix(grit(0.16, 2600, 8000, 0.012), gain(ring([(1730 * k, 1), (2890 * k, 0.8), (4270 * k, 0.55), (6110 * k, 0.3)], 0.055, 0.34), 0.30), *[after(0.045 + 0.05 * j * rng.uniform(0.6, 1.3), gain(ring([(rng.uniform(3000, 6200), 1)], 0.03, 0.12), 0.13)) for j in range(4)]), 0.55)
    takes("hit_wood", 3, lambda i, k: mix(env(sweep(300 * k, 165 * k, 0.24), 0.0008, 0.030), gain(ring([(412 * k, 1), (905 * k, 0.5)], 0.035, 0.24), 0.45), grit(0.05, 900, 4200, 0.007), after(0.02, gain(grit(0.14, 1300, 5200, 0.03, 0.05), 0.9))), 0.62)
    takes("hit_rock", 3, lambda i, k: mix(grit(0.10, 1100, 6500, 0.010), gain(ring([(980 * k, 1), (1640 * k, 0.6), (2410 * k, 0.35)], 0.022, 0.2), 0.55), after(0.05, gain(grit(0.24, 700, 3600, 0.055, 0.035), 1.1))), 0.60)
    takes("hit_iron", 3, lambda i, k: mix(grit(0.05, 2200, 8000, 0.005), gain(ring([(612 * k, 0.7), (1371 * k, 1), (2239 * k, 0.8), (3517 * k, 0.45), (5230 * k, 0.2)], 0.24, 0.62), 0.42)), 0.50)
    # One of the Still Ones: the first take is older than this and made above.
    def still(k):
        return mix(grit(0.10, 900, 5200, 0.014), gain(env(sweep(700 * k, 400 * k, 0.32), 0.0008, 0.045), 0.6), gain(env(sweep(150 * k, 78, 0.32), 0.001, 0.05), 0.7), after(0.035, gain(grit(0.26, 1500, 6000, 0.06, 0.05), 0.8)))
    save("hit_stone_take2", still(1.06), 0.7)
    save("hit_stone_take3", still(0.93), 0.7)
    takes("crack", 2, lambda i, k: mix(*[after(0.035 * j * rng.uniform(0.7, 1.4), gain(grit(0.08, 500 + 260 * j, 5200, 0.012), 1.0 - 0.14 * j)) for j in range(5)], gain(env(sweep(190 * k, 62, 0.5), 0.001, 0.09), 1.1), after(0.18, gain(grit(0.34, 700, 3800, 0.09, 0.03), 1.3))), 0.72)

    takes("bash", 2, lambda i, k: mix(gain(env(sweep(210 * k, 74 * k, 0.4), 0.001, 0.075), 1.3), env(band(noise(s(0.2)), 260, 1800), 0.001, 0.03), gain(ring([(338 * k, 1), (721 * k, 0.5)], 0.06, 0.4), 0.35)), 0.78)
    takes("plunge", 2, lambda i, k: mix(gain(env(sweep(128 * k, 34, 0.85, 0.5), 0.001, 0.17), 1.7), env(lowpass(noise(s(0.85)), lambda t: 3200 * math.exp(-t * 9) + 180), 0.002, 0.12), after(0.06, gain(grit(0.7, 600, 3600, 0.16, 0.06), 1.0))), 0.88)
    # In time: high, clean and long. Late: a dull board, and nothing after it.
    for i, k in enumerate((1.06, 0.95)):
        save(f"parry_take{i + 2}", reverb(mix(bell([(1046 * k, 1), (1567 * k, 0.6), (2637 * k, 0.45), (3951 * k, 0.25)], 0.35, 0.8), env(highpass(noise(s(0.2)), 3000), 0.001, 0.02)), 0.5, 0.35), 0.6)
        save(f"block_take{i + 2}", mix(env(sweep(300 * k, 150 * k, 0.32), 0.001, 0.05), gain(env(band(noise(s(0.24)), 420, 2100), 0.001, 0.035), 0.8), after(0.03, gain(grit(0.16, 900, 3600, 0.035, 0.05), 0.7))), 0.75)
    save("tick_hit", mix(ring([(1865, 1), (3730, 0.25)], 0.022, 0.07), gain(grit(0.02, 3000, 9000, 0.002), 0.5)), 0.4)
    save("tick_kill", mix(ring([(622, 1), (1244, 0.35)], 0.075, 0.26), after(0.055, gain(ring([(415, 1), (830, 0.3)], 0.10, 0.24), 0.9)), gain(grit(0.02, 1500, 6000, 0.003), 0.5)), 0.5)


if __name__ == "__main__":
    main()
    files = sorted(OUT.glob("*.wav"))
    print(f"{len(files)} files, {sum(f.stat().st_size for f in files) / 1e6:.1f} MB")
