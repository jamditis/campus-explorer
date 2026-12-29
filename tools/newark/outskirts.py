"""The city round downtown (far.py's plan) as faces: ground, main streets, parks and river in one
net, and plain bodies for the buildings, the taller ones with a dark band for each row of windows.
Colours and roofs are UNVERIFIED: they give a city of brick and concrete, no building its own."""

import math

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapes import faces_of

MATS = {
    "river": ("water", "far_river", "#3d4a49"),
    "road": ("", "far_road", "#55565a"),
    "green": ("grass", "far_green", "#5f7a43"),
    "town": ("", "far_town", "#7d786f"),
}
WALLS = ["#8a5f50", "#7d5548", "#93705a", "#a08a74", "#a39d90", "#8e8a82", "#b0a893", "#6f5a50"]
ROOFS = ["#6d6b68", "#58585a", "#7f7c76", "#4c4d50"]
BLEND, SINK = 160.0, 0.35


class Land:
    """Ground heights outside the plan: the elevation model, led over to the plan's at its edge."""

    def __init__(self, p, far):
        self.p, self.f = p, far
        self.x0, self.y0 = p.x0 - far["reach"], p.y0 - far["reach"]
        z, n = far["z"], far["nx"]
        low = min(v for v in z if v is not None)
        self.grid = [[z[j * n + i] if z[j * n + i] is not None else low for i in range(n)]
                     for j in range(far["ny"])]  # fmt: skip

    def dem(self, x, y):
        s, g = self.f["step"], self.grid
        u = min(max((x - self.x0) / s, 0), len(g[0]) - 1.001)
        v = min(max((y - self.y0) / s, 0), len(g) - 1.001)
        i, j = int(u), int(v)
        a, b = u - i, v - j
        low = g[j][i] * (1 - a) + g[j][i + 1] * a
        return low * (1 - b) + (g[j + 1][i] * (1 - a) + g[j + 1][i + 1] * a) * b

    def z(self, x, y):
        p = self.p
        cx, cy = min(max(x, p.x0), p.x1), min(max(y, p.y0), p.y1)
        w = max(0.0, 1 - math.hypot(x - cx, y - cy) / BLEND)
        return self.dem(x, y) + w * (p.z(cx, cy) - self.dem(cx, cy)) - SINK * w


def wanted(area, away):
    """A small house far off is under a pixel: it stays out."""
    return area > (45 if away < 450 else 110 if away < 900 else 260)


def build(m, p, far, lay):
    land, core = Land(p, far), box(p.x0, p.y0, p.x1, p.y1)
    reach, inner = far["reach"], core.buffer(-1.0, join_style="mitre")
    shapes = {"core": inner}
    for key in ("river", "road", "green"):
        shapes[key] = p.shape(key, far)
    old, m.cell = m.cell, 1500.0
    bounds = (p.x0 - reach, p.y0 - reach, p.x1 + reach, p.y1 + reach)
    disc = core.buffer(reach, quad_segs=6)
    shapes["out"] = box(*bounds).difference(disc)
    for face, name in faces_of(shapes, bounds, far["step"]):
        if name not in ("core", "out"):
            drop = 1.2 if name == "river" else 0.0
            lay(m, face, MATS[name or "town"], lambda x, y, d=drop: land.z(x, y) - d)
    rail = unary_union([LineString(r) for r in p.d["rails"]]).buffer(12)
    n = 0
    for i, (ring, tall) in enumerate(far["buildings"]):
        poly = Polygon(ring)
        c = poly.centroid
        if not wanted(poly.area, core.distance(Point(c))) or poly.intersects(rail):
            continue
        n += 1
        foot = min(land.z(*q) for q in ring) - 0.5
        top = land.z(c.x, c.y) + tall
        wall = ("", "wall_far", WALLS[(i * 7 + i // 5) % len(WALLS)])
        m.prism(ring, foot, top, wall, False, False)
        m.poly([(*q, top) for q in ring], ("", "roof_far", ROOFS[(i * 5 + i // 3) % len(ROOFS)]))
        if tall > 13:
            bands(m, ring, land.z(c.x, c.y), tall)
    m.cell = old
    return n


def bands(m, ring, z, tall):
    """The rows of windows of a tall far building: one dark strip for each floor and wall."""
    floors = round(tall / 3.6)
    for (ax, ay), (bx, by) in zip(ring, [*ring[1:], ring[0]], strict=True):
        d = math.hypot(bx - ax, by - ay)
        if d < 8:
            continue
        ux, uy = (bx - ax) / d, (by - ay) / d
        nx, ny = uy * 0.2, -ux * 0.2
        a, b = (ax + ux * 1.5 + nx, ay + uy * 1.5 + ny), (bx - ux * 1.5 + nx, by - uy * 1.5 + ny)
        for k in range(floors):
            low = z + tall * (k + 0.32) / floors
            high = low + tall * 0.38 / floors
            m.poly([(*a, low), (*b, low), (*b, high), (*a, high)], ("", "trim_far", "#4b5157"))
