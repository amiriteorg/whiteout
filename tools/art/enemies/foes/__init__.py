"""WHITEOUT enemies. Runs inside Blender's Python; reuses the character and creature tools next door."""
import os
import sys
_A = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
for _p in (_A, os.path.join(_A, "characters"), os.path.join(_A, "creatures")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
