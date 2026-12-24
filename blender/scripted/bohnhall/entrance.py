"""The open ground floor under the tower's west end: square columns, the planter with the wall that
closes the south bay, the half-dome lights and the letters on the band. Pure; `parts` as in
tower.py, the numbers are in entrance.json."""

import math

from facade import blocks
from facade.lines import Line

from .letters import word


def dome(line, a, z, radius, rows=4, sides=16):
    """A half-dome light on a wall: (its round skin, its flat back)."""

    def ring(k):
        t = math.pi / 2 * k / rows
        r, d = radius * math.cos(t), -radius * math.sin(t)
        turn = [2 * math.pi * i / sides for i in range(sides)]
        return [(*line.at(a + r * math.cos(v), d), z + r * math.sin(v)) for v in turn]

    rims, top = [ring(k) for k in range(rows)], (*line.at(a, -radius), z)
    skin = [
        [low[i - 1], low[i], high[i], high[i - 1]]
        for low, high in zip(rims, rims[1:], strict=False)
        for i in range(sides)
    ]
    skin += [[rims[-1][i - 1], rims[-1][i], top] for i in range(sides)]
    return skin, [rims[0][::-1]]


def run(q, name):
    """One of the planter's two runs. They meet on the corner's mitre, where neither has a rim."""
    n, top = q[name], q["z"][1]
    made = blocks.shell(n["ring"], *q["z"], None, n["inset"], top - q["soil"])
    return [("white", made["wall"]), ("soil", made["dark"])]


def parts(p):
    c = p["columns"]
    posts = [f for s, u in c["at"] for f in blocks.box(s, u, c["z"])]
    n, face, text = p["lamps"], p["west"], []
    line = Line((face["s"], face["u"]), -90)
    round_, back = [], []
    for u in n["u"]:
        skin, flat = dome(line, face["u"] - u, n["z"], n["radius"])
        round_, back = round_ + skin, back + flat
    north = Line((face["north"][0], face["north"][1]), 180)
    skin, flat = dome(north, face["north"][0] - n["north_s"], n["z"], n["radius"])
    for w in p["letters"]["words"]:
        a = face["u"] - w["u"][0], face["u"] - w["u"][1]
        text += word(line, a, p["letters"]["z"], p["letters"]["off"], w["text"], w["gap"])
    return [
        ("_columns", [("white", posts)], []),
        ("_corner_column_UNVERIFIED", [("white", blocks.box(*c["corner"], c["z"]))], []),
        ("_planter", run(p["planter"], "west"), []),
        ("_south_run_UNVERIFIED", run(p["planter"], "south"), []),
        ("_lights", [("round globe", round_ + skin), ("globe", back + flat)], []),
        ("_letters", [("letter", text)], []),
    ]
