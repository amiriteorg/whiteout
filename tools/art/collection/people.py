"""Unarmed expedition cast. Build on WHITEOUT's own clothing, face and IK library."""

from unittest.mock import patch

import numpy as np
from chars import clearance, clips, heads, players, pose, xf
from chars.sculpt import lin, mix

# Head heights in metres. Features and ears are measured relative to that height.
CAST = {
    "kira": (
        players.scout,
        "scout",
        0.269,
        {
            "ear": 0.34,
            "earup": 1,
            "earh": 0.75,
            "jaw": 0.261,
            "chin": 0.103,
            "cheek": 0.36,
            "ew": 0.174,
            "eh": 0.091,
            "by": 0.561,
            "bt": 0.038,
            "btilt": 0.011,
            "ny": 0.334,
            "nl": 0.072,
            "mup": 0.013,
            "freckles": 6,
        },
    ),
    "eli": (
        players.tracker,
        "tracker",
        0.248,
        {
            "ear": 0.365,
            "earup": 10,
            "earh": 0.86,
            "jaw": 0.261,
            "chin": 0.111,
            "cheek": 0.334,
            "ey": 0.477,
            "btilt": 0.007,
            "bt": 0.047,
            "nl": 0.099,
            "ny": 0.345,
            "mup": 0.006,
        },
    ),
    "boden": (
        players.courier,
        "courier",
        0.256,
        {
            "ear": 0.294,
            "earup": 7,
            "earh": 0.86,
            "cheek": 0.365,
            "bt": 0.069,
            "btilt": 0.041,
            "ey": 0.48,
            "iris": 0.96,
            "bl": 0.223,
        },
    ),
    "silva": (
        players.ranger,
        "ranger",
        0.26,
        {
            "ear": 0.439,
            "earup": 4,
            "earh": 0.76,
            "cheek": 0.346,
            "jaw": 0.25,
            "chin": 0.108,
            "ew": 0.17,
            "eh": 0.084,
            "etilt": 0.117,
            "btilt": 0.016,
            "by": 0.562,
            "bt": 0.034,
            "ny": 0.339,
            "nl": 0.078,
            "mup": 0.011,
        },
    ),
}

COLORS = {
    "RUSTC": "#AF6149",
    "RUSTC_D": "#824333",
    "TEALC": "#53676C",
    "SCARF": "#B36043",
    "SCARF_D": "#83412E",
    "GOLD": "#C08A47",
    "GOLD_D": "#95623C",
    "CREAM": "#DDC8AD",
    "CREAM_D": "#BFA488",
    "OLIVE": "#896E51",
    "OLIVE_D": "#655344",
    "ROLL": "#BCAA98",
    "PLUMC": "#623343",
    "PLUMC_D": "#44222F",
    "SILVER": "#E4DDDA",
    "HIDE": "#785845",
    "STRAP": "#5D4337",
    "BOOTC": "#60483A",
    "PEWTER": "#C6B9A7",
}


