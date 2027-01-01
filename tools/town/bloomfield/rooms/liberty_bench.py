"""A bench before the Center for Technology on Liberty Street, with a lunch box and an apple. An
invention."""

import math

import looks
import techcenter
import things

KEY = "bloomfield_liberty_bench"
TOP = 0.45  # garden.bench


def room(p):
    at, n = techcenter.at(26.5, 37.6), techcenter.N
    return things.bench(KEY, at, math.atan2(n[1], n[0]), p.z(*at), p.z(*at) + TOP, draw, card)


def draw(q):
    things.lunchbox(q.inner((0.3, 0.02, 0), turn=7), looks.paint("#7fa3b0"), looks.paint("#e3e0d4"))
    things.apple(q.inner((0.08, 0.05, 0)), looks.paint("#a33a2c"))


def card(q):
    return q.inner((-0.09, -0.06, 0.001), turn=-9)
