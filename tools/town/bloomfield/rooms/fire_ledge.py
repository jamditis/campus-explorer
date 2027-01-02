"""The stone edge under the statue at the south side of the fire headquarters, with a cap and a
bunch of keys. An invention."""

import math

import civic
import looks
import things

KEY = "bloomfield_fire_ledge"
TOP = 0.85  # civic.fire_garden


def room(p):
    f = civic.fire_site(None)
    c, back = f.at(10.2, -1.6), f.v
    at, z = (c[0] - back[0] * 0.3, c[1] - back[1] * 0.3), p.z(*c)
    look = math.atan2(-back[1], -back[0])
    return things.bench(KEY, at, look, z, z + TOP, draw, card, half=(0.47, 0.17))


def draw(q):
    things.cap(q.inner((0.27, 0.0, 0), turn=-25), looks.paint("#4a5a70"), looks.paint("#333f50"))
    things.keys(q.inner((0.06, -0.08, 0)))


def card(q):
    return q.inner((-0.2, -0.05, 0.001), turn=10)
