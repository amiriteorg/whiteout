"""Unarmed expedition cast. Build on WHITEOUT's own clothing, face and IK library."""

from unittest.mock import patch

import numpy as np
import patterns as players
from chars import clearance, clips, heads, pose, xf
from chars.rig import Human
from chars.sculpt import lin, mix

# Head heights in metres. Features and ears are measured relative to that height.
CAST = {
    "kira": (
        players.scout,
        "scout",
        0.243,
        {
            "ear": 0.407,
            "earup": -1,
            "earh": 0.808,
            "earback": 0.59,
            "cheek": 0.334,
            "ex": 0.153,
            "ey": 0.483,
            "ew": 0.162,
            "eh": 0.091,
            "etilt": 0.093,
            "lid": 0.036,
            "iris": 0.841,
            "lash": 0.881,
            "flick": 0.87,
            "by": 0.593,
            "bt": 0.048,
            "btilt": 0.009,
            "bl": 0.177,
            "bx": 0.058,
            "barch": 0.011,
            "bend": 0.35,
            "my": 0.211,
            "mw": 0.080,
            "mup": -0.002,
            "lip": 0.28,
        },
    ),
    "eli": (
        players.tracker,
        "tracker",
        0.242,
        {
            "ear": 0.354,
            "earup": 5,
            "earh": 0.86,
            "jaw": 0.261,
            "chin": 0.111,
            "cheek": 0.334,
            "ey": 0.477,
            "btilt": 0.007,
            "bt": 0.047,
            "nl": 0.090,
            "ntop": 0.495,
            "blush": 0.14,
            "ny": 0.345,
            "mup": 0.006,
        },
    ),
    "boden": (
        players.courier,
        "courier",
        0.256,
        {
            "ear": 0.315,
            "earup": 7,
            "earh": 0.86,
            "cheek": 0.354,
            "bt": 0.069,
            "btilt": 0.048,
            "ey": 0.48,
            "iris": 0.96,
            "blush": 0.26,
            "nw": 0.076,
            "nl": 0.133,
            "bl": 0.223,
        },
    ),
    "silva": (
        players.ranger,
        "ranger",
        0.274,
        {
            "ear": 0.359,
            "earup": -2,
            "earh": 0.76,
            "cheek": 0.346,
            "jaw": 0.262,
            "chin": 0.108,
            "ew": 0.164,
            "eh": 0.074,
            "etilt": 0.077,
            "btilt": 0.016,
            "by": 0.562,
            "bt": 0.034,
            "ny": 0.339,
            "nl": 0.071,
            "ntop": 0.476,
            "blush": 0.17,
            "mup": 0.011,
        },
    ),
}

COLORS = {
    "RUSTC": "#BA694D",
    "RUSTC_D": "#824333",
    "TEALC": "#53656C",
    "SCARF": "#B36043",
    "GOLD": "#CB934E",
    "GOLD_D": "#95623C",
    "CREAM": "#DDC8AD",
    "CREAM_D": "#BFA488",
    "OLIVE": "#998565",
    "OLIVE_D": "#655344",
    "ROLL": "#BCAA98",
    "PLUMC": "#603644",
    "PLUMC_D": "#44222F",
    "SILVER": "#CEC7C5",
    "HIDE": "#745646",
    "STRAP": "#543F36",
    "BOOTC": "#684F41",
    "PEWTER": "#D2C7BC",
    "SLATEC": "#58545C",
    "SLATEC_D": "#47444A",
    "NIGHT": "#4D4C59",
    "NIGHT_D": "#41404A",
    "MITT": "#493B39",
    "BARK": "#685145",
}