def model(name):
    factory, role, height, features = CAST[name]
    shape, _tone, flush, brow, eyes, _ = heads.PAINT[role]
    skin = {"kira": "#E3AE88", "eli": "#D9A480", "boden": "#CA9069", "silva": "#E5B28D"}[name]
    paint = dict(shape, **features), skin, flush, brow, eyes, height
    # Overrides are local to the standalone cast. Leave the game generators unchanged.
    with patch.dict(heads.PAINT, {role: paint}), patch.dict(vars(players), {k: lin(v) for k, v in COLORS.items()}):
        rig, s, style = factory()
    o = rig.J["head"] + [0, -0.022, 0.012]
    # The central planes of the nose face into the cheek in the source sculpt.
    # Turn only those plates, respecting the winding of the wings and nostrils.
    for i, (indices, colors, marks, group) in enumerate(s.f):
        if len(indices) != 4 or marks[0] != heads.PLATE:
            continue
        pts = (np.array([s.v[j] for j in indices]) - o) / height
        x, y, z = pts.T
        if (
            x.min() < 0 < x.max()
            and max(abs(x)) < 0.055
            and y.min() > 0.25
            and y.max() < 0.57
            and z.min() > 0.14
            and np.cross(pts[1] - pts[0], pts[2] - pts[0])[2] < 0
        ):
            s.f[i] = (indices[::-1], [mix(c, lin(skin), 0.53) for c in colors[::-1]], marks[::-1], group)
    for i, (p, w) in enumerate(zip(s.v, s.w)):
        # Keep the face broad while lowering the crown, especially Eli's swept fringe.
        a = sum(v for b, v in w.items() if b.startswith(("head", "crown")))
        q = (p - o) / height
        if a:
            p[1] -= height * a * (0.047 * max(0, q[1]) + (0.28 if name == "eli" else 0.17) * max(0, q[1] - 0.72))
            p[0] *= 1 + a * (0.076 if name == "boden" else 0.045)
        if name == "boden" and a and q[1] < 0.15 and q[2] > 0.1:
            p[1] += height * a * (0.15 - q[1]) * 0.26
        if name == "boden" and any(b.startswith("scarf_") for b in w):
            # The spanner is rigid. Only its strap bends at the suspension point.
            s.w[i] = {"scarf_1": 1.0}
        if name == "silva" and any(b.startswith("hair_") for b in w) and p[2] > 0.075:
            p[0] += (-0.112 - p[0]) * 0.17
    if name == "kira":
        rig.J["crown_1"] -= np.array([0, 0.027, 0])
        w = {"chest": 0.82, "neck": 0.18}
        s.sheet(
            np.array(
                [
                    [[x, y, z - 0.022 * abs(x) / r] for x in (-r, 0, r)]
                    for y, r, z in [
                        (1.241, 0.077, 0.097),
                        (1.206, 0.079, 0.114),
                        (1.171, 0.051, 0.131),
                        (1.126, 0.006, 0.136),
                    ]
                ]
            ),
            lin("#505158"),
            0.007,
            ref=(0, 1.15, 0),
            w=w,
            top=True,
        )
    # Light wool and the turned lower edge read as a single band at game distance.
    for i, (f, cols, em, g) in enumerate(s.f):
        p = np.array([s.v[j] for j in f])
        if (
            name == "kira"
            and 0.631 < p[:, 1].mean() < 0.69
            and np.linalg.norm(p.mean(0)[[0, 2]]) > 0.15
            and p[:, 1].max() < 0.705
            and all(s.w[j].get("hips", 0) + sum(v for b, v in s.w[j].items() if b.startswith("coat")) > 0.8 for j in f)
        ):
            s.f[i] = (f, [lin("#E2C3A1")] * len(f), em, g)
        if name == "silva" and p[:, 1].mean() < 1.46:
            s.f[i] = (
                f,
                [mix(c, lin("#E9D1B4"), 0.72) if np.linalg.norm(c - lin("#AD9C84")) < 0.105 else c for c in cols],
                em,
                g,
            )
    return rig, s, style


CLIPS = (
    "idle",
    "idle_look",
    "walk",
    "run",
    "sprint",
    "turn_l",
    "turn_r",
    "jump",
    "fall",
    "land",
    "land_hard",
    "walk_back",
    "strafe_l",
    "strafe_r",
    "interact",
    "cast",
)


def bake(rig, mesh, style):
    """Resample the controls before IK. Blending the baked knee rotations sinks the planted foot."""
    motions = {}
    soles = {}
    for foot in ("foot_l", "foot_r"):
        soles[foot] = (
            np.array([p for p, w in zip(mesh.v, mesh.w) if w.get(foot, 0) > 0.99 and p[1] < 0.03]) - rig.J[foot]
        )
    for name, (controls, t, loop, drop) in clips.make(rig, style).items():
        if name not in CLIPS:
            continue
        fps = clips.FPS
        if name in clips.GROUND_SPEED:
            fps *= 2
            times = np.linspace(0, t[-1], len(t) * 2 - 1)
            dense = pose.Curves(len(times))
            for key, curve in controls.items():
                values = xf.pchip(t, curve, times, loop)
                if key.startswith("foot_") and key.endswith((".x", ".z")):
                    # Keep constant velocity through the last planted interval.
                    y = controls[key[:-1] + "y"]
                    stance = np.maximum(y[1:], y[:-1]) < 1e-6
                    values[1::2][stance] = ((curve[1:] + curve[:-1]) / 2)[stance]
                if key in ("foot_l.y", "foot_r.y"):
                    # Heel clearance on the final half-step as the boot swings forward.
                    values = np.where(values > 1e-7, np.maximum(values, 0.008 / rig.L), 0.0)
                dense[key] = values
            controls, t = dense, times
        rot, hips, report, world, positions = pose.evaluate(rig, controls, fps, loop, autodrop=drop)
        if name in clips.GROUND_SPEED:
            for foot, points in soles.items():
                low = (points @ world[foot][:, 1, :].T).min(0) + positions[foot][:, 1]
                hips[:, 1] -= np.minimum(low, 0)
        motions[name] = {"t": t, "loop": loop, "rot": rot, "hips": hips, "rep": report, "G": world, "X": positions}
    return motions


