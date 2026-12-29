"""Newark Broad Street Station's own frame, levels and materials, and the parts that the building
and the platforms share: posts, roofs, rails. Its frame: u along the front (15.9 degrees south of
east), v towards the tracks, z up (NAVD88). Measured in the USGS survey of 2023; see station.py."""

import math

import looks
from facade import Wall
from shapely.geometry import Polygon
from shapes import cdt

TURN, ORIGIN = math.radians(-15.9), (-96.4, 592.7)
CENTRE = (-125.0, 612.0)
OWN = {"259633906", "1554887226"}
ROUTE = [(-190, 640), (-80, 607), (-62, 598), (-45, 590), (-15, 590), (20, 480), (50, 330),
         (80, 200), (105, 60), (125, -40), (95, -130), (60, -240), (0, -380), (-60, -520),
         (0, -480), (60, -380), (140, -320), (210, -240), (160, -120), (125, -40)]  # fmt: skip
# the platforms' level along u; the ballast is 1.55 m under it
LEVEL = [(-260, 21.3), (-240, 21.15), (-200, 20.8), (-160, 20.2), (-120, 19.75), (-80, 19.45),
         (-50, 19.2), (0, 19.15), (50, 18.95)]  # fmt: skip
EDGE = 19.7  # of the platform before the building: 1.7 m from the middle of the track
SOUTH = [(-255, 15.1), (9.9, 15.1), (9.9, EDGE), (-255, EDGE)]
ISLAND = [(-163, 26.9), (-115, 26.7), (-60, 27.1), (-20, 27.3), (31.5, 29.6), (48, 31.0),
          (48, 35.0), (31.7, 34.5), (-20, 34.2), (-72, 33.8), (-115, 32.6), (-130, 29.6),
          (-163, 29.6)]  # fmt: skip
STAIR = (10.0, 28.6, 15.3, 17.7)  # u from its top to its foot, v from side to side
GANTRIES = [
    (-237, 14.6, 33.4),
    (-158, 14.6, 40.6),
    (-74.4, 14.6, 41.0),
    (13.0, 18.6, 41.2),
    (64.5, 23.0, 41.8),
]
RED = ("metal", "trim_steel_red", "#7a4034")
DARK = ("metal", "trim_dark", "#2c2f31")
SHINGLE = ("rooftile", "station_shingle", "#3b4043")
CONCRETE = ("plaster", "wall_smooth_concrete", "#9d988d")
CEILING = ("plaster", "wall_canopy_ceiling", "#d8d1bd")  # paint under the roofs, UNVERIFIED
STONE = ("square_block", "wall_limestone_c2b494", "#c9bda2")
DECK = ("concrete", "platform_deck", "#918d86")
STRIP = ("", "platform_edge", "#d2a92c")
SIGN = ("metal", "trim_sign_blue", "#1f3a63")
LAMP = ("glass", "lamp_canopy", "#f3eedf")
INK = ("", "clock_ink", "#26282a")
WHITE = ("", "sign_letters", "#efefea")
BRICK = looks.mats("brick", "#8f4a38", "#c9bda2", "#7a4034", "#5a2f28", ("limestone", "#c9bda2"))
LIME = BRICK | {"wall": STONE}
BELFRY = LIME | {
    "glass": ("metal", "trim_belfry", "#25282a"),
    "wall": ("concrete", "trim_c9bda2", "#c9bda2"),
}


def xy(u, v):
    c, s = math.cos(TURN), math.sin(TURN)
    return ORIGIN[0] + u * c - v * s, ORIGIN[1] + u * s + v * c


def lerp(table, t):
    for (a, za), (b, zb) in zip(table, table[1:], strict=False):
        if t <= b:
            return za + (zb - za) * max(0.0, (t - a) / (b - a))
    return table[-1][1]


def level(u):
    return lerp(LEVEL, u)


def ring(pts):
    return Polygon([xy(*q) for q in pts])


