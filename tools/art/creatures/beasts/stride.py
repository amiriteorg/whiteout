"""Footfall-driven motion for the standalone quadrupeds. Positive Z is forward."""

import numpy as np

from .kit import LEGS, fk, gait, mix, xf


def travel(sk, h, speed, frames, style, spring=1.0, head=0, fps=60, add=None, duty=None, reach=1.0, high=1.0, sink=0.0, bend=None, mid=(0.0, 0.0)):
    """Use a four-beat walk, diagonal trot or rotary gallop. Keep the gaze stable in world space.
    add: curves on top, numbers or f(t, wave). duty: share of the cycle a foot stands. reach: how far the legs swing out in the gallop; high: lift of the feet;
    mid: how far ahead the feet stand (front, hind), in shoulder heights. sink: how much lower the body travels, in shoulder heights. bend: other cannon angles, as `angles` below."""
    run = style == "run"
    trot = style == "trot"
    if run:
        # The hind pair push off, the opposite foreleg catches the weight,
        # then both hind feet come under the ribs for the next gather.
        phase = (0.56, 0.45, 0, 0.115)
        stance = min(0.20, round(0.62 * h / speed * fps) / frames)
        lift = (0.244 * h, 0.202 * h)
        angles = {
            "front": ([0, 0.52, 1], [-29, 3, 44], [0, 0.24, 0.46, 0.74, 0.9, 1], [44, 88, 54, -22, -48, -29]),
            "hind": ([0, 0.48, 1], [-37, -6, 39], [0, 0.24, 0.5, 0.75, 0.9, 1], [39, 67, 26, -32, -53, -37]),
        }
        foot = ([0, 0.53, 0.78, 1], [0, 0, 14, 39], [0, 0.26, 0.56, 0.81, 1], [39, 57, 38, 10, 0])
    else:
        phase = (0.50, 0, 0, 0.50) if trot else (0.25, 0.75, 0, 0.50)
        stance = min(0.39 if trot else 0.60, round((0.55 if trot else 0.66) * h / speed * fps) / frames)
        lift = (0.15 * h, 0.136 * h) if trot else (0.095 * h, 0.082 * h)
        angles = {
            "front": ([0, 0.5, 1], [-17, 3, 32], [0, 0.30, 0.60, 0.86, 1], [32, 58, 21, -24, -17]),
            "hind": ([0, 0.5, 1], [-24, -4, 30], [0, 0.31, 0.64, 0.87, 1], [30, 40, -9, -30, -24]),
        }
        foot = ([0, 0.64, 1], [0, 0, 30], [0, 0.3, 0.62, 0.86, 1], [30, 48, 20, 3, 0])

    stance = stance if duty is None else duty
    lift = (lift[0] * high, lift[1] * high)
    angles = bend or angles

    def body(t, wave):
        o = core(t, wave)
        o["hips.y"] = o["hips.y"] - sink * h
        for k, v in (add or {}).items():
            o[k] = o.get(k, 0) + (v(t, wave) if callable(v) else v)
        return o

    def core(t, wave):
        if run:
            # Arch during collection, unfold in suspension. Opposing pitch
            # over the lumbar and thoracic joints keeps the chin level.
            arch = spring * wave(0.86)
            rock = 4.0 * wave(0.54)
            hip = rock - 11 * arch
            spine = 17 * arch
            chest = 9 * arch - 3 * wave(0.32)
            neck = 18 - rock - 12 * arch
            # Extend the forepaws ahead of the chest and drive the rear
            # pair backwards. Shorten the inward arcs to clear the pads.
            sweep = {}
            for (end, side, _), strike in zip(LEGS, phase):
                q = (t - round(frames * strike) / frames) % 1
                u = np.clip((q - stance) / (1 - stance), 0, 1)
                sweep[end + "_" + side + ".z"] = (1 if end == "front" else -1) * h * 0.198 * reach * np.sin(np.pi * u) ** 1.12
            return {
                **sweep,
                "hips.y": h * (-0.108 - 0.044 * wave(0.104) - 0.026 * wave(0.104, 2)),
                "hips.z": h * 0.037 * wave(0.27),
                "hips.pitch": hip,
                "spine.pitch": spine,
                "chest.pitch": chest,
                "chest.roll": 2.4 * wave(0.54),
                "hips.roll": -2 * wave(0.12),
                "neck.pitch": neck,
                "head.pitch": head + 3 - hip - spine - chest - neck + 2 * wave(0.63),
                "ear_l.pitch": -24 + 3 * wave(0.68),
                "ear_r.pitch": -23 + 4 * wave(0.72),
                "tail_1.pitch": 31 - hip + 6 * wave(0.28),
                "tail_2.pitch": 5 + 8 * wave(0.46),
                "tail_3.pitch": -9 + 11 * wave(0.59),
                "tail_1.yaw": 4 * wave(0.57),
                "tail_2.yaw": 5 * wave(0.74),
                "tail_3.yaw": 6 * wave(0.88),
            }
        height = -0.09 if trot else -0.063
        return {
            "hips.y": h * (height - (0.025 if trot else 0.013) * wave(0.17, 2)),
            "hips.x": h * (0.012 if trot else 0.026) * wave(0.25),
            "hips.yaw": 4 * wave(0.1),
            "spine.yaw": -4.8 * wave(0.11),
            "chest.yaw": -3 * wave(0.16),
            "hips.roll": 3 * wave(0.19),
            "chest.roll": -4.3 * wave(0.34),
            "hips.pitch": 1.5 * wave(0.26, 2),
            "chest.pitch": -1.6 * wave(0.27, 2),
            "neck.pitch": (9 if trot else 4) + 3.3 * wave(0.36, 2),
            "head.pitch": head - (8 if trot else 4) - 2.5 * wave(0.38, 2),
            "neck.yaw": 3 * wave(0.21),
            "tail_1.yaw": 6 * wave(0.27),
            "tail_2.yaw": 8 * wave(0.42),
            "tail_3.yaw": 11 * wave(0.56),
            "tail_1.pitch": (17 if trot else 7) + 2 * wave(0.26, 2),
            "tail_2.pitch": 3 * wave(0.42, 2),
            "tail_3.pitch": 5 * wave(0.58, 2),
        }

    clip = gait(
        sk,
        speed,
        frames,
        stance,
        phase,
        lift,
        body,
        (((0.016 if run else -0.02) + mid[0]) * h, (0.012 + mid[1]) * h),
        cannon=angles,
        foot=foot,
        k=(0.57, 0.53) if run else (0.67, 0.65),
        fps=fps,
    )
    clip["contacts"] = {
        f"{end}_foot_{side}": [round(frames * p), round(stance * frames)] for p, (end, side, _) in zip(phase, LEGS)
    }
    return clip


