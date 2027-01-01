"""A bench at the fountain of Venner Park, with a bottle and a flying disc. An invention."""

import math

import looks
import streetpark
import things

KEY = "bloomfield_park_bench"
TOP = 0.45  # of the kit's bench (tools/kit/kinds/furniture.py)


def room(p):
    a = streetpark.SEATS[2]
    at = streetpark.on(5.6, a)
    z = p.top(*at)
    return things.bench(KEY, at, math.radians(a + 180), z, z + TOP, draw, card)


def draw(q):
    things.disc(q.inner((0.33, 0, 0)), looks.paint("#d9733a"))
    things.bottle(q.inner((-0.28, 0.08, 0)), looks.paint("#5f8f8a"), looks.paint("#e2e0d8"))


def card(q):
    return q.inner((-0.04, -0.06, 0.001), turn=14)
