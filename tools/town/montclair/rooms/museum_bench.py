"""The bench before the baseball museum, across from the bronze catcher, with a catcher's mitt, a
baseball in it, and a cup. An invention."""

import math

import looks
import things

KEY = "montclair_museum_bench"


def room(_):
    at, look = (209.12, 913.93), math.radians(-35.3)
    return things.bench(KEY, at, look, 119.72, 120.175, draw, card, half=(0.92, 0.26))


def draw(q):
    o = q.inner((0.3, 0.02, 0), turn=-16)
    hide, worn = looks.paint("#7d4f2c", "leather"), looks.paint("#a26c3d", "leather")
    things.mitt(o, hide, worn, looks.paint("#d3ba88"))
    things.ball(o.inner((0.014, -0.012, 0.018)), things.CUP, looks.paint("#a8352f"), 0.0365)
    things.cup(q.inner((-0.5, 0.08, 0)))


def card(q):
    return q.inner((-0.14, -0.04, 0.001), turn=7)
