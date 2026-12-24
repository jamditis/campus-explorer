"""The dining wing: three bays of big dark windows in two rows, the recess with the door, and the
two white walls that hold the sunken bed before the lower row. Pure; `parts` as in tower.py, the
numbers are in dining.json."""

from facade import blocks, masonry

from . import walls


def parts(p):
    n = p["wing_walls"]
    wings = [f for u in n["u"] for f in blocks.box(n["s"], u, n["z"])]
    c = p["cross_wall"]
    wings += blocks.box(c["s"], c["u"], c["z"])
    q, grey = p["roof_unit"], []
    x, y, z = q["screen"]["s"], q["screen"]["u"], q["screen"]["z"]
    e = 0.05  # the sheet; its ribs stand as far out again
    ring = [(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])]
    fence = blocks.loop(ring, [(-e, z[0]), (0.0, z[0]), (0.0, z[1]), (-e, z[1])])
    for b in q["boxes"]:
        grey += blocks.box(b["s"], b["u"], b["z"])
    count = {
        0: round((x[1] - x[0]) / q["screen"]["rib"]),
        1: round((y[1] - y[0]) / q["screen"]["rib"]),
    }
    for k in range(4):
        line, long = blocks.side(ring, k)
        n = count[k % 2]
        for i in range(n):
            a = long * (i + 0.5) / n
            grey += masonry.block(
                line, (a - 0.06, a + 0.06), (-0.04, 0.02), (z[0] + 0.05, z[1] - 0.08)
            )
    skin, ends = blocks.turned(q["vent"]["at"], q["vent"]["profile"], 12)
    fan, posts = q["fans"], q["posts"]
    round_, dark = [], []
    for at in fan["at"]:
        side, flat = blocks.turned(at, [(fan["radius"], v) for v in fan["z"]], 16)
        round_, dark = round_ + side, dark + flat
    legs = [
        ("unit", posts["radius"], (s, u, posts["z"][0]), (s, u, posts["z"][1]))
        for s in posts["s"]
        for u in posts["u"]
    ]
    return [
        *walls.shells(p),
        ("_wing_walls", [("white", wings)], []),
        (
            "_roof_unit",
            [
                ("unit", fence + grey),
                ("round steel", skin),
                ("steel", ends),
                ("round black", round_),
                ("black", dark),
            ],
            legs,
        ),
    ]
