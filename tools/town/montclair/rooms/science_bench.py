"""A bench by the science halls with a slide rule and a notebook, open at a drawing of a great dish
in a valley. An invention."""

import looks
import things

KEY = "montclair_science_bench"


def room(_):
    return things.steel_bench(KEY, 41.85, -178.43, -168, 137.84, draw, card)


def draw(q):
    things.dish_sketch(q.inner((0.28, 0.02, 0), turn=-6), looks.paint("#3d4a5c"))
    things.pencil(q.inner((0.19, -0.05, 0.0092), turn=24), looks.paint("#d9a321"))
    things.slide_rule(q.inner((-0.4, 0.02, 0), turn=12))


def card(q):
    return q.inner((-0.1, -0.02, 0.001), turn=-5)
