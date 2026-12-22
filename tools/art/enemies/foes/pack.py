"""Writes a finished enemy: mesh, bones, clips and the notes for the manifest."""
import numpy as np
from chars import export


def pack(path, name, S, rig, C, seed, ao, height, notes, **finish):
    export.GEN = "WHITEOUT tools/art/enemies"
    S.finish(seed=seed, **finish)
    i = export.skinned(path, name, S, rig, C, ao=ao)
    i["clips"] = {k: dict(duration=float(c["t"][-1]), loop=bool(c["loop"]), **c.get("note", {})) for k, c in C.items()}
    ch = {}
    for b in rig.names:
        q, _, n = b.rpartition("_")
        if n.isdigit() and not b.startswith(("rag", "floe")):
            ch.setdefault(q, []).append(b)
    i.update(kind="enemy", height=height, chains=ch, notes=notes)
    return i
