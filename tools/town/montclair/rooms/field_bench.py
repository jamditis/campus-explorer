"""A bench above the football field with a football, a pair of gloves and a flask. An invention."""

import looks
import things

KEY = "montclair_field_bench"


def room(_):
    return things.steel_bench(KEY, -252.32, 202.62, 168, 118.61, draw, card)


def draw(q):
    ball = (looks.paint("#7a4526", "leather"), things.CUP, things.CUP)
    things.football(q.inner((0.36, 0.0, 0), turn=-14), *ball)
    things.flask(q.inner((0.1, 0.07, 0)), looks.paint("#566b5c", "metal"), things.CUP)
    things.gloves(q.inner((-0.45, 0.0, 0), turn=9), looks.paint("#4a5560"), things.LID)


def card(q):
    return q.inner((-0.14, -0.03, 0.001), turn=8)
