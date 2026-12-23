"""The one human bone hierarchy. Every bone's rest rotation is identity except the hand sockets, so a local rotation is
simply the turn away from the rest pose in model axes. Legs stand straight down, arms hang in a shallow A."""
import numpy as np
from . import xf, trail

HUMAN = [("root", None), ("hips", "root"), ("spine", "hips"), ("chest", "spine"), ("neck", "chest"), ("head", "neck"),
         ("shoulder_l", "chest"), ("upper_arm_l", "shoulder_l"), ("lower_arm_l", "upper_arm_l"), ("hand_l", "lower_arm_l"),
         ("shoulder_r", "chest"), ("upper_arm_r", "shoulder_r"), ("lower_arm_r", "upper_arm_r"), ("hand_r", "lower_arm_r"),
         ("hand_socket_r", "hand_r"), ("back_socket", "chest"),
         ("upper_leg_l", "hips"), ("lower_leg_l", "upper_leg_l"), ("foot_l", "lower_leg_l"),
         ("upper_leg_r", "hips"), ("lower_leg_r", "upper_leg_r"), ("foot_r", "lower_leg_r"),
         ("scarf_1", "chest"), ("scarf_2", "scarf_1"), ("scarf_3", "scarf_2"), ("scarf_4", "scarf_3"),
         ("coat_l_1", "hips"), ("coat_l_2", "coat_l_1"), ("coat_r_1", "hips"), ("coat_r_2", "coat_r_1"),
         ("coat_b_1", "hips"), ("coat_b_2", "coat_b_1"),
         ("hair_1", "head"), ("hair_2", "hair_1"), ("hair_3", "hair_2"), ("hair_4", "hair_3"), ("crown_1", "head"),
         # added last, so that every older bone keeps its index
         ("hand_socket_l", "hand_l"), ("finger_l_1", "hand_l"), ("finger_l_2", "finger_l_1"), ("finger_r_1", "hand_r"), ("finger_r_2", "finger_r_1")]


class Skel:
    """Generic skeleton: names, parents, rest joint positions (model space), optional rest rotations (global)."""

    def __init__(self, bones, joints, restrot=None):
        self.names = [b for b, _ in bones]
        self.parent = {b: p for b, p in bones}
        self.J = {b: np.asarray(joints[b], float) for b in self.names}
        self.R = {b: np.eye(3) for b in self.names}
        self.R.update(restrot or {})

    def local_rest(self, b):
        p = self.parent[b]
        if p is None:
            return self.R[b], self.J[b]
        return self.R[p].T @ self.R[b], self.R[p].T @ (self.J[b] - self.J[p])

    def ibm(self, b):
        m = np.eye(4)
        m[:3, :3] = self.R[b].T
        m[:3, 3] = -self.R[b].T @ self.J[b]
        return m


