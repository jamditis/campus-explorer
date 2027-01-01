"""The red bench before Seibert Hall, with a flask and a pair of mittens. An invention."""

import math

import looks
import seibertquad
import things

KEY = "bloomfield_seibert_bench"
TOP = 0.45  # garden.bench


def room(p):
    (x0, y0), (x1, y1) = seibertquad.WALL
    long = math.dist(*seibertquad.WALL)
    u = ((x1 - x0) / long, (y1 - y0) / long)
    s = max(seibertquad.SEATS)
    a = (x0 + u[0] * s - u[1] * 0.75, y0 + u[1] * s + u[0] * 0.75)
    at = (a[0] + u[0] * 0.9, a[1] + u[1] * 0.9)
    return things.bench(KEY, at, math.atan2(u[0], -u[1]), p.z(*a), p.z(*a) + TOP, draw, card)


def draw(q):
    things.flask(q.inner((-0.36, 0.06, 0)), looks.paint("#7f8688", "metal"), looks.paint("#3a3f42"))
    things.gloves(q.inner((0.1, 0.0, 0)), looks.paint("#6d7466"), looks.paint("#4b5147"))


def card(q):
    return q.inner((-0.17, -0.07, 0.001), turn=12)
