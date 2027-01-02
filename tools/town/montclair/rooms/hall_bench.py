"""A bench by the walk to University Hall with a small dog's sweater on it, and a water bowl and a
ball on the ground before it. An invention."""

import math

import looks
import things

KEY = "montclair_hall_bench"
GROUND, TOP = 139.605, 140.036  # of the walk under the bowl, and of the bench's seat
RED = looks.paint("#a33a3f")
STEEL = ("metal", "trim_bowl", "#b9bdc0")
WATER = ("glass", "trim_water", "#6f8d99")


def room(_):
    return things.bench(KEY, (-144.505, 210.158), math.radians(-97.8), GROUND, TOP, draw, card)


def draw(q):
    things.dog_sweater(q.inner((0.24, 0.01, 0), turn=-14), RED, looks.paint("#7c252c"))
    low = GROUND - TOP
    things.water_bowl(q.inner((0.6, -0.4, low)), STEEL, WATER)
    things.ball(
        q.inner((0.38, -0.47, low), turn=35), looks.paint("#c6d43c"), looks.paint("#eef0e6")
    )


def card(q):
    return q.inner((-0.08, -0.02, 0.001), turn=9)
