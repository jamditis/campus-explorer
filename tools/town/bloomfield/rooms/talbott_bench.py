"""The bench on the landing of Talbott Hall, with a folded knitted jacket. An invention."""

import math

import looks
import talbott
import things

KEY = "bloomfield_talbott_bench"
TOP = 0.45  # garden.bench


def room(p):
    f = talbott.talbott(None)
    at, back = f.at(-4.75, 16.4), f.N
    z = talbott.FLOOR
    return things.bench(KEY, at, math.atan2(-back[1], -back[0]), z, z + TOP, draw, card)


def draw(q):
    things.cardigan(q.inner((0.28, 0.0, 0), turn=6), looks.paint("#9a8a70"), looks.paint("#7d6d55"))


def card(q):
    return q.inner((-0.1, -0.05, 0.001), turn=-7)
