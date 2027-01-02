"""Bloomfield station's four open stairs, one at each end of each platform: down to Washington
Street in the north and to Glenwood Avenue in the south; the piers, walls and handrails beside
them, and the iron fences of the station. Places, widths and heights are from the 2023 scan; the
forms, the warning at the south end and the fence between the tracks are as photographs of the
platforms show them (subwaynut.com; Wikimedia Commons, Bloomfield (NJT station)).

Each stair has a frame of its own: `t` down along it from the platform's end, `u` from the wall
toward the tracks out to its other wall. In the frame of station.py."""

import math
from types import SimpleNamespace

import letters
import numpy as np
from shapely.geometry import Polygon

WALL = ("concrete", "station_aggregate", "#8a8276")
PALE = ("concrete", "station_bleached", "#a59e93")
TREAD = ("concrete", "station_tread", "#8d877d")
BLACK = ("metal", "station_fence", "#232527")
SIGN = {"black": ("", "station_ink", "#1c1c1c"), "orange": ("", "station_warning", "#d9772b"),
        "white": ("", "trim_efefea", "#efefea")}  # fmt: skip
FLOOR, TOP, PIER = 42.36, 43.3, 43.62
RISE = 0.18
# head: where the platform ends; way: 1 south; side: 1 when its other wall is the eastern one;
# wall: (s, v), (s, v) on the wall toward the tracks; wide: between the walls; lift: where the
# first flight ends, where the second begins and the foot; rest: the landing's height; own: the
# wall toward the tracks is drawn here, else it is the bridge's (stationbridge.py)
NW, NE, SW, SE = (SimpleNamespace(head=h, way=w, side=d, wall=q, wide=b, lift=t, rest=r, own=o)
                  for h, w, d, q, b, t, r, o in (
    (-81.6, -1, -1, ((-111.2, -18.672), (-84.0, -16.028)), 1.7, (4.1, 6.0, 10.3), 39.75, False),
    (-83.4, -1, 1, ((-119.8, -9.2), (-79.8, -5.572)), 1.65, (4.1, 5.9, 10.2), 39.75, False),
    (110.4, 1, -1, ((110.4, -14.5), (120.4, -15.2)), 1.8, (3.7, 5.9, 9.8), 39.5, True),
    (103.0, 1, 1, ((103.0, -3.64), (113.0, -4.2)), 1.75, (3.9, 5.8, 9.6), 39.5, True),
))  # fmt: skip
ALL = (NW, NE, SW, SE)
TRACKS = [(-94, -11.92, 42.35), (-80, -10.79, 42.28), (-60, -9.5, 42.23), (-40, -8.52, 42.17),
          (-20, -7.77, 42.16), (0, -7.26, 42.13), (20, -7.0, 42.08), (40, -7.0, 42.05),
          (60, -7.25, 42.01), (80, -7.75, 41.99),
          (100, -8.49, 41.99), (117, -9.31, 42.0)]  # fmt: skip
BAY = 2.4  # of the kit's iron fence


def spot(q, t, u):
    """(s, v) of a place of the stair `q`."""
    (a, va), (b, vb) = q.wall
    s = q.head + q.way * t
    return s, va + (vb - va) * (s - a) / (b - a) + q.side * u


def raised(f):
    """Where the stairs stand on their own walls."""
    return [Polygon([f.xy(*spot(q, t, u)) for t, u in
                     ((-0.1, -0.3), (q.lift[2], -0.3), (q.lift[2], q.wide + 0.3),
                      (-0.1, q.wide + 0.3))]) for q in ALL]  # fmt: skip


def face(f, q, mat, *pts):
    """A flat face of (t, u, z), anticlockwise from outside for a stair that goes down southward
    with its other wall in the east."""
    pts = [(*spot(q, t, u), z) for t, u, z in pts]
    f.face(mat, *(pts if q.way * q.side > 0 else pts[::-1]))


def prism(f, q, t0, t1, u0, u1, low, high, mat=WALL, lid=PALE):
    """A wall from t0 to t1; `high`: its height at both ends."""
    (a, b), (za, zb) = (t0, t1), high
    face(f, q, mat, (a, u1, low), (a, u1, za), (b, u1, zb), (b, u1, low))
    face(f, q, mat, (a, u0, low), (b, u0, low), (b, u0, zb), (a, u0, za))
    face(f, q, mat, (a, u0, low), (a, u0, za), (a, u1, za), (a, u1, low))
    face(f, q, mat, (b, u0, low), (b, u1, low), (b, u1, zb), (b, u0, zb))
    face(f, q, lid, (a, u0, za), (b, u0, zb), (b, u1, zb), (a, u1, za))


def flights(q, foot):
    """[(t0, z0, t1, z1)]: both flights, from the top."""
    a, b, c = q.lift
    return [(0.0, FLOOR, a, q.rest), (b, q.rest, c, foot)]


