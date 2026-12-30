"""Small things at five houses of New Street and Spruce Street that a look cannot say: the low
windows of a cellar in the foundation (s427_505), a round clipped bush left of high steps
(s321_520), a white garden arch in the yard east of a house (s361_518), a brown gate over a drive
(s384_514) and the big maple before that house (MAPLE, a tree of the scan), iron rails round a
terrace and a lantern under the hood of the door (s422_539), white iron lattice under a hood
(s427_505), pale treads on steps of brick (s465_517), chimneys in another colour than the kit's
brick (CHIMNEY). The houses are the kit's own, from their looks (looks/2_3.json). Seen in the street,
October 2026 (New Street in views of 2026). UNVERIFIED: the sizes, the exact places, how many
cellar windows, the form of the terrace's rails, of the lattice and of the lantern, and which of the
scan's three small trees is the maple."""

import json
import math
from pathlib import Path

import garden
import houses
import looks
from greenkit import GLASS
from shapely.geometry import Point

IDS = ("s427_505", "s321_520", "s361_518", "s384_514", "s422_539", "s465_517")
MAPLE = (382.9, 501.4)
CHIMNEY = {"s427_505": ("brick", "#7d7066"), "s422_539": ("brick", "#4a4340")}
IRON, TREAD = looks.paint("#26282a", "metal"), looks.material("concrete", "#cfccc3")
WHITE, BROWN = looks.paint("#eeeeea"), looks.paint("#6e5240")
RUST = looks.paint("#7a4a36", "metal")


def house(m, p, b, known, year, road):
    """The kit's house as its look says it."""
    b = looks.shaped(b, known, year)
    mats = looks.home_mats(b, known)
    if b["id"] in CHIMNEY:
        mats = mats | {"chimney": looks.material(*CHIMNEY[b["id"]])}
    if b["id"] == "s427_505":
        mats = mats | {"iron": WHITE}  # the posts under the hood
    h = houses.House(m, b, mats, p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(Point(b["at"])))
    if h.doorway:
        p.homes.append((b["id"], *h.doorway))
    p.fronts += h.fronts


def lattice(m, at, u, x, y, z0, z1):
    """A slender panel of iron round a post: an upright at each side and crossed bars between."""
    for s in (-0.13, 0.13):
        m.box(at(x + s, y), u, (0.015, 0.015), z0, z1, WHITE)
    n = round((z1 - z0) / 0.26)
    for k in range(n):
        a, b = (z0 + (z1 - z0) * j / n for j in (k, k + 1))
        for s in (-0.13, 0.13):
            (px, py), (qx, qy) = at(x - s, y), at(x + s, y)
            bar = [(px, py, a), (qx, qy, b - 0.025), (qx, qy, b), (px, py, a + 0.025)]
            m.poly(bar, WHITE)
            m.poly(bar[::-1], WHITE)


