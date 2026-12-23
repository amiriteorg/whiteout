"""Builds one animal to a scratch file, for looking at and for measuring, without touching the game's folders.
  Blender -b --python-exit-code 1 -P tools/art/creatures/try.py -- NAME OUT.glb"""
import importlib
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import beasts  # noqa: E402,F401
from chars import export  # noqa: E402
import soften  # noqa: E402

name, out = sys.argv[sys.argv.index("--") + 1:][:2]
module, _, fn = name.partition(":")
sk, S, C, speeds = getattr(importlib.import_module("beasts." + module), fn or "build")()[:4]
S.finish()
i = export.skinned(out, name, S, sk, C)
soften.soften(out)
print("TRY %s: %s, %d bytes" % (name, {k: i[k] for k in ("triangles", "bones")}, os.path.getsize(out)))
