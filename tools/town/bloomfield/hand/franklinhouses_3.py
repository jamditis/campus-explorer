"""Houses by Franklin and Montgomery Streets with something that a look cannot say: each is the
kit's house from its look (looks/1_-3.json, 1_-4.json), and beside it, after the street photographs
and notes that the look names: the two pointed dormers of the blue-grey house, small towers in its
roof; the oriel that stands on a porch roof, without a foot under it; the board on two posts before
the brick flats. UNVERIFIED: the measures of all of them, how the pointed dormers look from the
sides, and the exact place of the board and its word, for its writing cannot be read."""

import math

import letters
import looks
import porches as fore
import sides
from facade import Wall
from houses import House
from shapely.geometry import Point, Polygon

SPIRES, ORIEL, FLATS = IDS = ("1238387539", "1289132290", "1202455765")


class Oriel(House):
    """Its upper bay stands on the porch roof."""

    def bay(self, spec):
        if 1 in spec.get("floors", []):  # the part under the porch stands on its floor
            return super().bay(spec)
        s = self.side_named(spec.get("side", "front"))
        lo, hi = self.extent[s]
        t = lo + (hi - lo) * spec["at"]
        p, foot = self.owner(s, t, 2), max(q[5] for q in self.row["parts"] if q[5] < 5)
        ends = [self.xy(*q) for q in p.side(s)]
        z0, z1 = self.low + foot - 0.02, self.low + p.low
        spec = spec | {"paint": self.paint(spec["wall"])}
        fore.bay_window(Wall(self.m, *ends, self.mats), t - self.line(p, s)[0], z0, z1, spec,
                        self.look, self.fine, 1, z0)  # fmt: skip


def raised(m, p, key, kind=House, porch=None):
    """The kit's house from its look (its first porch with
    `porch`), or None where the plan does not have it."""
    b = next((q for q in p.d["buildings"] if q["id"] == key), None)
    if not b:
        return None
    known = looks.table(__file__.rsplit("/hand/", 1)[0])[key]
    b = looks.shaped(b, known) if "says" not in b else b
    if porch:
        b = b | {"says": b["says"] | {"porches": [b["says"]["porches"][0] | porch]}}
    road = p.shape("road")
    h = kind(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(Polygon(b["body"][0][0])))
    if h.doorway:
        p.homes.append((key, *h.doorway))
    p.fronts += h.fronts
    return h


def arch(w, s, z, rx, ry, mat, out, wide=0.0, n=12):
    """Half an ellipse on the wall round (s, z): filled, or a band `wide` round it."""
    turn = [math.pi * k / n for k in range(n + 1)]
    spots = lambda a, b: [(s + a * math.cos(t), z + b * math.sin(t)) for t in turn]  # noqa: E731
    line = spots(rx, ry)
    if not wide:
        w.m.poly([w.at(*q, out) for q in line], w.mats[mat])
        return
    far = spots(rx + wide, ry + wide)
    for a, b, c, d in zip(line, far, far[1:], line[1:], strict=False):
        w.m.poly([w.at(*q, out) for q in (a, b, c, d)], w.mats[mat])


def signboard(m, ground, at, way, wide, high, foot, board, post, stripe=None, below=0,
              text=None):  # fmt: skip
    """A board on two posts at `at` of the plan, its foot over the ground, seen from the right of
    `way`; `stripe`: a coloured band in its lower part; `below`: narrow boards under it."""
    z = ground(*at) + foot
    mats = {"board": looks.paint(board), "post": looks.paint(post, "wood")}
    a, b = ((at[0] + way[0] * d, at[1] + way[1] * d) for d in (-wide / 2, wide / 2))
    for q in (a, b):
        m.box(q, way, (0.055, 0.055), ground(*q) - 0.3, z + high + 0.05, mats["post"])
    m.box(at, way, (wide / 2, 0.04), z, z + high, mats["board"], bottom=True)
    w = Wall(m, a, b, mats | {"stripe": looks.paint(stripe or board)})
    w.mats["ink"] = looks.paint(looks.ink(board))
    low = z + (0.36 if stripe else 0.05)
    letters.fill(w, 0.06, wide - 0.06, low, z + high - 0.05, "ink", 0.055, text)
    if stripe:
        w.flat(0.06, wide - 0.06, z + 0.12, z + 0.34, "stripe", 0.05)
        m.box(at, way, (wide / 2 + 0.15, 0.14), z + high + 0.05, z + high + 0.13, mats["post"],
              bottom=True)  # fmt: skip
    for k in range(below):
        m.box(at, way, (0.4, 0.03), z - 0.2 * (k + 1), z - 0.2 * k - 0.06, mats["board"],
              bottom=True)  # fmt: skip


def spires(h):
    """Two square dormers with windows under the eaves and a steep pointed roof."""
    s, p, (lo, hi) = h.head, h.main, h.extent[h.head]
    mats = h.mats | {"wall": looks.material(*h.look["walls"]["gable"])}
    half, back, eaves, peak = 1.15, 1.0, 9.6, 12.8
    for at in (0.43, 0.87):
        y = h.sign(s) * (lo + (hi - lo) * at)
        c = (p.x0 + back + half, y)
        ring = [(c[0] + i * half, y + j * half) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        z0 = h.low + p.z(ring[0][0], y) - 0.2
        for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
            w = Wall(h.m, h.xy(*a), h.xy(*b), mats)
            w.flat(0, w.len, z0, h.low + eaves, "wall")
            before = a[0] == b[0] < c[0]
            sides.flat_window(w, w.len / 2, h.low + eaves - 1.2, 1.7 if before else 0.75, 1.0,
                              h.look, "pair" if before else "sash")  # fmt: skip
        over = [(c[0] + (q[0] - c[0]) * 1.16, y + (q[1] - y) * 1.16) for q in ring]
        h.m.prism([h.xy(*q) for q in over], h.low + eaves - 0.14, h.low + eaves, h.mats["trim"],
                  bottom=True, top=False)  # fmt: skip
        for a, b in zip(over, [*over[1:], over[0]], strict=True):
            h.face([(*a, eaves), (*b, eaves), (*c, peak)], "roof")


def build(m, p):
    if h := raised(m, p, SPIRES):
        spires(h)
    raised(m, p, ORIEL, Oriel)
    if h := raised(m, p, FLATS):
        with m.inferred():
            signboard(m, p.z, h.xy(-3.6, 5.6), (-h.v[0], -h.v[1]), 1.5, 1.2, 1.1, "#d9d6bd",
                      "#6b665e", text="APARTMENTS")  # fmt: skip
