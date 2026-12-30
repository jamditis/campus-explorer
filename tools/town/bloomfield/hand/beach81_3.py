"""The parsonage across Elm Street from the green's corner (the nomination's photograph p-013): the
kit's house
from its look (looks/1_1.json), and on its gable to Elm Street what the kit has no word for: the
broad painted
chimney that stands outside the wall from the ground, and the one hipped roof over the two square
bays beside
it; and round clipped bushes before the front, seen in the street in 2026. UNVERIFIED: their
measures and the number of the bushes."""

from pathlib import Path

import garden
import houses
import looks

ID = "s242_180"
MID, HALF, OUT, TOP = (
    4.0,
    0.72,
    0.55,
    9.5,
)  # the chimney: its middle on the gable, its size, its top
FROM, TO, DEEP, RISE = 0.45, 7.55, 0.88, 0.62  # the roof of the bays


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    h = houses.House(m, b, looks.home_mats(b, looks.table(Path(__file__).parent.parent)[ID]), p.z)
    h.build(2)
    if h.doorway:  # the walk to its door, as for the kit's houses
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
    y, low = h.wall_line(h.main, "n"), h.low
    brick = looks.material("brick", "#dedbd1")
    foot = min(h.ground(*h.xy(MID + d, y + OUT)) for d in (-HALF, HALF)) - 0.3
    with m.inferred():
        m.box(h.xy(MID, y + OUT / 2 - 0.05), h.u, (HALF, OUT / 2 + 0.05), foot, low + TOP, brick)
        m.box(
            h.xy(MID, y + OUT / 2 - 0.05),
            h.u,
            (HALF + 0.06, OUT / 2 + 0.11),
            low + TOP - 0.3,
            low + TOP - 0.12,
            brick,
            bottom=True,
        )
        z, o, k = h.base + h.storey(h.main) - 0.1, y + DEEP, DEEP
        m.box(
            h.xy((FROM + TO) / 2, y + DEEP / 2),
            h.u,
            ((TO - FROM) / 2, DEEP / 2),
            low + z - 0.02,
            low + z + 0.12,
            h.mats["trim"],
            bottom=True,
        )
        z += 0.12
        a, c, d, e = (FROM, o, z), (TO, o, z), (TO - k, y, z + RISE), (FROM + k, y, z + RISE)
        h.face([c, a, e, d], "roof")
        h.face([(FROM, o, z), (FROM, y, z), e], "roof")
        h.face([(TO, y, z), (TO, o, z), d], "roof")
        x = h.wall_line(h.main, "w") - 1.0
        lo, hi = h.wall_line(h.main, "s"), h.wall_line(h.main, "n")
        for k, share in enumerate((0.08, 0.22, 0.35, 0.65, 0.78, 0.92)):
            r = (0.6, 0.7, 0.55, 0.55, 0.7, 0.6)[k]
            c = h.xy(x, lo + (hi - lo) * share)
            garden.bush(m, c, h.ground(*c) - 0.05, r, r * 1.7)
