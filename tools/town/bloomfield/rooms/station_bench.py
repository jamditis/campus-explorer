"""A bench on the west platform with a newspaper, a cup and an umbrella. An invention."""

import looks
import station
import things

KEY = "bloomfield_station_bench"
AT, LOOK = (-231.64, -409.78), 0.276  # of station.seats
TOP = 0.45  # of the kit's bench (tools/kit/kinds/furniture.py)


def room(p):
    return things.bench(KEY, AT, LOOK, station.FLOOR, station.FLOOR + TOP, draw, card)


def draw(q):
    things.newspaper(q.inner((-0.22, -0.02, 0), turn=9))
    things.cup(q.inner((0.02, 0.06, 0)))
    things.umbrella(q.inner((0.42, 0.06, 0), turn=-4), looks.paint("#2c3a4c"))


def card(q):
    return q.inner((-0.035, -0.17, 0.001), turn=13)
