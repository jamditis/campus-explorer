"""Red Hawk Deck's top level: the roof and the last ramp, which comes up in the open between two
walls, the cross wall over its foot and the metal caps on the parapets.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

from itertools import pairwise

from facade import blocks, plates
from facade.lines import Line

from . import rooftop, structure


def every(made):
    """The faces of a plate in one list."""
    return [ring for faces in made.values() for ring in faces]


def deck(d):
    """The roof with the last ramp: [(material key, faces), ...]."""
    n = len(d["levels"]) - 1
    made = [structure.decks(d, n), structure.ramp(d, n)]
    return [
        ("painted", [ring for m in made for ring in m["face"]]),
        ("slab", [ring for m in made for ring in m["rim"]]),
        ("tee", [ring for m in made for ring in m["back"]]),
    ]


def coated(made, side, row, count):
    """A wall's faces as {"ramp_wall": faces, "coat": faces}: on its face or its back the deck's
    coating is turned up, there the lines of its strips leave the piece `row` of `count`."""
    out = {"ramp_wall": [*made["rim"], *made["back" if side == "face" else "face"]], "coat": []}
    for k, ring in enumerate(made[side]):
        out["coat" if k % count == row else "ramp_wall"].append(ring)
    return out


def wall_top(d, plan, side):
    """The part of a ramp wall over the openings of the last storey. A fine joint runs along it at
    the height of the deck; up to there the coating is turned up on the side of the flat bays."""
    u0, u1 = d["ramp_walls"][side]
    top, foot = len(d["levels"]) - 1, d["levels"][-1] - d["ramp_walls"]["opening"]["head"]
    j, tops, line = plan["joint"], plan["wall_tops"][side], Line((0.0, u0), 0)
    s0, s1 = d["ramp_walls"]["s"]

    def place(a, z, k):
        return (*line.at(a, k * (u1 - u0)), z)

    def deck_at(s):
        return structure.surface(d, top, s, u0 if side == "south" else u1) - 0.06

    cuts = [s0, *(s for s, _ in d["valley"] if s0 < s < s1), s1]
    low = [
        (
            p,
            q,
            [[(foot, foot), (deck_at(p), deck_at(q)), (j["coat"],) * 2, (j["z"] - j["half"],) * 2]],
        )
        for p, q in pairwise(cuts)
    ]
    made = coated(plates.plate(low, place), "face" if side == "south" else "back", 1, 3)
    core = (s0 + j["deep"], s1 - j["deep"]), (u0 + j["deep"], u1 - j["deep"])
    made["ramp_wall"] += blocks.box(*core, (j["z"] - 0.1, j["z"] + 0.1))
    start = (j["z"] + j["half"],) * 2
    high = [(p[0], q[0], [[start, (p[1], q[1])]]) for p, q in pairwise(tops)]
    made["ramp_wall"] += every(plates.plate(high, place))
    return made


def cross_wall(d, plan):
    """The wall over the ramp's foot, where the roof ends."""
    c, line = plan["cross_wall"], Line((plan["cross_wall"]["s"][1], 0.0), 90)
    (s0, s1), (u0, u1), (z0, z1) = c["s"], c["u"], c["z"]
    deck_at = structure.surface(d, len(d["levels"]) - 1, s1, (u0 + u1) / 2) - 0.06
    strips = [(u0, u1, [[(z,) * 2 for z in (z0, deck_at, c["coat"], z1)]])]
    made = plates.plate(strips, lambda a, z, k: (*line.at(a, k * (s1 - s0)), z))
    return coated(made, "face", 1, 3)


def caps(plan):
    """The metal sheets on the parapets: they fall a little to the inside and hang over the outer
    edge."""
    c = plan["caps"]
    return [ring for run in c["runs"] for ring in blocks.strip(run, c["profile"])]


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    d = structure.read()
    walls = [wall_top(d, plan, side) for side in ("south", "north")] + [cross_wall(d, plan)]
    return [
        ("_deck", deck(d), []),
        ("_ramp_walls", [(key, faces) for wall in walls for key, faces in wall.items()], []),
        ("_caps", [("cap", caps(plan))], []),
        *rooftop.parts(d, plan["wall_tops"]),
    ]
