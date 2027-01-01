"""A bench at the Six Corners beside Bloomfield Avenue, with a paper bag, a scarf and a cup. An
invention."""

import math

import looks
import sixcorners
import things

KEY = "bloomfield_avenue_bench"
TOP = 0.45  # of the kit's bench (tools/kit/kinds/furniture.py)


def room(p):
    at, look = sixcorners.BENCHES[4]
    z = p.top(*at)
    return things.bench(KEY, at, math.radians(look), z, z + TOP, draw, card)


def draw(q):
    things.bag(q.inner((-0.5, 0.04, 0), turn=10))
    things.cup(q.inner((-0.22, 0.05, 0)), looks.paint("#4f6b57"))
    things.scarf(q.inner((0.24, 0, 0), turn=-6), looks.paint("#5b6f86"), looks.paint("#d8c9a6"))


def card(q):
    return q.inner((-0.13, -0.15, 0.001), turn=10)
