"""A step before the gymnasium's side door, with a sports bag and a towel. An invention."""

import math

import gymnasium
import looks
import things

KEY = "bloomfield_gym_step"


def room(p):
    f = gymnasium.frame()
    e0, e1, _, n1 = gymnasium.LANDING
    low = p.z(*f.at((e0 + e1) / 2, n1 + 1.2))
    top = gymnasium.DOOR - 2 * (gymnasium.DOOR - low) / 4  # the second of its steps from above
    at = f.at((e0 + 3 * e1) / 4, n1 + 0.45)
    look = math.atan2(f.N[1], f.N[0])
    return things.bench(KEY, at, look, low, top, draw, card, stand=1.0, half=(0.9, 0.15))


def draw(q):
    things.holdall(q.inner((0.45, 0.03, 0)), looks.paint("#2f4f79"), looks.paint("#d9d6cc"))
    things.towel(q.inner((0.03, 0.02, 0)), looks.paint("#d8d2c0"), looks.paint("#8d4a3c"))


def card(q):
    return q.inner((-0.24, -0.02, 0.001), turn=-10)
