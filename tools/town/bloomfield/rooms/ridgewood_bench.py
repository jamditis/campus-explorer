"""The wooden bench before the house of Glen Ridge station, with a magazine and headphones. An
invention."""

import math

import glenridge
import looks
import things

KEY = "bloomfield_ridgewood_bench"
TOP = 0.46  # glenridge.bench


def room(p):
    f, h = glenridge.frame(), glenridge.askew()
    at = h.xy(5.3, 6.75 + 0.24)
    z = glenridge.floors(f, p)(-10, 0) + glenridge.STEP
    look = math.atan2(h.b[1], h.b[0])
    return things.bench(KEY, at, look, z, z + TOP, draw, card, half=(0.9, 0.24))


def draw(q):
    things.magazine(
        q.inner((-0.3, 0.01, 0), turn=-7), looks.paint("#35707a"), looks.paint("#d2b25a")
    )
    things.headphones(
        q.inner((0.28, -0.03, 0), turn=20), looks.paint("#2c2d2f"), looks.paint("#55575a")
    )


def card(q):
    return q.inner((-0.03, -0.08, 0.001), turn=9)