class Kit:
    """The mesh in the station's frame."""

    def __init__(self, m):
        self.m = m

    def face(self, mat, *pts):
        self.m.poly([(*xy(u, v), z) for u, v, z in pts], mat)

    def wall(self, u0, v0, u1, v1, mats=BRICK):
        """The wall from (u0, v0) to (u1, v1), its outside on the right."""
        return Wall(self.m, xy(u0, v0), xy(u1, v1), mats)

    def box(self, u0, u1, v0, v1, z0, z1, mat, bottom=False, top=True):
        c, a = xy((u0 + u1) / 2, (v0 + v1) / 2), (math.cos(TURN), math.sin(TURN))
        self.m.box(c, a, ((u1 - u0) / 2, (v1 - v0) / 2), z0, z1, mat, bottom, top)

    def sheet(self, mat, poly, z, down=False):
        """A plan polygon laid on the plane or profile z(u, v)."""
        for g in getattr(poly, "geoms", [poly]):
            for t in cdt(g) if g.geom_type == "Polygon" else []:
                self.face(mat, *((u, v, z(u, v)) for u, v in (reversed(t) if down else t)))

    def bar(self, a, b, half, mat):
        """A straight bar between two points (u, v, z), square, `half` thick to each side."""
        d = [b[i] - a[i] for i in range(3)]
        n = math.sqrt(sum(q * q for q in d)) or 1.0
        d = [q / n for q in d]
        flat = math.hypot(d[0], d[1])
        s = (-d[1] / flat, d[0] / flat, 0.0) if flat > 1e-6 else (1.0, 0.0, 0.0)
        t = (d[1] * s[2] - d[2] * s[1], d[2] * s[0] - d[0] * s[2], d[0] * s[1] - d[1] * s[0])
        ring4 = [[p[i] + half * (s[i] * j + t[i] * k) for i in range(3)]
                 for p in (a, b) for j, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))]  # fmt: skip
        for i in range(4):
            j = (i + 1) % 4
            self.face(mat, ring4[i], ring4[j], ring4[4 + j], ring4[4 + i])


def post(k, p, u, v, top, foot=None, half=0.075):
    z = p.z(*xy(u, v)) if foot is None else foot
    with k.m.inferred():  # how far one stands from the next
        k.box(u - half, u + half, v - half, v + half, z, top, RED, top=False)
        k.box(u - 0.16, u + 0.16, v - 0.16, v + 0.16, z, z + 0.35, RED)


def gable(k, path, mat=SHINGLE):
    """A shallow gable roof along a line of (u, v, half width, z at the eaves, z at the ridge)."""
    side = []
    for i, (u, v, h, _, _) in enumerate(path):
        a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
        d = math.dist(a[:2], b[:2])
        n = (-(b[1] - a[1]) / d, (b[0] - a[0]) / d)
        side.append(((u - n[0] * h, v - n[1] * h), (u + n[0] * h, v + n[1] * h)))
    t = 0.24
    for i in range(len(path) - 1):
        (r0, l0), (r1, l1) = side[i], side[i + 1]
        c0, c1, e0, e1, t0, t1 = (
            path[i][:2],
            path[i + 1][:2],
            path[i][3],
            path[i + 1][3],
            path[i][4],
            path[i + 1][4],
        )
        k.face(mat, (*r0, e0), (*r1, e1), (*c1, t1), (*c0, t0))
        k.face(mat, (*c0, t0), (*c1, t1), (*l1, e1), (*l0, e0))
        k.face(CEILING, (*l0, e0 - t), (*l1, e1 - t), (*r1, e1 - t), (*r0, e0 - t))
        k.face(RED, (*r0, e0 - t), (*r1, e1 - t), (*r1, e1), (*r0, e0))
        k.face(RED, (*l1, e1 - t), (*l0, e0 - t), (*l0, e0), (*l1, e1))
    for (r, le), q, turn in ((side[0], path[0], 1), (side[-1], path[-1], -1)):
        pts = [(*le, q[3] - t), (*r, q[3] - t), (*r, q[3]), (*q[:2], q[4]), (*le, q[3])]
        k.face(RED, *(pts if turn > 0 else reversed(pts)))


def rail(k, a, b, z, mat=RED, tall=1.07, step=1.8):
    """A railing from a to b (u, v), its foot on z(u, v)."""
    d = math.dist(a, b)
    n = max(1, round(d / step))
    at = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
    for q in at:
        k.box(
            q[0] - 0.03, q[0] + 0.03, q[1] - 0.03, q[1] + 0.03, z(*q), z(*q) + tall, mat, top=False
        )
    for h in (0.15, 0.45, 0.76, tall):
        k.bar((*a, z(*a) + h), (*b, z(*b) + h), 0.03 if h == tall else 0.016, mat)
