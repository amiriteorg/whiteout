"""What the ancient wilds add to the layout: seals, the places creatures use, paths, memories and secrets. Heights come from the finished terrain."""
import math
import numpy as np
import placement as PL
from wo import world as W

R3 = lambda v: round(float(v), 3)
turn = lambda a: R3((a + math.pi) % (2 * math.pi) - math.pi)


def at(model, x, y, z, yaw=0.0):
    """A place in a building's own space, in the world."""
    q = PL.to_world(model, (x, y, z))
    return [R3(q[0]), R3(PL.STATIC[model][3] + y), R3(q[2]), turn(PL.STATIC[model][2] + yaw)]


def build(ground):
    return {
        "revision": 3,                                   # the third layout; "version" stays 2 until the loader accepts another number
        "seals": {"sanctuary": at("sanctuary", 0, .5, 4.0), "eyrie": at("eyrie", 0, .3, 6.2)},
        "guardian": at("sanctuary", 0, 0, 12.0),
        "nest": at("eyrie", 0, .3 + 3.10, -3.1),
    }
