"""The seat of a bus shelter on Broad Street, with a school bag, a notebook and a pencil. An
invention."""

import math

import looks
import things

KEY = "bloomfield_broad_shelter"
SHELTER, TURN = (15.29, -69.45), 3.061  # as props.py puts it beside the curb
SEAT, TOP = -0.42, 0.47  # of the kit's shelter (tools/kit/kinds/furniture.py)


def room(p):
    c, s = math.cos(TURN), math.sin(TURN)
    at, z = (SHELTER[0] + SEAT * c, SHELTER[1] + SEAT * s), p.top(*SHELTER)
    return things.bench(KEY, at, TURN, z, z + TOP, draw, card, half=(1.3, 0.18))


def draw(q):
    things.pack(q.inner((0.5, 0.05, 0), turn=-8), looks.paint("#3d5a45"), looks.paint("#22302a"))
    things.notebook(q.inner((0.06, 0.03, 0), turn=9), looks.paint("#b5533c"))
    things.pencil(q.inner((0.07, 0.03, 0.013), turn=38), looks.paint("#d8a62f"))


def card(q):
    return q.inner((-0.14, -0.05, 0.001), turn=-11)
