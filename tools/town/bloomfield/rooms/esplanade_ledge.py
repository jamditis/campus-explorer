"""The stone rim of a planter on the Library Esplanade, with two closed books and a pair of reading
glasses. An invention."""

import math

import esplanade
import looks
import things

KEY = "bloomfield_esplanade_ledge"
TOP = 0.6  # esplanade.planter
RIM = 0.675  # from the planter's middle to the middle of its rim


def room(p):
    c, u = esplanade.PLANTERS[1], esplanade.U
    at, z = (c[0] + u[0] * RIM, c[1] + u[1] * RIM), p.z(*c)
    return things.bench(KEY, at, math.atan2(u[1], u[0]), z, z + TOP, draw, card, half=(0.8, 0.17))


def draw(q):
    things.closed_book(q.inner((0.24, 0.01, 0), turn=5), looks.paint("#5a3b3a"))
    o = q.inner((0.245, 0.0, 0.026), turn=-7)
    things.closed_book(o, looks.paint("#3c4a40"), (0.062, 0.092), 0.02)
    things.glasses(q.inner((0.03, 0.05, 0), turn=-12))


def card(q):
    return q.inner((-0.16, -0.03, 0.001), turn=-8)
