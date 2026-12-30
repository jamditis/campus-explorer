"""The wedge-shaped building of two floors at the east edge, of which the plan has only a sliver 5 m
wide: offices with a dwelling, 1946, by the parcel records.

Outline: the edges of the white roof on the aerial of 2020 and in the scan of 2023; heights: the
scan. UNVERIFIED: the walls, their colour, every window and door (no photograph shows it)."""

import copy
from pathlib import Path

import build as town
import looks
from shapely.geometry import Polygon

ID = "s559_33"
LOW, TOP = 39.45, 46.4
RING = [(557.0, 32.4), (562.5, 27.3), (566.0, 26.3), (581.8, 23.0), (583.2, 24.2), (582.8, 27.8),
        (564.2, 41.6)]  # fmt: skip


def footprint():
    return Polygon(RING)


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    b = {k: v for k, v in b.items() if k not in ("parts", "dormers", "chimneys")}
    b |= {"low": LOW, "body": [[[list(q) for q in RING], TOP]]}
    known = looks.table(Path(__file__).parent.parent)[ID]
    flat = copy.copy(p)  # the lot is level, the plan's net sinks towards the freeway
    flat.z = lambda x, y: min(p.z(x, y), LOW)
    town.block(m, flat, b, known, looks.of(b, known), [], p.shape("road"), 1)
