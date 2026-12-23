"""What exists and how to build it."""
import os
import numpy as np
from . import adopt, heroes, players, others, macabre, folk, newcomers, gear, arsenal, wildlife, clips, combat, feats, elder, wingsets, clearance, trail, export

PEOPLE = {f.__name__: f for f in (adopt.scout, heroes.tracker, heroes.courier, players.ranger, folk.mira, folk.ivar, folk.runa, folk.soren, folk.aksel, others.sentinel, macabre.warden, newcomers.orm, newcomers.edda, newcomers.tor)}
WEAPONS = {"launcher": gear.launcher, "longbow_rifle": gear.longbow_rifle}
ANIMALS = wildlife.ALL
ARMS = dict(arsenal.STATIC, **arsenal.SKINNED)
PROPS = ("chest", "d20")
ALL = list(PEOPLE) + list(wingsets.ALL) + list(WEAPONS) + list(ARMS) + list(PROPS) + list(ANIMALS)


def _info(cl, speeds=None, events=None, paths={}):
    return {k: dict(duration=float(c["t"][-1]), loop=bool(c["loop"]), **c.get("note", {}), **paths.get(k, {}), **({"speed": speeds[k]} if speeds and k in speeds else {}), **({"events": {a: round(b, 4) for a, b in events[k].items()}} if events and k in events else {}))
            for k, c in cl.items()}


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
        trail.twists(rig, cl)
        if not rig.d.get("rags"):             # strips of cloth part round a leg by themselves
            clearance.clear(rig, S, cl)
        trail.twists(rig, cl)
        clips.settle(rig, S, cl)
        trail.run(rig, cl)
        if "more" in st:                      # the hostiles bring clips and loose parts of their own
            st["more"](rig, S, st, cl, only)
        info = export.skinned(path, name, S, rig, {k: dict(t=c["t"], rot=c["rot"], pos=dict({"hips": c["hips"]}, **c.get("pos", {})), scale=c.get("scale", {})) for k, c in cl.items()}, thin=trail.posed(rig.d.get("trails", ())))
        info["clips"] = _info(cl, clips.GROUND_SPEED, dict(combat.EVENTS, **feats.EVENTS, **elder.EVENTS), feats.PATHS)
        info["report"] = {k: {a: round(float(b), 4) for a, b in c["rep"].items()} for k, c in cl.items()}
        info["kind"] = "person"
    elif name in wingsets.ALL:
        sk, S, cl = wingsets.ALL[name]()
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
    elif name in arsenal.STATIC:
        S, emp = arsenal.STATIC[name]()
        S.finish(seed=seed)
        info = export.static(path, name, S, emp)
        info["kind"] = "weapon"
        info["nodes"] = {n: [round(float(v), 4) for v in p] for n, p in emp}
    elif name in arsenal.SKINNED:
        sk, S, cl, emp = arsenal.SKINNED[name]()
        S.finish(seed=seed)
        info = export.skinned(path, name, S, sk, cl, ao=dict(ao=True, dist=.12, rays=28, strength=.6, bias=.003, floor=.35), empties=emp)
        info["clips"] = _info(cl)
        info["kind"] = "weapon"
        info["nodes"] = {n: [round(float(v), 4) for v in p] for n, _, p in emp}
    elif name == "chest":
        S, parts, emp = arsenal.chest()
        S.finish(seed=seed)
        out_ = []
        for nm, pivot, T, shift in parts:
            T.v = [v + np.array(shift, float) for v in T.v]
            out_.append((nm, pivot, T.finish(seed=seed + 1)))
        info = export.static(path, name, S, emp, parts=out_)
        info["kind"] = "prop"
        info["nodes"] = {n: [round(float(v), 4) for v in p] for n, p, _ in out_}
    elif name == "d20":
        S, faces = arsenal.d20()
        S.finish(seed=seed, var=0, top=0)
        info = export.static(path, name, S, (), ao=dict(ao=True, dist=.006, rays=20, strength=.5, bias=.0003, floor=.4))
        info["kind"] = "prop"
        info["faces"] = faces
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
