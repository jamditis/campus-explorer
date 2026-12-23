"""The low flat-roofed block before the west wing, with the two porches that stand through it under
hipped tile roofs and the open passage between them. Pure.

Lengths along the block's west side count from its north corner toward the south.
"""

import math

from facade import blocks, corners, lowroof, masonry, patchwork
from facade.corners import Cornered
from facade.patchwork import Piece, box

from . import arches, capitals, walllamps
from .arches import Arch

INTO = -50.35  # s: how far the porch roofs run into the wing's wall, behind the glass above them
WALL = -50.5  # s: how far everything else does


def _arch(a, w, c, fills):
    """An opening of the plan at `c` along its wall."""
    band, level = w["band"]["z"], fills[a["kind"]]["level"] if "kind" in a else ()
    foot = a.get("foot", w["foot"])
    return Arch(c, a["half"], foot, a["spring"], (*band, *level))


def _skin(line, long, w, top, places, fills, joints=()):
    """A wall of the block as a closed body; `places` are [(opening, its middle)]."""
    openings = [_arch(a, w, c, fills) for a, c in places]
    pieces = arches.wall(long, (w["foot"], top), openings, w, joints)
    for a, (plan, _) in zip(openings, places, strict=True):
        if kind := plan.get("kind"):
            pieces += getattr(arches, kind)(a, {**fills[kind], **plan["fill"]})
    return patchwork.skin(line, pieces, w["thick"])


def _merge(*groups):
    out = {}
    for group in groups:
        for what, faces in group.items():
            out.setdefault(what, []).extend(faces)
    return out


def walls(b, p):
    """The block's own walls with their parapet, its roof, and the passage's ceiling."""
    s, (north, south), h = b["face"], b["ends"], p["half"]
    first, last = p["at"]
    w, top = b["wall"], b["roof"] - 0.1
    side = {**w, "joint": 0.012}
    into = 0.1
    runs = [
        (Cornered((s, north), -90, north - first - h + into, (True, False)), b["arches"][:1]),
        (Cornered((s, first - h + into), -90, first - last - 2 * h + 2 * into, (False, False)),
         b["arches"][1:2]),
        (Cornered((s, last - h + into), -90, last - h + into - south, (False, True)),
         b["arches"][2:]),
        (Cornered((WALL, north), 180, WALL - s, (False, True)), b["sides"][:1]),
        (Cornered((s, south), 0, WALL - s, (True, False)), b["sides"][1:]),
    ]  # fmt: skip
    made, rail = {}, []
    for line, openings in runs:
        places = [(a, line.reach((a.get("s", s), a.get("u", 0.0)))[0]) for a in openings]
        joints = [line.reach((s, u))[0] for u in b["joints"]]
        joints = [a for a in joints if line.w[1] and 0.2 < a < line.long - 0.2]
        made = _merge(made, _skin(line, line.long, side, top, places, b["fills"], joints))
        rail += corners.strip(line, 0, line.long, b["parapet"])
    t = w["thick"]
    lid = blocks.box((s + t - 0.05, WALL), (south + t - 0.05, north - t + 0.05),
                     (b["ceiling"], b["roof"]))  # fmt: skip
    return _merge(made, {"wall": [*rail, *lid[:-1]], "flat": lid[-1:]})


def porch(b, p, c):
    """The walls of a porch whose middle is at u = c: its front with the door and both sides. The
    stone of the base ends in the block's wall: in the passage plaster goes down to the ground."""
    s, h, w, top = p["face"], p["half"], {**b["wall"], **p["wall"]}, p["soffit"] + 0.03
    front = Cornered((s, c + h), -90, 2 * h)
    made = _skin(front, 2 * h, w, top, [(p["door"], h)], b["fills"])
    z0, z1 = w["band"]["z"]
    for turn, line in (
        (1, Cornered((WALL, c + h), 180, WALL - s, (False, True))),
        (-1, Cornered((s, c - h), 0, WALL - s, (True, False))),
    ):
        long, wide, base = line.long, p["wrap"], w["base"]
        near = (long - wide, long) if turn > 0 else (0, wide)
        inner = (-1 if c > sum(p["at"]) / 2 else 1) == turn
        pieces, holes = [Piece(box(*near, z0, z1), -w["band"]["out"], "stone")], [(*near, z0, z1)]
        if inner:
            v = p["window"]
            a0, a1 = sorted(line.reach((x, c))[0] for x in v["s"])
            whole, pane = (box(a0 + e, a1 - e, v["z"][0] + e, v["z"][1] - e) for e in (0, 0.07))
            pieces += [Piece(r, 0.1, "door") for r in patchwork.around(whole, [pane])]
            pieces.append(Piece(pane, 0.13, "glass"))
            holes.append((a0, a1, *v["z"]))
        bare = long - (b["face"] - s + b["wall"]["thick"] / 2) if inner else 0.0
        stone, plain = (
            ((bare, long), (0, bare)) if turn > 0 else ((0, long - bare), (long - bare, long))
        )
        pieces += arches.layers(stone, (w["foot"], base["top"]), [], -base["out"], "stone")
        if inner:
            pieces += arches.layers(plain, (w["foot"], base["top"]), [], 0.0)
        pieces += arches.layers((0, long), (base["top"], top), holes, 0.0)
        made = _merge(made, patchwork.skin(line, pieces, w["thick"]))
    return made


