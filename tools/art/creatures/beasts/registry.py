"""What exists and how to build it."""
import importlib
import os
from chars import export
from chars.sculpt import Sculpt
from .kit import Clean
export.GEN = "WHITEOUT tools/art/creatures"
CREATURES = "elk owl ribbon_fox wisp manta moth lynx spirit_wolf guardian branchwalker serpent musk_ox ptarmigan cloud_whale snow_leopard stoat snowy_owl bear".split()
MODULE = {"snow_leopard": "leopard", "owl": "moonfeather"}     # beasts/snow_leopard.py is the standalone model in assets/creatures, not the game's; owl.py is both owls' workshop


def build(name, out):
    m = importlib.import_module("beasts." + MODULE.get(name, name))
    r = m.build()
    sk, S, C, speeds = r[:4]
    if type(S) is Sculpt:
        S.__class__ = Clean
    S.finish(seed=sum(map(ord, name)), **getattr(m, "FINISH", {}))
    d = os.path.join(out, "creatures")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, name + ".glb")
    h = m.SPEC.get("ao", m.SPEC["height"] * .22)
    ao = dict(ao=True, dist=h, rays=28, strength=.55, bias=.004, floor=.32)
    if sk is None:
        i = export.static(path, name, S, ao=ao)
    else:
        i = export.skinned(path, name, S, sk, C, trans=(), ao=ao)
        i["clips"] = {k: dict(duration=float(c["t"][-1]), loop=bool(c["loop"]), **({"speed": speeds[k]} if k in speeds else {})) for k, c in C.items()}
        i["reach"] = {k: round(c["reach"], 3) for k, c in C.items() if "reach" in c}
        i["bone_names"] = sk.names
    i.update(speeds=speeds, kind="creature", file="creatures/%s.glb" % name, height=m.SPEC["height"], face_axis=m.SPEC.get("face_axis", "+Z"))
    a = {b: round(float(sk.J[b][1]), 4) for b in sk.names if b in ("front_foot_l", "hind_foot_l", "foot_l")} if sk else {}
    if a:
        i["ankle"] = a if len(a) > 1 else list(a.values())[0]
    ch = {}
    for b in (sk.names if sk else ()):
        q, _, n = b.rpartition("_")
        if n.isdigit() and not b.startswith("wing"):
            ch.setdefault(q, []).append(b)
    if ch:
        i["chains"] = ch
    for k in ("seat", "notes", "face"):
        if k in m.SPEC:
            i[k] = m.SPEC[k]
    if sk is not None and "seat" in sk.J:
        i["seat"] = [round(float(x), 3) for x in sk.J["seat"]]
    return i
