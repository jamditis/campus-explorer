"""The blue gabled house on Montgomery Street: the kit's house from its look (looks/2_-4.json).
Its front room is brick on its two short sides too, and the gable over it has short returns of the
eaves; the kit leaves both out where a low room stands before the gable (seen in the street, view
of 2018). UNVERIFIED: how far the returns run."""

from pathlib import Path

import houses
import looks
from shapely.geometry import Point

ID = "1504534505"


def build(m, p):
    b = next((q for q in p.d["buildings"] if q["id"] == ID), None)
    if not b:
        return
    known, road = looks.table(Path(__file__).parents[1])[ID], p.shape("road")
    b = looks.shaped(b, known)
    home = houses.House(m, b, looks.home_mats(b, known), p.z,
                        lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    with m.inferred(looks.guessed(b, known).__contains__):
        home.build(p.own.detail(Point(b["at"])))
    main, edge = home.main, houses.EDGE
    room = max((q for q in home.parts if q is not main), key=lambda q: q.y1)
    brick = home.paint(known["walls"]["front.1"])
    y0, y1, high = main.y1, room.y1, room.low - edge
    for s in "we":
        x = home.wall_line(room, s) + (0.02 if s == "e" else -0.02)
        ends = [(x, y0), (x, y1)] if s == "e" else [(x, y1), (x, y0)]
        (a, c), z = ends, home.base
        m.poly([home.pt(*a, z), home.pt(*c, z), home.pt(*c, high), home.pt(*a, high)], brick)
    y, z = home.wall_line(main, "n") + 0.17, home.low + main.low - edge
    for x in (main.x0 + 0.4, main.x1 - 0.4):
        m.box(home.xy(x, y), home.u, (0.4, 0.17), z, z + edge, home.mats["trim"], bottom=True)
    if home.doorway:
        p.homes.append((ID, *home.doorway))
    p.fronts += home.fronts