def refit(name, rig, mesh):
    """Fit the field pattern before baking. Dimensions are in metres, ratios are relative to the pattern."""
    # Dressed height, hip pivot, belt, head, boot, waist, chest, arm length, sleeve width
    height, hip, belt, head, boot, waist, chest, length, sleeve = {
        "kira": (1.48, 0.690, 0.955, 1.00, 0.983, 0.977, 0.955, 1.019, 0.81),
        "eli": (1.74, 0.89, 1.075, 1.00, 0.97, 1.01, 1.085, 1.069, 0.89),
        "boden": (2.05, 1.052, 1.045, 1.10, 1.21, 1.215, 1.205, 1.15, 1.13),
        "silva": (1.89, 1.042, 1.115, 1.005, 0.94, 0.974, 0.935, 1.165, 0.95),
    }[name]
    d = rig.d.copy()
    points = np.asarray(mesh.v)
    old_top = points[:, 1].max()
    pivot = height - (old_top - d["head"]) * head
    levels = (0, d["ankle"], rig.hipy, d["head"], old_top)
    target = (0, boot * d["ankle"], hip, pivot, height)
    widths = (rig.hipy, belt, d["shy"] - 0.065, d["shy"], d["head"])

    def body(p):
        x, y, z = np.asarray(p).T
        w = np.interp(y, widths, (boot, waist, chest, chest, head))
        depth = np.interp(y, widths, (boot, waist, (chest + boot) / 2, chest, head))
        # Keep the boots true to their contact hull, then taper the side profile
        # through the coat and pack so the back sits closer to the spine.
        depth *= np.interp(
            y,
            (0.20, 0.50, belt, rig.d["head"]),
            (1, 0.94, {"kira": 0.91, "eli": 0.92, "boden": 0.90, "silva": 0.90}[name], 0.97),
        )
        if name == "kira":
            depth *= 1 + np.interp(y, widths, (0, 0.121, 0.204, 0, 0)) * np.clip(z / 0.086, 0, 1)
        return np.array([x * w, np.interp(y, levels, target), z * depth]).T

    def skull(p):
        return (np.asarray(p) - [0, rig.d["head"], 0]) * head + [0, pivot, 0]

    for key in d:
        if key.startswith(("hair_", "coat_", "crown_", "scarf_")) and isinstance(d[key], tuple):
            fixed = key.startswith("crown_") or (key.startswith("hair_") and name != "silva")
            d[key] = (skull if fixed else body)(d[key])
    for key in ("ankle", "heel", "toe", "toe_y", "ball", "hipx"):
        d[key] *= boot
    for key in ("spine", "chest", "neck", "head", "shy"):
        d[key] = float(np.interp(d[key], levels, target))
    for key in ("thigh", "shin"):
        d[key] *= (hip - d["ankle"]) / rig.L
    d["shx"] *= chest
    d["shy"] -= {"kira": 0, "eli": 0.042, "boden": 0.005, "silva": 0.030}[name]
    d["body_r"] *= chest
    d["back"] = body(d["back"])
    d["uarm"] *= length
    d["farm"] *= length
    d["grip"] = rig.grip[1] * -length
    d["hand_s"] = d.get("hand_s", 1) * length
    fitted = Human(d)
    # Transform hands and sockets in each sleeve's own frame so the A-pose
    # angle, finger pivots and elbow match the updated two-bone IK lengths.
    scale = np.array([sleeve, length, sleeve])
    fitted.grip = rig.grip * scale
    result = body(points)
    fixed = ("head", "crown") if name == "silva" else ("head", "crown", "hair_")
    for side in "lr":
        arm = "upper_arm_" + side
        a = rig.A[side]

        def arm_point(p, a=a, arm=arm):
            return ((p - rig.J[arm]) @ a * scale) @ a.T + fitted.J[arm]

        for joint in ("finger_" + side + "_1", "finger_" + side + "_2", "hand_socket_" + side):
            fitted.J[joint] = arm_point(rig.J[joint])
        bones = ("upper_arm_" + side, "lower_arm_" + side, "hand_" + side, "finger_" + side)
        blend = np.array([sum(v for b, v in w.items() if b.startswith(bones)) for w in mesh.w])
        result += (arm_point(points) - result) * blend[:, None]
    blend = np.array([sum(v for b, v in w.items() if b.startswith(fixed)) for w in mesh.w])
    result += (skull(points) - result) * blend[:, None]
    assert abs(result[:, 1].max() - height) < 1e-5, name
    mesh.v[:] = list(result)
    return fitted


