"""The arcade on the east front: five flat arches under a tiled lean-to, with its gutter, lanterns,
letters and benches. Pure; every number stands in arcade.json."""

from coleexterior.walllamps import lantern
from facade import blocks
from facade.lines import Line

from . import leanto
from .letters import line_of


def parts(plan):
    front, back = Line((0.0, plan["front"]), 0), Line((0.0, plan["back"]), 0)
    lamps, rods = lamp_parts(plan, front)
    roof, bars, rakes = leanto.roof(front, plan["s"], plan["over"], plan["roof"])
    wall = leanto.wall(front, plan["s"], plan["wall"], (True, True))
    floor = blocks.box(plan["s"], (plan["front"] - 0.02, plan["back"]), plan["floor"])
    return [
        ("_wall", [*wall, ("floor", floor)], []),
        ("_roof", roof, bars),
        ("_rake_tiles", rakes, []),
        ("_lanterns", lamps, rods),
        ("_letters", letters(plan, back), []),
        ("_benches", [("iron", benches(plan))], []),
        ("_fittings", fittings(plan, back), []),
    ]


def lamp_parts(plan, line):
    n, out, rods = plan["lanterns"], [], []
    for a in n["at"]:
        made, bars = lantern(line, a, n["z"], n)
        out += made
        rods += bars
    return out, rods


def letters(plan, line):
    n = plan["letters"]
    return [("letter", [f for text, a, b in n["words"]
                        for f in line_of(line, text, (a, b), n["z"], n["off"])])]  # fmt: skip


def benches(plan):
    """Benches of black slats on three frames each."""
    n, out = plan["benches"], []
    back, front, seat = n["u"], n["u"] - n["deep"], n["seat"]
    for s in n["s"]:
        for k in range(6):
            u = front + (k + 0.5) * n["deep"] / 6
            out += blocks.box(s, (u - 0.03, u + 0.03), (seat - 0.025, seat))
        for z in (seat + 0.1, seat + 0.2, n["top"] - 0.045):
            out += blocks.box(s, (back - 0.01, back + 0.015), (z - 0.035, z + 0.035))
        for v in (s[0] + 0.12, sum(s) / 2, s[1] - 0.12):
            x = v - 0.025, v + 0.025
            foot = plan["floor"][1] - 0.02
            out += blocks.box(x, (front + 0.03, front + 0.08), (foot, seat - 0.026))
            out += blocks.box(x, (back + 0.016, back + 0.066), (foot, n["top"]))
            out += blocks.box(x, (front + 0.081, back + 0.015), (seat - 0.075, seat - 0.026))
    return out


def fittings(plan, line):
    """Pipes of the gutter, round lights in the ceiling, the lamps over the doors, a fire alarm and
    a call box."""
    r, pipes = plan["roof"], []
    front = Line((0.0, plan["front"]), 0)
    for s, way in zip(plan["pipes"]["s"], (1, -1), strict=True):
        pipes += leanto.gutter_pipe(front, s, way, r, plan["pipes"])
    d, glass, white = plan["downlights"], [], []
    for s in plan["wall"]["arches"]["at"]:
        z, k = r["ceiling"], d["radius"]
        ring, shut = blocks.turned((s, d["u"]), [(k + 0.025, z - 0.02), (k + 0.025, z + 0.03)], 16)
        white += [*ring, *shut]
        ring, shut = blocks.turned((s, d["u"]), [(k, z - 0.036), (k, z + 0.02)], 16)
        glass += [*ring, *shut]
    lamp = []
    for s, z in plan["door_lamps"]:
        lamp += leanto.box_on(line, s, z, (0.16, 0.05), 0.09)
        glass += leanto.box_on(line, s, z - 0.075, (0.13, 0.02), 0.075)
    s, z, w = plan["alarm"]
    red = leanto.box_on(line, s, z, (w / 2, w / 2), 0.055)
    s, z, w = plan["call_box"]
    lamp += leanto.box_on(line, s, z, (w / 2, 0.06), 0.04)
    s, z, w = plan["white_box"]
    white += leanto.box_on(front, s, z, (w / 2, 0.06), 0.1)
    return [("gutter", pipes), ("opal", glass), ("trim", white), ("iron", lamp), ("red", red)]