class Human(Skel):
    def __init__(self, d):
        """d: dimensions in metres, see cast.py"""
        self.d = d
        g = d.get
        J = {"root": (0, 0, 0)}
        hy = d["ankle"] + d["shin"] + d["thigh"]
        self.L = d["shin"] + d["thigh"]
        self.hipy = hy
        J["hips"] = (0, hy + 0.05 * self.L, 0)
        J["spine"] = (0, d["spine"], -0.005)
        J["chest"] = (0, d["chest"], -0.012)
        J["neck"] = (0, d["neck"], -0.012)
        J["head"] = (0, d["head"], g("headz", 0.004))
        self.A = {}
        for s, k in ((1, "l"), (-1, "r")):
            J["shoulder_" + k] = (s * d["shx"] * 0.35, d["shy"] + 0.01, 0.0)
            S = np.array([s * d["shx"], d["shy"], -0.008])
            A = xf.rz(s * d["adeg"])
            self.A[k] = A
            J["upper_arm_" + k] = S
            J["lower_arm_" + k] = S + A @ [0, -d["uarm"], 0]
            J["hand_" + k] = S + A @ [0, -d["uarm"] - d["farm"], 0]
            J["upper_leg_" + k] = (s * d["hipx"], hy, 0)
            J["lower_leg_" + k] = (s * d["hipx"], d["ankle"] + d["shin"], 0)
            J["foot_" + k] = (s * d["hipx"], d["ankle"], 0)
        self.arm = d["uarm"] + d["farm"]
        self.short = float(np.clip((.383 - self.arm) / .06, 0, 1.2))      # arms shorter than any drawn before: what is fixed in metres has to be reached for
        self.reach = g("reach", self.short)                      # the same for the glider's bar alone, which also asks how high the shoulders are
        self.grip = np.array([0, -g("grip", 0.075), 0.012])      # in the straight-down hand frame
        h = g("hand_s", 1.0)                                     # size of the hands: where the knuckles are
        for s, k in ((1, "l"), (-1, "r")):
            J["hand_socket_" + k] = np.asarray(J["hand_" + k]) + self.A[k] @ self.grip
            J["finger_%s_1" % k] = np.asarray(J["hand_" + k]) + self.A[k] @ [-.005 * s * h, -.066 * h, 0]
            J["finger_%s_2" % k] = np.asarray(J["hand_" + k]) + self.A[k] @ [-.013 * s * h, -.094 * h, 0]
        self.SOCK = xf.rx(90.0)
        J["back_socket"] = d["back"]
        for b in ("scarf_1", "scarf_2", "scarf_3", "scarf_4", "coat_l_1", "coat_l_2", "coat_b_1", "coat_b_2",
                  "hair_1", "hair_2"):
            J[b] = d[b]
        for b in ("coat_l_1", "coat_l_2"):
            J[b.replace("_l_", "_r_")] = np.asarray(d[b]) * [-1, 1, 1]
        # a long braid uses four joints, everyone else two; the bobble of a hat has its own
        for b in ("hair_3", "hair_4"):
            J[b] = d.get(b, d["hair_tip"])
        J["crown_1"] = d.get("crown_1", J["head"])
        self.hair_n = 4 if "hair_3" in d else 2
        self.extra = trail.bones(d.get("trails", ()))          # tails, second scarf end, loose hair, lantern: after every older bone
        for c in d.get("trails", ()):
            for i, p in enumerate(c["joints"]):
                J[trail.name(c, i)] = p
        if g("twist"):          # last of all: they share out the turn of the shoulder and of the wrist along the sleeve
            for k in "lr":
                self.extra += [("upper_arm_twist_" + k, "upper_arm_" + k), ("lower_arm_twist_" + k, "lower_arm_" + k)]
                J["upper_arm_twist_" + k], J["lower_arm_twist_" + k] = J["upper_arm_" + k], J["lower_arm_" + k]
        super().__init__(HUMAN + self.extra, J, {"hand_socket_%s" % k: self.A[k] @ self.SOCK for k in "lr"})
        self.tips = {"scarf": np.asarray(d["scarf_tip"], float), "hair": np.asarray(d["hair_tip"], float),
                     "coat_l": np.asarray(d["coat_l_tip"], float), "coat_b": np.asarray(d["coat_b_tip"], float)}
        if "crown_tip" in d:
            self.tips["crown"] = np.asarray(d["crown_tip"], float)
        self.tips["coat_r"] = self.tips["coat_l"] * [-1, 1, 1]
        # sole support points in the foot frame (y down is negative, z forward)
        self.sole = dict(h=d["ankle"], heel=d["heel"], ball=d["ball"], toe=d["toe"], ty=d["toe_y"])

    def roll(self, phi, anchor):
        """Rolling contact without slip. phi: toe-up angle. anchor: where the flat foot's ankle would stand along z.
        Returns ankle z and y so the sole's lowest point touches y=0."""
        s = self.sole
        phi, anchor = np.broadcast_arrays(np.asarray(phi, float), np.asarray(anchor, float))
        d = np.hypot(s["toe"] - s["ball"], s["ty"])
        lim = -np.degrees(np.arctan2(s["ty"], s["toe"] - s["ball"]))
        c, si = np.cos(phi * xf.D2R), np.sin(phi * xf.D2R)

        def ank(pz, ly, lz):   # foot rotated by toe-up phi about X: (y,z) -> (c*y + s*z, -s*y + c*z)
            return pz - (-si * ly + c * lz), -(c * ly + si * lz)
        h = -s["h"]
        a = ank(anchor + s["heel"], h, s["heel"])
        b = ank(anchor + s["ball"], h, s["ball"])
        t = ank(anchor + s["ball"] + d, h + s["ty"], s["toe"])
        z = np.where(phi > 0, a[0], np.where(phi > lim, b[0], t[0]))
        y = np.where(phi > 0, a[1], np.where(phi > lim, b[1], t[1]))
        return z, y