def model(name):
    factory, role, height, features = CAST[name]
    shape, _tone, flush, brow, eyes, _ = heads.PAINT[role]
    skin = {"kira": "#F3BB95", "eli": "#E1AA87", "boden": "#DD9F79", "silva": "#E5B28D"}[name]
    if name == "kira":
        brow, eyes = "#4F2E23", "#4A352D"
    paint = dict(shape, simple=1, **features), skin, flush, brow, eyes, height
    # Overrides are local to the standalone cast. Leave the game generators unchanged.
    with patch.dict(heads.PAINT, {role: paint}), patch.dict(vars(players), {k: lin(v) for k, v in COLORS.items()}):
        rig, s, style = factory()
    o = rig.J["head"] + [0, -0.022, 0.012]
    for i, (p, w) in enumerate(zip(s.v, s.w)):
        # Keep the face broad while lowering the crown, especially Eli's swept fringe.
        a = sum(v for b, v in w.items() if b.startswith(("head", "crown")))
        q = (p - o) / height
        if a:
            p[1] -= (
                height
                * a
                * (
                    (0.081 if name == "kira" else 0.047) * max(0, q[1])
                    + (0.28 if name == "eli" else 0.04 if name == "kira" else 0.17) * max(0, q[1] - 0.72)
                )
            )
            p[0] *= 1 + a * (0.074 if name == "boden" else 0.042 if name == "kira" else 0.024)
        if name == "boden" and a and q[1] < 0.15 and q[2] > 0.1:
            p[1] += height * a * (0.15 - q[1]) * 0.26
        if name == "boden" and any(b.startswith("scarf_") for b in w):
            # The spanner is rigid. Only its strap bends at the suspension point.
            s.w[i] = {"scarf_1": 1.0}
        if name == "silva" and any(b.startswith("hair_") for b in w) and p[2] > 0.075:
            p[0] += (-0.092 - p[0]) * 0.17
    # Paint the exposed planes of the garment before smoothing the lighting.
    # Split twisted panels first so baggy knees and elbows retain their folds.
    s.split()
    for i, (f, cols, em, g) in enumerate(s.f):
        if em[0] or any("head" in s.w[j] for j in f):
            continue
        p = np.array([s.v[j] for j in f])
        if name == "silva" and p[:, 1].mean() < 1.46:
            cols = [mix(c, lin("#E9D1B4"), 0.72) if np.linalg.norm(c - lin("#AD9C84")) < 0.105 else c for c in cols]
        normal = np.cross(p[1] - p[0], p[2] - p[0])
        area = np.linalg.norm(normal)
        if area > 0.00048:
            wash = (0.46 * normal[1] + 0.12 * normal[0] + 0.072 * normal[2]) / area
            cols = [c * (1 + wash * np.array([1.13, 1, 0.84])) for c in cols]
        s.f[i] = f, cols, em, g
    style["tempo"] = {"kira": 0.91, "eli": 1.06, "boden": 1.24, "silva": 1.15}[name]
    # Retain sharp borders on folds while blending light across adjoining cloth and face facets.
    s.soft = True
    return refit(name, rig, s), s, style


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
    heavy = name == "boden"
    relaxed = {"kira": 21.0, "eli": 17, "boden": 20, "silva": 20}[name]
    stance = {"kira": 0.054, "eli": 0.036, "boden": 0.044, "silva": 0.030}[name]
    style["idle"] = {
        "h.x": -0.002,
        "h.y": -0.004,
        "h.roll": -0.7,
        "h.yaw": 0,
        "spine.roll": 0.4,
        "chest.roll": 0.3,
        "chest.yaw": 0,
        "fL.x": stance,
        "fR.x": stance,
        "fL.z": 0.008,
        "fR.z": -0.008,
        "fL.yaw": 3,
        "fR.yaw": 3,
        "lL.out": 4,
        "aL.abd": relaxed,
        "aR.abd": relaxed,
        "aL.pron": 19,
        "aR.pron": 19,
        "aL.elbow": 9,
        "aR.elbow": 9,
        "aL.swing": -5,
        "aR.swing": -5,
        "head.yaw": 0,
        "head.roll": 0,
    }
    if name == "kira":
        style["idle"].update(
            {
                "h.y": 0,
                "h.z": 0.034,
                "neck.pitch": 4,
                "head.pitch": -4,
                "fL.z": 0,
                "fR.z": 0,
                "fL.yaw": 1,
                "fR.yaw": 1,
                "lL.out": 1,
                "aL.pron": 12,
                "aR.pron": 12,
            }
        )
    style["override"] = [
        (CLIPS, {"fing_l.curl": 0.06, "fing_r.curl": 0.06}),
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
        style["idle"].update({"h.x": 0, "h.roll": 0, "fL.x": stance, "fR.x": stance, "fL.z": 0, "fR.z": 0})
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
    if name == "kira":
        # The hood cord is sewn to the pack. Limit the free swing of each
        # segment, especially when Kira leans forward to sprint.
        for clip in baked.values():
            for bone, track in clip["rot"].items():
                if bone.startswith("scarf_"):
                    clip["rot"][bone] = xf.blend(
                        np.broadcast_to(np.eye(3), track.shape), track, np.full(len(track), 0.13)
                    )
        # The cropped coat ends above the knee. Roll the leading edge around
        # the lifted thigh so the cream band clears the front trouser fold.
        for action in ("walk", "run", "sprint"):
            clip = baked[action]
            for side, sign in (("l", 1), ("r", -1)):
                thigh = xf.T(clip["G"]["hips"]) @ clip["G"]["upper_leg_" + side]
                lift = np.clip((-thigh[:, 2, 1] - 0.10) / 0.55, 0, 1)
                bone = "coat_" + side + "_1"
                clip["rot"][bone] = xf.ry(sign * 25 * lift) @ xf.rx(-19 * lift) @ clip["rot"][bone]
    # Keep the coats close to the hips at rest. The running knee clearance
    # otherwise lifts one hem and twists the hip pouch against the map rolls.
    for clip in ("idle", "idle_look"):
        for bone, track in baked[clip]["rot"].items():
            if bone.startswith("coat_"):
                amount = 0.135 if heavy or name == "kira" else 0.095
            elif name == "eli" and bone.startswith("scarf_"):
                amount = 0.24
            else:
                continue
            baked[clip]["rot"][bone] = xf.blend(
                np.broadcast_to(np.eye(3), track.shape), track, np.full(len(track), amount)
            )
    if heavy:
        for c in baked.values():
            r = c["rot"]["scarf_1"]
            c["rot"]["scarf_1"] = xf.blend(np.broadcast_to(np.eye(3), r.shape), r, np.full(len(r), 0.24))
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
