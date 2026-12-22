"""WHITEOUT people, wildlife, wings and weapons. Runs inside Blender's Python (numpy, mathutils)."""
import os
import sys
ART = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ART not in sys.path:
    sys.path.insert(0, ART)   # for the shared `wo` library
