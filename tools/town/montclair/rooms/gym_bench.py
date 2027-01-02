"""A bench by the gym with a basketball on a folded towel and a bottle of water. An invention."""

import looks
import things

KEY = "montclair_gym_bench"


def room(_):
    return things.steel_bench(KEY, -230.09, 165.82, 166, 122.08, draw, card)


def draw(q):
    o = q.inner((0.34, 0.03, 0), turn=4)
    things.towel(o, looks.paint("#e4dfd2"), looks.paint("#8f2f35"))
    things.basketball(o.inner((0.0, 0.0, 0.04)), looks.paint("#b5622d"), things.LID)
    things.bottle(q.inner((-0.42, 0.06, 0)), looks.paint("#6f93a8"), things.LID)


def card(q):
    return q.inner((-0.08, -0.03, 0.001), turn=-7)
