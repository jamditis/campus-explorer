"""A row of the amphitheater beside the aisle, with a cushion, the script of a play and opera
glasses. An invention."""

import math

import looks
import things

KEY = "montclair_amphitheater_row"


def room(_):
    at, look = (-170.6, 18.45), math.radians(-76.5)
    return things.bench(KEY, at, look, 135.86, 136.29, draw, card, half=(0.9, 0.28))


def draw(q):
    things.cushion(q.inner((-0.36, 0.0, 0), turn=5), looks.paint("#7d2f3b"), looks.paint("#c9a86a"))
    things.script(q.inner((0.02, 0.03, 0), turn=-7), looks.paint("#c8b28a"))
    things.opera_glasses(
        q.inner((0.045, -0.055, 0.0125), turn=24),
        looks.paint("#26262a"),
        looks.paint("#b08d45", "metal"),
    )


def card(q):
    return q.inner((0.27, -0.04, 0.001), turn=10)
