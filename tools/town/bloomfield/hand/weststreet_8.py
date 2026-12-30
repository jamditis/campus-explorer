"""Three gabled houses at the north end of West Street. The plan holds two of them as one building;
here each has its own outline and colours. The third is the kit's house as its look says it
(looks/3_-4.json), with the solar panels that the 2020 aerial shows on its south slope.

Places, heights, roofs' colours and the panels are from the 2023 scan and the 2020 aerial.
UNVERIFIED: the walls' colours, windows, doors and porches."""

from pathlib import Path

import houses
import looks
from shapely.geometry import Point

TWO, SOLAR = "s482_-509", "s485_-522"
IDS = {TWO, SOLAR}
SECOND = {"wall": ["siding", "#dcd3bb"], "roof": "#77766f", "door": "#2f4236",
          "porches": [{"kind": "enclosed", "at": 0.5, "wide": 5.6, "deep": 2.2, "roof": "shed",
                       "wall": ["siding", "#e6dfcb"]}]}  # fmt: skip
PARTS = [  # x runs south along the street, y east to it
    ([[1.0, 7.5, 4.5, 13.0, "ridge_y", 5.85, 0.9], [1.4, 7.1, 1.0, 4.5, "flat", 3.6, 0.0]], {}),
    ([[10.0, 16.0, 4.6, 13.0, "ridge_y", 5.76, 0.93],
      [10.0, 16.0, 1.4, 4.6, "flat", 5.96, 0.0]], SECOND),
]  # fmt: skip


def house(m, p, row, known, fine):
    road = p.shape("road")
    home = houses.House(m, row, looks.home_mats(row, known), p.z,
                        lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    with m.inferred(looks.guessed(row, known).__contains__):
        home.build(fine)
    return home


def panels(m, home):
    """Two rows of dark panels, a hand over the slope that looks south."""
    q, mat, edge = home.main, looks.paint("#1c222b"), looks.paint("#4a5058")
    x0, x1, y0, y1, n = q.x0 + 0.35, q.x1 - 0.25, (q.y0 + q.y1) / 2 + 0.25, q.y1 - 0.45, 6
    at = lambda x, y, up=0.12: home.pt(x, y, q.z(x, y) + up)  # noqa: E731
    m.poly([at(x0, y0, 0.1), at(x1, y0, 0.1), at(x1, y1, 0.1), at(x0, y1, 0.1)], edge)
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
        m.poly([at(*a, 0.0), at(*b, 0.0), at(*b, 0.1), at(*a, 0.1)], edge)
    dx, dy = (x1 - x0) / n, (y1 - y0) / 2
    for i in range(n):
        for j in range(2):
            a, b = x0 + dx * i + 0.03, x0 + dx * (i + 1) - 0.03
            c, d = y0 + dy * j + 0.03, y0 + dy * (j + 1) - 0.03
            m.poly([at(a, c), at(b, c), at(b, d), at(a, d)], mat)


def build(m, p):
    table = looks.table(Path(__file__).parents[1])
    for b in p.d["buildings"]:
        if b["id"] == SOLAR:
            fine = p.own.detail(Point(b["at"]))
            panels(m, house(m, p, b, table[SOLAR], fine))
        elif b["id"] == TWO:
            fine = p.own.detail(Point(b["at"]))
            for parts, more in PARTS:
                known = table[TWO] | more
                row = {k: b[k] for k in ("id", "low", "at", "turn", "use")} | {"parts": parts}
                house(m, p, looks.shaped(row, known, 1908), known, fine)