def stair(f, q, ground):
    foot = ground(*spot(q, q.lift[2], q.wide / 2)) + 0.03
    w, e = q.wide, -0.2  # the steps go a little into the wall, whose foot stands further back
    for t0, z0, t1, z1 in flights(q, foot):
        n = round((z0 - z1) / RISE)
        for k in range(n):  # a riser, then its tread
            a, b = (t0 + (t1 - t0) * j / n for j in (k, k + 1))
            za, zb = (z0 + (z1 - z0) * j / n for j in (k, k + 1))
            if t0 or k:  # the first riser is the platform's own end
                face(f, q, TREAD, (a, e, zb), (a, w, zb), (a, w, za), (a, e, za))
            face(f, q, TREAD, (a, e, zb), (b, e, zb), (b, w, zb), (a, w, zb))
        for u in (0.09, w - 0.09):  # pipes on both walls
            p, r = ((*spot(q, t, u), z + 0.92) for t, z in ((t0 - 0.1, z0), (t1 + 0.2, z1)))
            f.bar(p, r, 0.024, BLACK)
    a, b, c = q.lift
    face(f, q, TREAD, (a, e, q.rest), (b, e, q.rest), (b, w, q.rest), (a, w, q.rest))
    f.sheet(TREAD, Polygon([spot(q, *k) for k in ((c - 0.3, e), (c + 1.5, e),
                                                   (c + 1.5, w + 0.1), (c - 0.3, w + 0.1))]),
            lambda s, v: ground(s, v) + 0.03)  # fmt: skip
    low = min(ground(*spot(q, t, w + e)) for t in (a, c) for e in (0, 0.6)) - 0.9
    if q.own:
        prism(f, q, 0.9, c + 0.2, -0.9, 0.0, low, (TOP, TOP))
        prism(f, q, 0.0, 0.9, -0.9, 0.02, low, (PIER, PIER))
        prism(f, q, c + 0.2, c + 1.1, -0.9, 0.02, low, (PIER, PIER))
    elif q is NW:
        prism(f, q, 0.0, 0.8, -0.85, 0.02, low, (PIER, PIER))
    cuts = [(0.0, FLOOR), (a, q.rest), (b, q.rest), (c, foot), (c + 0.35, foot)]
    if q is NW:  # on this side the disused deck goes on
        prism(f, q, 0.6, c + 0.35, w, w + 2.6, low, (43.0, 43.0))
    else:
        for (t0, z0), (t1, z1) in zip(cuts, cuts[1:], strict=False):
            prism(f, q, t0, t1, w, w + 0.55, low, (z0 + 1.0, z1 + 1.0))
    prism(f, q, -0.05, 0.6, w, w + 0.62, low, (PIER - 0.15, PIER - 0.15))


def build(f, p):
    ground = lambda s, v: p.z(*f.xy(s, v))  # noqa: E731
    for q in ALL:
        stair(f, q, ground)
    warning(f)
    if getattr(p, "props", None):
        fences(f, p.props)


def warning(f):
    """The sign that closes what is left of the platform's end beside the south-west pier."""
    s, v = SW.head - 0.25, -13.2
    f.box((s - 0.03, s + 0.03), (v - 0.03, v + 0.03), (FLOOR - 0.3, FLOOR + 1.25), BLACK)
    f.box((s - 0.02, s + 0.02), (v - 0.29, v + 0.29), (FLOOR + 1.05, FLOOR + 1.5),
          SIGN["black"], True)  # fmt: skip
    w = f.wall((s - 0.02, v + 0.29), (s - 0.02, v - 0.29), SIGN)
    w.flat(0, w.len, FLOOR + 1.35, FLOOR + 1.5, "orange", 0.006)
    for text, tall, z, mat in (("WARNING", 0.085, 1.385, "black"), ("End of platform", 0.05, 1.255,
                               "white"), ("No trespassing", 0.05, 1.15, "white")):  # fmt: skip
        letters.write(w, text, tall, w.len / 2, FLOOR + z, mat, 0.012)


def along(line, bay=BAY):
    """[(s, v, way)]: the middles of whole bays along a line and the way each of them runs."""
    d = np.r_[0, np.cumsum([math.dist(a[:2], b[:2]) for a, b in zip(line, line[1:], strict=False)])]
    n = round(d[-1] / bay)
    at = np.linspace(0, d[-1], n + 1)
    s, v = (np.interp(at, d, [q[k] for q in line]) for k in (0, 1))
    return [((a + b) / 2, (c + e) / 2, math.atan2(e - c, b - a))
            for a, b, c, e in zip(s, s[1:], v, v[1:], strict=False)]  # fmt: skip


def fences(f, props):
    """Iron bars with points: between the tracks, and behind the platforms where no roof is."""
    lines = [(TRACKS, None), *((q, FLOOR) for q in EDGES)]
    for line, z in lines:
        for s, v, way in along(line):
            high = z or float(np.interp(s, [q[0] for q in TRACKS], [q[2] for q in TRACKS]))
            turn = math.atan2(f.a[1], f.a[0]) + way - math.pi / 2
            props.grow("fence_iron", *f.xy(s, v), high, turn)


EDGES = (((-81.4, -18.0), (-56.2, -16.85)), ((64.2, -16.65), (110.2, -16.75)),
         ((-83.2, -3.75), (-30.0, -0.95)), ((44.2, 1.35), (96.0, -0.5), (102.8, -1.75)),
         )  # fmt: skip
