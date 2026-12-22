"""What exists and how to build it."""
import os
from . import players, others, gear, wildlife, clips, clearance, export

PEOPLE = {f.__name__: f for f in (players.scout, players.tracker, players.courier, players.ranger, others.mira, others.ivar, others.runa, others.soren, others.aksel, others.sentinel, others.warden)}
WEAPONS = {"launcher": gear.launcher, "longbow_rifle": gear.longbow_rifle}
ANIMALS = wildlife.ALL
ALL = list(PEOPLE) + ["wings"] + list(WEAPONS) + list(ANIMALS)


def _info(cl, speeds=None):
    return {k: dict(duration=float(c["t"][-1]), loop=bool(c["loop"]), **({"speed": speeds[k]} if speeds and k in speeds else {}), **c.get("note", {})) for k, c in cl.items()}


def build(name, out, only=None):
    sub = "wildlife" if name in ANIMALS else "characters"
    d = os.path.join(out, sub)
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, name + ".glb")
    seed = sum(map(ord, name))
    if name in PEOPLE:
        rig, S, st = PEOPLE[name]()
        S.finish(seed=seed)
        cl = clips.bake(rig, st, only)
        clearance.clear(rig, S, cl)
        clips.settle(rig, S, cl)
        if "more" in st:                      # the hostiles bring clips and loose parts of their own
            st["more"](rig, S, st, cl, only)
        info = export.skinned(path, name, S, rig, {k: dict(t=c["t"], rot=c["rot"], pos=dict({"hips": c["hips"]}, **c.get("pos", {})), scale=c.get("scale", {})) for k, c in cl.items()})
        info["clips"] = _info(cl, clips.GROUND_SPEED)
        info["report"] = {k: {a: round(float(b), 4) for a, b in c["rep"].items()} for k, c in cl.items()}
        info["kind"] = "person"
    elif name == "wings":
        sk, S, cl = gear.wings()
        S.finish(seed=seed)
        info = export.skinned(path, name, S, sk, cl, ao=dict(ao=False))
        info["clips"] = _info(cl)
        info["kind"] = "wings"
    elif name in WEAPONS:
        S, emp, sup = WEAPONS[name]()
        S.finish(seed=seed)
        info = export.static(path, name, S, emp)
        info["support_hand"] = list(sup)
        info["kind"] = "weapon"
    else:
        sk, S, cl, speeds = ANIMALS[name]()
        S.finish(seed=seed)
        info = export.skinned(path, name, S, sk, cl)
        info["clips"] = _info(cl, speeds)
        info["speeds"] = speeds
        info["ankle"] = {b: round(float(sk.J[b][1]), 4) for b in ("front_foot_l", "hind_foot_l", "foot_l") if b in sk.J}
        info["kind"] = "animal"
    info["file"] = "%s/%s.glb" % (sub, name)
    return info