class Roof:
    """The tiled roof of a porch: a pyramid over a level eave. The wing's wall cuts off its back,
    which falls toward the wall, so that the windows over it stay free."""

    def __init__(self, p, c):
        r = p["roof"]
        self.c, self.half, self.west = c, r["half"], r["west"]
        self.z, self.top, self.slopes = r["eave"], r["top"], r["slopes"]
        self.peak = self.west + (self.top - self.z) / self.slopes[0]

    def level(self, q):
        """The roof's height at a point."""
        side = (self.half - abs(q[1] - self.c)) * self.slopes[1]
        back = self.top - (q[0] - self.peak) * self.slopes[0]
        return min(self.z + min((q[0] - self.west) * self.slopes[0], side), back)

    def corners(self):
        """The eave from the wing round the porch and back."""
        s, h = self.west, self.half
        return [(WALL, self.c + h), (s, self.c + h), (s, self.c - h), (WALL, self.c - h)]

    def tops(self):
        """The four slopes: north, west, south, and the one toward the wing."""
        n0, n1, s1, s0 = ((*q, self.z) for q in self.corners())
        n0, s0, peak = (INTO, *n0[1:]), (INTO, *s0[1:]), (self.peak, self.c, self.top)
        z = self.top - (INTO - self.peak) * self.slopes[0]
        half = (self.top - z) / self.slopes[1]
        north, south = (INTO, self.c + half, z), (INTO, self.c - half, z)
        return [[n0, n1, peak, north], [n1, s1, peak], [s1, s0, south, peak], [north, peak, south]]

    def run(self, p, way, slope):
        """How far a row of tiles goes up from the point p of the eave until another slope or the
        wing's wall ends it."""
        low, high = 0.0, 2 * self.half
        for _ in range(30):
            mid = (low + high) / 2
            q = (p[0] - mid * way[0], p[1] - mid * way[1])
            free = self.level(q) > self.z + mid * slope - 1e-6 and q[0] < WALL
            low, high = (mid, high) if free else (low, mid)
        return low


WAYS = [(0, 1), (-1, 0), (0, -1)]  # out from the north, the west and the south eave


def rows(roof, t):
    """Every round tile of the three slopes that are seen, one over the other up the slope."""
    out, at = [], roof.corners()
    for i, way in enumerate(WAYS):
        (x0, y0), (x1, y1) = at[i], at[i + 1]
        n, slope = round(math.dist(at[i], at[i + 1]) / t["pitch"]), roof.slopes[way[0] == 0]
        for k in range(n):
            f = (k + 0.5) / n
            p = (x0 + (x1 - x0) * f, y0 + (y1 - y0) * f)
            long = roof.run(p, way, slope)
            count = max(1, round(long / t["course"]))
            for m in range(count):
                low = m * t["course"] if m else -t["over"]
                high = min(m * t["course"] + t["reach"], long)
                if high - low < 0.1:
                    continue
                ends = [
                    (p[0] - r * way[0], p[1] - r * way[1], roof.z + r * slope - t["low"] + lift)
                    for r, lift in ((low, t["lap"]), (high, 0.0))
                ]
                out.append(lowroof.barrel(*ends, t["radius"], 0.9 * t["radius"], t["parts"]))
    return out


def cover(p, c, wing):
    """The porch's roof: its body, the tiles on it, caps, balls, gutter and flashing."""
    roof, r = Roof(p, c), p["roof"]
    tops = roof.tops()
    sides, under = lowroof.body(tops, p["soffit"])
    (_, n1, peak, _), (s1, _, south, _) = tops[0], tops[2]
    v, caps = r["cap"], []
    for line in ([n1, peak], [s1, peak], [tops[0][3], peak], [south, peak]):
        caps += lowroof.ridge(line, v["length"], v["radius"], v["high"], parts=v["parts"])
    ball_skin, ball_ends = _balls(r, [n1, s1], peak)
    path = lowroof.bend(roof.corners(), WAYS)
    out = {
        "clay": list(tops),
        "wood": [*sides, *under, *lowroof.sweep(path, r["fascia"])],
        "gutter": lowroof.sweep(path, r["gutter"]),
        "flashing": _flashing(roof, r, wing),
        "round cap": list(ball_skin),
        "cap": list(ball_ends),
        "round clay": [],
    }
    for i, (skin, shut, end) in enumerate(rows(roof, r["tile"])):
        what = "cap" if i * 7 % 11 in (0, 3, 4) else "clay"
        out["round " + what] += skin
        out[what] += [*shut, end]
    for skin, shut, end in caps:
        out["round cap"] += skin
        out["cap"] += [*shut, end]
    return list(out.items())