def clear_paws(sk, mesh, clip):
    """Correct small worst-case sole penetrations after the segmented leg IK."""
    rotations, positions = fk(sk, clip)
    minimum = np.zeros(len(clip["t"]))
    for end, side, _ in LEGS:
        bone = f"{end}_foot_{side}"
        sole = np.array([p for p, w in zip(mesh.v, mesh.w) if w.get(bone, 0) > 0.99])
        if len(sole):
            y = (sole - sk.J[bone]) @ rotations[bone][:, 1, :].T + positions[bone][:, 1]
            minimum = np.minimum(minimum, y.min(0))
    clip["pos"]["hips"][:, 1] -= minimum


def land(sk, S, jump):
    # Sample contact at twice the playback rate. Even between corrected
    # keys a bent limb extends slightly as its joints interpolate.
    times = np.linspace(0, jump["t"][-1], round(jump["t"][-1] * 120) + 1)
    i = np.clip(np.searchsorted(jump["t"], times) - 1, 0, len(jump["t"]) - 2)
    u = (times - jump["t"][i]) / (jump["t"][i + 1] - jump["t"][i])
    jump["rot"] = {k: xf.blend(r[i], r[i + 1], u) for k, r in jump["rot"].items()}
    jump["pos"] = {k: mix(p[i], p[i + 1], u[:, None]) for k, p in jump["pos"].items()}
    jump["t"] = times
    rotations, positions = fk(sk, jump)
    minimum = np.zeros(len(jump["t"]))
    for end in ("front", "hind"):
        for side in "lr":
            bone = end + "_foot_" + side
            sole = np.array([p for p, w in zip(S.v, S.w) if w.get(bone, 0) > 0.99])
            y = (sole - sk.J[bone]) @ rotations[bone][:, 1, :].T + positions[bone][:, 1]
            minimum = np.minimum(minimum, y.min(0))
    # Share the midpoint correction with both neighbours so a 60 Hz
    # import still clears the floor when its keys are interpolated.
    lift = -minimum[::2]
    extra = np.maximum(0, -minimum[1::2] - (lift[:-1] + lift[1:]) * 0.5)
    lift += np.maximum(np.r_[0, extra], np.r_[extra, 0])
    jump["t"] = times[::2]
    for group in ("rot", "pos"):
        jump[group] = {k: v[::2].copy() for k, v in jump[group].items()}
    jump["pos"]["hips"][:, 1] += lift
