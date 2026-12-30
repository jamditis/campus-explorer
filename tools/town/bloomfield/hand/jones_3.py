"""The Jones House of 1824 (the nomination's photograph p-017): the kit's house from its look
(looks/1_1.json), with the bars of its 6/6 windows and the iron rail that the kit leaves out so far
from the
route, and the tall cased entrance with its moulded head. UNVERIFIED: the measures of the entrance and of the rail."""  # noqa: E501

from pathlib import Path

import houses
import looks

ID = "s247_285"


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    h = houses.House(m, b, looks.home_mats(b, looks.table(Path(__file__).parent.parent)[ID]), p.z)
    h.build(2)
    if h.doorway:
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
    y = h.sign(h.head) * h.groups[0][0]
    x, low, trim = h.wall_line(h.parts[1], "w"), h.low + h.base, h.mats["trim"]

    def board(y0, half, out, z0, z1):
        m.box(h.xy(x - out / 2, y0), h.v, (half, out / 2), low + z0, low + z1, trim, bottom=True)

    with m.inferred():  # how large they are
        for side in (-1, 1):  # the pilasters with a foot and a cap
            board(y + side * 0.66, 0.13, 0.1, 0.0, 2.32)
            board(y + side * 0.66, 0.16, 0.14, 0.0, 0.2)
            board(y + side * 0.66, 0.16, 0.14, 2.2, 2.32)
        board(
            y, 0.8, 0.12, 2.32, 2.62
        )  # the frieze and the mouldings over it, each a little further out
        board(y, 0.86, 0.2, 2.62, 2.7)
        board(y, 0.94, 0.29, 2.7, 2.79)
        iron, side, deep = (
            h.mats["iron"],
            y - 0.93,
            1.27,
        )  # the rail on the open side of the landing
        for z0, z1 in ((0.08, 0.11), (0.86, 0.9)):
            m.box(
                h.xy(x - deep / 2, side),
                h.u,
                (deep / 2, 0.018),
                low + z0,
                low + z1,
                iron,
                bottom=True,
            )
        for k in range(9):
            r = 0.022 if k in (0, 8) else 0.01
            m.box(
                h.xy(x - 0.03 - (deep - 0.05) * k / 8, side),
                h.u,
                (r, r),
                low - 0.02,
                low + 0.88,
                iron,
            )
