"""Export the four standalone GLBs. Blender -b --python-exit-code 1 -P tools/art/collection/build.py -- kira eli boden silva"""

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(HERE.parent / "characters")]
sys.dont_write_bytecode = True
import people
from chars import clips, export


def build(name):
    rig, s, style = people.model(name)
    print(name, "sculpted", flush=True)
    s.finish(seed=sum(map(ord, name)), var=0.043)
    motions = people.animate(name, rig, s, style)
    print(name, "motion baked", flush=True)
    folder = ROOT / "assets" / "people"
    folder.mkdir(exist_ok=True, parents=True)
    file = folder / (name + ".glb")
    data = export.skinned(str(file), name, s, rig, motions)
    data.update(
        file=file.name,
        sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
        bytes=file.stat().st_size,
        id=name,
        source="tools/art/collection/people.py",
        kind="people",
        creator="WHITEOUT art with Codex",
        licence="project-owned original work",
        attribution=(
            "WHITEOUT player sculpts, garments and rig. Owner-supplied four-player turnaround "
            "091B9B0C-763F-4640-A5BD-2C5C38868448 for visual direction."
            + (" Portrait proportions informed by the expedition cast sheet." if name == "kira" else "")
        ),
        units="metres",
        face_axis="+Z",
        import_fps=60,
        speeds={key: speed for key, speed in clips.GROUND_SPEED.items() if key in motions},
        clips={key: {"duration": float(c["t"][-1]), "loop": bool(c["loop"])} for key, c in motions.items()},
    )
    file.with_suffix(".json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    print(name, data["triangles"], data["bones"], len(motions), flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    for name in args or people.CAST:
        build(name)
