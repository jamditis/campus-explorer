"""The wall beside the front door of Cole Hall with a lunch box of sheet metal and an old bottle,
a rolled note in its neck. Bottle and note after a find of 2019, the rest an invention."""

import math

import looks
import things

KEY = "montclair_hall_step"


def room(_):
    at, look = (-118.53, -109.33), math.radians(-13.9)
    return things.bench(KEY, at, look, 133.13, 134.17, draw, card, half=(0.4, 0.25))


def draw(q):
    things.lunch_tin(q.inner((-0.2, 0.09, 0), turn=6), looks.paint("#4a5a50", "metal"), things.TIN)
    note, glass = looks.paint("#d9c99f"), looks.paint("#5c3a1a", "metal")
    things.old_bottle(q.inner((-0.07, -0.1, 0), turn=-12), glass, note)


def card(q):
    return q.inner((0.25, -0.03, 0.001), turn=-8)
