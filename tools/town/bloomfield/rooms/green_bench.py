"""A bench of the Green beside the walk, with a cup, an open book and a hat. An invention."""

import math

import looks
import things
import towngreen

KEY = "bloomfield_green_bench"
NEAR = (39.25, 27.05)
TOP = 0.46  # of its slats over the ground (esplanade.bench)


def room(p):
    at, u = min(
        (towngreen.seat(*b) for b in towngreen.BENCHES), key=lambda s: math.dist(s[0], NEAR)
    )
    z = p.z(*at)
    return things.bench(KEY, at, math.atan2(-u[0], u[1]), z, z + TOP, draw, card)


def draw(q):
    things.cup(q.inner((-0.3, 0.02, 0)))
    things.book(q.inner((-0.02, 0.0, 0), turn=12), looks.paint("#35506b"))
    things.hat(q.inner((0.45, -0.02, 0), turn=30), looks.paint("#8c3b33"), looks.paint("#d9d0bd"))


def card(q):
    return q.inner((-0.215, -0.1, 0.001), turn=-14)
