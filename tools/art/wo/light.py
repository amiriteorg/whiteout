"""One sun for the whole game: used by the backdrop bake and written into the materials."""
import math
import numpy as np
AZIMUTH_LEFT_OF_NORTH = 62.0   # degrees; the sun stands low in the west-north-west
ELEVATION = 24.0


def to_sun(az=AZIMUTH_LEFT_OF_NORTH, el=ELEVATION):
    a, e = math.radians(az), math.radians(el)
    return np.array([-math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)])