def build(m, p):
    here = {b["id"]: b for b in p.d["buildings"] if b["id"] in IDS}
    place = Path(__file__).parents[1]
    table, road = looks.table(place), p.shape("road")
    years = json.loads((place / "years.json").read_text())
    for key, b in here.items():
        house(m, p, b, table[key], years.get(key), road)

    def frame(key):
        """The way of the house's x, and a point of its frame in the plan."""
        (ox, oy), (ux, uy) = here[key]["at"], here[key]["turn"]
        return (ux, uy), lambda x, y: (ox + x * ux - y * uy, oy + x * uy + y * ux)

    if "s384_514" in here and "RedMaple" in p.d["kinds"]:
        big = [*MAPLE, 11.0, 4.0, p.d["kinds"].index("RedMaple")]
        p.d["trees"] = [big if math.dist(t[:2], MAPLE) < 1.0 else t for t in p.d["trees"]]
    with m.inferred():
        if "s427_505" in here:
            u, at = frame("s427_505")
            for x in (4.7785, 6.4385):  # the posts of the look's porch
                lattice(m, at, u, x, 10.58, here["s427_505"]["low"] + 0.8,
                        here["s427_505"]["low"] + 3.3)  # fmt: skip
            low = here["s427_505"]["low"]
            for x in (2.2, 7.6, 9.3, 14.0):
                m.box(at(x, 9.55), u, (0.42, 0.03), low + 0.2, low + 0.64, WHITE, bottom=True)
                m.box(at(x, 9.55), u, (0.35, 0.045), low + 0.27, low + 0.57, GLASS, bottom=True)
        if "s321_520" in here:
            _, at = frame("s321_520")
            q = at(-0.35, 8.3)
            garden.bush(m, q, p.z(*q) - 0.05, 0.9, 1.4)
        if "s361_518" in here:
            (ux, uy), at = frame("s361_518")
            v, z = (-uy, ux), p.z(*at(10.5, 10.4))
            for side in (-0.65, 0.65):
                for x in (10.25, 10.75):
                    m.box(at(x, 10.4 + side), v, (0.04, 0.04), z - 0.2, z + 1.8, WHITE)
                for k in range(5):
                    m.box(at(10.5, 10.4 + side), (ux, uy), (0.25, 0.02), z + 0.3 + 0.32 * k,
                          z + 0.34 + 0.32 * k, WHITE, bottom=True)  # fmt: skip
            for k in range(12):  # the round top, in short boards
                a = math.pi * (k + 0.5) / 12
                m.box(at(10.5, 10.4 + 0.65 * math.cos(a)), v, (0.1, 0.29),
                      z + 1.74 + 0.65 * math.sin(a), z + 1.86 + 0.65 * math.sin(a), WHITE,
                      bottom=True)  # fmt: skip
        if "s384_514" in here:
            (ux, uy), at = frame("s384_514")
            v = (-uy, ux)
            for y in (0.25, -1.05, -2.35):
                q = at(4.0, y)
                m.box(q, v, (0.06, 0.06), p.z(*q) - 0.2, p.z(*q) + 1.6, BROWN)
            for k in range(16):
                q = at(4.0, 0.12 - 0.155 * k)
                m.box(q, v, (0.07, 0.015), p.z(*q) + 0.08, p.z(*q) + 1.5, BROWN, bottom=True)
        if "s465_517" in here:  # on the kit's steps (porches.steps)
            u, at = frame("s465_517")
            foot, v = here["s465_517"]["low"] + 0.55, (-u[1], u[0])
            drop = foot - p.z(*at(24.85, 2.602))
            n = max(0, min(9, math.ceil(drop / 0.19) - 1))
            for k in range(n):
                z = foot - (k + 1) * drop / (n + 1)
                m.box(at(23.965 + 0.28 * (k + 0.5), 2.602), v, (0.77, 0.155), z - 0.01, z + 0.03,
                      TREAD, bottom=True)  # fmt: skip
        if "s422_539" in here:  # the stoop of the look: 4.3 m wide, 1.7 m deep, steps in its middle
            u, at = frame("s422_539")
            v, z = (-u[1], u[0]), here["s422_539"]["low"] + 0.5
            for y0, y1 in ((1.53, 2.85), (4.39, 5.71)):
                end = y0 if y0 < 3 else y1
                for x, y in ((22.48, y0), (22.48, y1), (20.92, end)):
                    m.box(at(x, y), u, (0.03, 0.03), z, z + 0.95, RUST)
                for lift in (0.12, 0.88):
                    a, b = z + lift, z + lift + 0.04
                    m.box(
                        at(22.48, (y0 + y1) / 2), v, ((y1 - y0) / 2, 0.02), a, b, RUST, bottom=True
                    )
                    m.box(at(21.7, end), u, (0.78, 0.02), a, b, RUST, bottom=True)
                for k in range(1, 9):
                    q = at(22.48, y0 + (y1 - y0) * k / 9)
                    m.box(q, u, (0.01, 0.01), z + 0.14, z + 0.9, RUST)
                for k in range(1, 11):
                    q = at(20.92 + 1.56 * k / 11, end)
                    m.box(q, u, (0.01, 0.01), z + 0.14, z + 0.9, RUST)
            low = here["s422_539"]["low"]  # the lantern hangs from the hood
            m.box(at(21.35, 3.621), u, (0.012, 0.012), low + 2.75, low + 3.0, IRON)
            m.box(at(21.35, 3.621), u, (0.075, 0.075), low + 2.52, low + 2.73, GLASS, bottom=True)
            for z, half in ((low + 2.49, 0.09), (low + 2.73, 0.1)):
                m.box(at(21.35, 3.621), u, (half, half), z, z + 0.03, IRON, bottom=True)
