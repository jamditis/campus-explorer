"""The entrance tower: four white walls with the wide window high in each, the string course, the
stone base, the frieze under the eaves, and the stone arch of the entrance in the west. Pure."""

from facade import blocks
from facade.lowroof import square_pipe
from facade.mass import Mass

from . import entrance
from .common import EAST, NORTH, SOUTH, WEST, base, flat, window


def _walls(plan):
    w = plan["walls"]
    b = Mass(w["s"], w["u"], w["z"])
    middle = {WEST: sum(w["s"]) / 2, NORTH: sum(w["u"]) / 2}
    middle |= {EAST: middle[WEST], SOUTH: middle[NORTH]}
    for side, at in middle.items():
        window(b, side, at, plan["window"], plan["frame_of_window"])
    b.inlay(WEST, *entrance.inlay(plan["entrance"], w["s"][0]))
    return list(b.faces(top="deck").items())


def _bands(plan):
    w, e = plan["walls"], plan["entrance"]["arch"]
    (s0, s1), (u0, u1) = w["s"], w["u"]
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    out = [("wall", blocks.loop(ring, flat(b["out"], *b["z"]))) for b in plan["bands"]]
    north, south = plan["links"]  # where the links' walls meet the tower
    left, right = e["at"] - e["outer"] + 0.004, e["at"] + e["outer"] - 0.004
    out += base([(s0, north), (s0, u0), (left, u0)], plan["base"], w["z"][0] + 0.03)
    return out + base([(right, u0), (s1, u0), (s1, south)], plan["base"], w["z"][0] + 0.03)


def _spouts(plan):
    """A downspout on the north and on the south wall near the back: from the gutter, by a slanting
    neck to the wall and down to the link's roof."""
    n, (s0, s1), faces = plan["spouts"], plan["walls"]["s"], []
    for s, out in ((s0, -1), (s1, 1)):
        run = [(n["gutter"], n["z"][0]), (n["gutter"], n["z"][0] - 0.12), (n["off"], n["z"][1])]
        run.append((n["off"], n["z"][2]))
        faces += square_pipe([(s + out * o, n["u"], z) for o, z in run], n["wide"], (0, 1))
    return [("spout", faces)]


def parts(plan):
    return [
        ("_walls", _walls(plan) + _bands(plan), []),
        *entrance.parts(plan["entrance"]),
        ("_downspouts", _spouts(plan), []),
    ]