def animate(name, rig, s, style):
    # No weapon is equipped in these clips. Both arms are free to counter the stride.
    style.pop("hold", None)
    style.pop("port", None)
    heavy = name == "boden"
    relaxed = 24 if heavy else 20 if name == "kira" else 17
    style["idle"] = {
        "h.x": -0.009,
        "h.y": -0.013,
        "h.roll": -0.7,
        "h.yaw": 0,
        "spine.roll": 0.4,
        "chest.roll": 0.3,
        "chest.yaw": 0,
        "fL.x": 0.042,
        "fR.x": 0.042,
        "fL.z": 0.008,
        "fR.z": -0.008,
        "fL.yaw": 6,
        "fR.yaw": 6,
        "lL.out": 4,
        "aL.abd": relaxed,
        "aR.abd": relaxed,
        "aL.elbow": 9,
        "aR.elbow": 9,
        "aL.swing": -5,
        "aR.swing": -5,
        "head.yaw": 0,
        "head.roll": 0,
    }
    style["override"] = [
        (CLIPS, {"fing_l.curl": 0.17, "fing_r.curl": 0.17}),
        (("run", "sprint"), {"fing_l.curl": 0.56, "fing_r.curl": 0.56}),
    ]
    if heavy:
        # The waxed jacket keeps its shape when Boden is standing still.
        style["override"].append(
            (
                ("idle", "idle_look"),
                {"coat.set": 1.0, "coat.fwd": 6, "coat.side": 1, "coat.back": 2, "wind.x": 0.18, "wind.z": -0.32},
            )
        )
        style["idle"].update({"h.x": 0, "h.roll": 0, "fL.x": 0.015, "fR.x": 0.015, "fL.z": 0, "fR.z": 0})
    gait = style["gait"]
    # Kira takes quick light steps. Boden has less shoulder rotation under his pack.
    swing, lean, roll, drive = {
        "kira": (41, 10, 4, 0.34),
        "eli": (39, 10, 3.8, 0.325),
        "boden": (31, 12, 5, 0.292),
        "silva": (35, 8, 3.4, 0.315),
    }[name]
    gait.setdefault("walk", {}).update(
        bob=0.023,
        sway=0.039 if heavy else 0.028,
        fsw=-34,
        arm=(-5, swing * 0.54),
        lift=(0.081, 0.11, 0.015),
        elbow=(22, 10),
    )
    gait["run"].update(
        bob=-0.044 if heavy else -0.049,
        fsw=-81,
        arm=(-10, swing),
        lift=(drive, 0.321, 0.047),
        roll=roll,
        lean=lean,
        hyaw=11,
        cyaw=12 if heavy else 15,
        k1=0.74,
        k2=0.59,
        elbow=(68 if heavy else 73, 16),
        hcross=5 if heavy else 9,
    )
    gait["sprint"].update(
        bob=-0.055, arm=(-8, swing * 1.35), fsw=-99, lift=(drive + 0.087, 0.42, 0.06), k1=0.7, k2=0.54, elbow=(79, 20)
    )
    baked = bake(rig, s, style)
    clearance.clear(rig, s, baked)
    if heavy:
        # At rest the wrench pouch pulls the right panel down. The collision
        # capsules alone lift it as far as a running knee, hiding the pouch.
        for clip in ("idle", "idle_look"):
            for bone, track in baked[clip]["rot"].items():
                if bone.startswith("coat_"):
                    baked[clip]["rot"][bone] = xf.blend(
                        np.broadcast_to(np.eye(3), track.shape), track, np.full(len(track), 0.135)
                    )
        for c in baked.values():
            r = c["rot"]["scarf_1"]
            c["rot"]["scarf_1"] = xf.blend(np.broadcast_to(np.eye(3), r.shape), r, np.full(len(r), 0.46))
    return {
        n: {
            "t": c["t"],
            "rot": c["rot"],
            "pos": {"hips": c["hips"], **c.get("pos", {})},
            "scale": c.get("scale", {}),
            "loop": c["loop"],
        }
        for n, c in baked.items()
    }
