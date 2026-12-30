"""Two joined houses whose flat roofs have not the same colour (aerial of 2020): the kit's houses
from their
look (looks/-4_-4.json), which has one colour for all roofs."""

from pathlib import Path

import houses
import looks
from shapely.geometry import Polygon

IDS = {"s-549_-553": {1: "#d9d9d2"}}  # the place of a roof in the look's `parts` -> its colour


def build(m, p):
    table = looks.table(Path(__file__).parent.parent)
    for b in (q for q in p.d["buildings"] if q["id"] in IDS):
        h = houses.House(m, b, looks.home_mats(b, table[b["id"]]), p.z)
        usual, plain = h.mats, h.roof
        own = {id(h.parts[k]): c for k, c in IDS[b["id"]].items()}

        def roof(part, h=h, usual=usual, plain=plain, own=own):
            c = own.get(id(part))
            h.mats = usual | ({"roof": (usual["roof"][0], "roof_" + c[1:], c)} if c else {})
            plain(part)
            h.mats = usual

        h.roof = roof
        h.build(p.own.detail(Polygon(b["body"][0][0])))
        if h.doorway:  # the walk to its door, as for the kit's houses
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