def _balls(r, feet, peak):
    skin, ends = [], []
    for (s, u, z), name in [(feet[0], "foot"), (feet[1], "foot"), (peak, "peak")]:
        b = r[name]
        x = b["back"]
        turn = 0 if name == "peak" else (1 if u < peak[1] else -1)
        at = (s + x, u + turn * x)
        made = blocks.turned(at, [(q, z + h) for q, h in b["shape"]], 12)
        skin, ends = skin + made[0], ends + made[1]
    return skin, ends


def _flashing(roof, r, wing):
    """The white strip on the wing's wall over both slopes, except where a window stands."""
    out = []
    for face, u0, u1 in wing:
        line = corners.Line((face, 0.0), -90)
        out += lowroof.flash([(line, -u0, -u1)], roof.level, *r["flashing"], 0.02, 9.0)
    return out


def cornice(p, c):
    """The dark moulding round the porch under the brackets, and the brackets."""
    s, h = p["face"], p["half"]
    at = [(WALL, c + h), (s, c + h), (s, c - h), (WALL, c - h)]
    faces = lowroof.sweep(lowroof.bend(at, WAYS), p["cornice"])
    b = p["bracket"]
    front = Cornered(at[1], -90, 2 * h)
    places = [(front, h + x * b["step"]) for x in (-2.5, -1.5, -0.5, 0.5, 1.5, 2.5)]
    for turn, line in ((1, Cornered(at[0], 180, WALL - s)), (-1, Cornered(at[2], 0, WALL - s))):
        for k in range(b["sides"]):
            a = b["first"] + k * b["step"]
            places.append((line, line.long - a if turn > 0 else a))
    for line, a in places:
        faces += lowroof.bracket(line, a, b["wide"], b["shape"])
    return [("wood", faces)]


def fittings(b, p):
    """The lanterns, the lamps in the passage, the red horn, plates and door handles."""
    pieces, rods = {}, []
    west = Cornered((b["face"], 0.0), -90, 1e9, (False, False))
    front = Cornered((p["face"], 0.0), -90, 1e9, (False, False))

    lines = {
        "west": west,
        "porch": front,
        "wing": Cornered((WALL, 0.0), -90, 1e9, (False, False)),
        "north": Cornered((0.0, b["ends"][0]), 180, 1e9, (False, False)),
    }

    def add(made):
        nonlocal rods
        faces, more = made
        for what, f in faces:
            pieces.setdefault(what, []).extend(f)
        rods = rods + more

    v = b["lantern"]
    for u in v["at"]:
        add(walllamps.lantern(west, -u, v["z"], v))
    v = {**v, **p["lantern"]}
    for c in p["at"]:
        for turn in (-1, 1):
            add(walllamps.lantern(front, -c + turn * v["off"], v["z"], v))
        add((_handles(front, -c, p["handles"]), []))
        for text, half, z in p["words"][str(c)]:
            d = p["words"]["d"]
            add(
                (
                    [
                        (
                            "letter",
                            capitals.word(front, text, (-c - half, -c + half), z, (-d, -d + 0.02)),
                        )
                    ],
                    [],
                )
            )
    for what, which, u, z, half, tall, out in b["boxes"]:
        line = lines[which]
        faces = masonry.block(line, (-u - half, -u + half), (-out, 0.02),
                              (z - tall / 2, z + tall / 2))  # fmt: skip
        add(([(what, faces)], []))
    v = b["hanging"]
    for at in v["at"]:
        shade, ends = blocks.turned(at, [(r, v["z"] + h) for r, h in v["shade"]], 16)
        bowl, lids = blocks.turned(at, [(r, v["z"] + h) for r, h in v["bowl"]], 16)
        add(([("round iron", shade), ("iron", ends), ("round opal", bowl), ("opal", lids)],
             [("iron", v["rod"], (*at, v["z"] + 0.2), (*at, b["ceiling"] + 0.02))]))  # fmt: skip
    return list(pieces.items()), rods


def _handles(line, a, h):
    """The upright pulls and the level bars on both leaves of a glass door."""
    d, out = h["d"], []
    for x in (-1, 1):
        a0 = a + x * h["off"]
        out += masonry.block(line, (a0 - 0.012, a0 + 0.012), (d - 0.06, d - 0.035), h["pull"])
        for z in (h["pull"][0] + 0.03, h["pull"][1] - 0.03):
            out += masonry.block(line, (a0 - 0.01, a0 + 0.01), (d - 0.036, d + 0.01), (z, z + 0.02))
    return [("iron", out)]


def parts(plan, wing):
    """[(label, [(material key, faces), ...], rods), ...]"""
    b, p, out = plan["block"], plan["porch"], []
    out.append(("_block", list(walls(b, p).items()), []))
    for name, c, m in zip(("_porch_north", "_porch_south"), p["at"], p["roofs"], strict=True):
        out.append((name, [*porch(b, p, c).items(), *cornice(p, c)], []))
        out.append((name + "_roof", cover(p, m, wing(m)), []))
    pieces, rods = fittings(b, p)
    out.append(("_lamps", pieces, rods))
    return out
