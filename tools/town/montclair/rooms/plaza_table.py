"""A cafe table on the plaza with a newspaper at its puzzle, a pencil and a cup. An invention."""

import looks
import things

KEY = "montclair_plaza_table"


def room(_):
    return things.bench(KEY, (-179.55, -79.9), 0, 130.16, 130.901, draw, card, half=(0.55, 0.55))


def draw(q):
    q = q.inner((0, 0, 0), turn=-6)
    things.crossword(q.inner((0.1, 0.0, 0), turn=-9))
    things.pencil(q.inner((0.16, -0.01, 0.0146), turn=62), looks.paint("#d9a321"))
    things.cup(q.inner((-0.19, 0.2, 0)), looks.paint("#4f6b57"))


def card(q):
    return q.inner((-0.17, -0.08, 0.001), turn=12)
