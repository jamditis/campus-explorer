"""Buildings with flat roofs as their look says them, side by side and floor by floor: storefronts
one by one, sign bands, awnings, windows, bands of brick, cornices, parapets
(tests/py/test_town_sides.py). A look without any of KEYS stays with facade.py's usual bays."""

import math
from types import SimpleNamespace

import entrances
import fittings
import letters
import porches
import sides
from facade import Wall, bays_of
from looks import ink, material, mixed, paint, recolored, swaps

KEYS = {"windows", "shops", "walls", "cornices", "parapets", "bands", "levels", "bays", "pilasters",
        "split", "pents", "escapes", "balconies", "quoins", "blades", "awnings", "shutters",
        "entrances", "stacks", "flues"}  # fmt: skip


class Spots:
    """One piece of a wall for fittings.draw."""

    def __init__(self, block, w, wall, s0):
        self.block, self.w, self.wall, self.s0, self.mesh = block, w, wall, s0, w.m

    def long(self, name):
        lo, hi = self.block.extent[name]
        return hi - lo

    def __call__(self, name, at, floor):
        lo, hi = self.block.extent.get(name, (0, 0))
        t = lo + (hi - lo) * at
        s = t - self.wall[3] - self.s0
        there = -0.05 <= s <= self.w.len + 0.05 and self.block.seen(t, name, self.wall)
        return (self.w, s) if there else None


class Block:
    """One building: its outline's walls sorted by the side they look to."""

    def __init__(self, m, ring, low, top, look, mats, front, whole=None):
        self.m, self.low, self.top, self.look = m, low, top, look
        self.mats = {"roof": ("shingle", "roof_5b5a58", "#5b5a58")} | mats  # of a bay
        self.front, self.whole = front, whole or top  # `whole`: the top of its highest body
        self.walls, self.extent, self.number = [], {}, 0  # which body of the building this is
        self.key = None  # the building's id, for the walks to its doors
        for a, b in zip(ring, ring[1:], strict=False):
            d = math.dist(a, b)
            if d < 0.05:
                continue
            u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
            name = sides.side_of((u[1], -u[0]), front)
            along = self.along(name)
            t = sorted(e[0] * along[0] + e[1] * along[1] for e in (a, b))
            out = ((a[0] + b[0]) * along[1] - (a[1] + b[1]) * along[0]) / 2
            self.walls.append((a, b, name, t[0], t[1], out))
            if d > 0.4:
                lo, hi = self.extent.get(name, t)
                self.extent[name] = (min(lo, t[0]), max(hi, t[1]))

    def along(self, name):
        """The way from left to right on a side, seen from outside."""
        x, y = self.front
        for _ in range(sides.ORDER.index(name)):
            x, y = -y, x
        return -y, x

    def levels(self, roof):
        """The floors' heights over the ground: said by the look, else shared evenly."""
        high = self.whole - self.top + roof - self.low
        return [z for z in self.floors(high) if z < max(roof - self.low - 1.2, 0.1)]

    def floors(self, high):
        look = self.look
        if look.get("levels"):
            return look["levels"]
        shop = bool(look.get("shops"))
        base = look.get("base_high") or (4.2 if shop and high > 6 else None)
        n = look.get("floors") or max(1, round((high - (base or 0)) / 3.5) + (1 if base else 0))
        if n == 1:
            return [0.0]
        base = base or high / n
        return [0.0, *(base + (high - base) * k / (n - 1) for k in range(n - 1))]

    def seen(self, t, name, wall):
        """Whether `wall` is the one that shows at `t`: the outermost of its side."""
        there = [w for w in self.walls if w[2] == name and w[3] - 0.02 <= t <= w[4] + 0.02
                 and w[4] - w[3] > 0.4]  # fmt: skip
        return bool(there) and max(there, key=lambda w: w[5]) is wall

    def aside(self, wall):
        """Whether `wall` is a short one far behind the outermost of its side, as a court has."""
        out = max((w[5] for w in self.walls if w[2] == wall[2] and w[4] - w[3] > 0.4), default=0)
        return wall[4] - wall[3] < 2.5 and out - wall[5] > 3

    def row(self, wall, floor, s0):
        """The openings of a floor on a piece of a wall, `s0` from its beginning, or None."""
        name, lo, hi = wall[2], *self.extent.get(wall[2], (0, 0))
        row = sides.row_of(self.look, name, floor)
        if row is None:
            return None
        put = [(lo + (hi - lo) * at, kind, more) for at, kind, more in row]
        if row and not self.seen((wall[3] + wall[4]) / 2, name, wall):
            return None  # a wall of a court, behind the one that the row is for
        out = []
        for t, kind, more in put:
            if self.seen(t, name, wall):  # one that would stand on a corner moves beside it
                half = sides.size(kind, more)[0] / 2 + 0.1
                if half < 1.6 and wall[4] - wall[3] > 2 * half:
                    t = min(max(t, wall[3] + half), wall[4] - half)
                out.append((t - wall[3] - s0, kind, more))
        for q in self.look.get("bays", []):
            if q.get("side", "front") == name and floor in q.get("floors", [2]):
                m, half = lo + (hi - lo) * q["at"] - wall[3] - s0, q.get("wide", 2.6) / 2
                out = [r for r in out if abs(r[0] - m) > half + sides.size(*r[1:])[0] / 2]
        return out

    def usual_row(self, wall, floor, length, floors):
        """Where the look says nothing: plain windows on the front, few on the other sides."""
        shop = bool(self.look.get("shops"))
        if wall[2] != "front" and (floor == 1 and shop):
            return []
        mids, _ = bays_of(length, self.look.get("bay", 3.0 if wall[2] == "front" else 4.2), 0.6)
        return [(s, self.look.get("window", "sash"), {}) for s in mids]

    def build(self, pieces, foot, detail, first):
        """The walls of one body of the building. `pieces(a, b)`: the parts of a wall [(a, b, the
        top of the neighbour against it or None)]; `foot(a, b)`: its foot; `first`: whether the
        body stands on the ground."""
        zones = self.look.get("split")  # houses side by side in one outline
        if not zones or "front" not in self.extent:
            return self.pieces(self.walls, pieces, foot, detail, first)
        told = self.look.get("unverified") or ()
        lo, hi = self.extent["front"]
        cuts = [lo + (hi - lo) * q["to"] for q in zones[:-1]]
        for front in (True, False):  # a row with `only` says nothing of the other sides
            rows = [{} if q.get("only") == "front" and not front else q for q in zones]
            with self.m.parted(self.along("front"), cuts, swaps(self.mats, rows),
                               told is not True and "split" not in told):  # fmt: skip
                walls = [w for w in self.walls if (w[2] == "front") is front]
                self.pieces(walls, pieces, foot, detail, first)

    def pieces(self, walls, pieces, foot, detail, first):
        roof = self.top - self.look.get("parapet", 0.6)
        for wall in walls:
            down = self.look.get("down", 0.0) if first and wall[2] == "front" else 0.0
            low = self.low - down
            levels = [z + down if z else z for z in self.levels(roof)]
            a, b, name, *_ = wall
            for s, e, party in pieces(a, b):
                if math.dist(s, e) < 0.05:
                    continue
                w = Wall(self.m, s, e, self.mats)
                z = foot(s, e)
                fine = detail if name in ("front", "left", "right") else min(detail, 1)
                self.piece(w, wall, math.dist(a, s), z, low, roof, levels, party, fine, first)

    def piece(self, w, wall, *rest):
        """One piece of a wall. What the look's `unverified` names of its side ("windows.front",
        "walls.left") is a guess on that side only."""
        told = self.look.get("unverified")
        told = {".".join(k.split(".")[:2]) for k in (told if isinstance(told, list) else ())}
        kinds = tuple(name for key, name in (("windows", "window"), ("walls", "wall"))
                      if f"{key}.{wall[2]}" in told)  # fmt: skip
        with self.m.inferred(lambda mat: mat[1].startswith(kinds)):
            self.drawn(w, wall, *rest)

    def drawn(self, w, wall, s0, z, low, roof, levels, party, detail, first):
        """One piece of a wall over `low`, from which the look's heights count."""
        name, start = wall[2], z
        look = self.look | {"shut": name == "front"}  # shutters hang on the front only
        party = party or -math.inf
        if first and low > z:
            own = sides.wall_of(look, name, 1)
            w.mats = self.mats | ({"wall": material(*own)} if own else {})
            w.flat(0, w.len, z, low, "base" if not look.get("shops") else "wall")
            z = low
        self.gaps = self.entrances(w, wall, s0, start + 0.3, low, levels, detail) if first else []
        tops = [*(low + k for k in levels[1:]), roof]
        sure = name in (look.get("windows") or {})
        for k, (z0, z1) in enumerate(zip((low + q for q in levels), tops, strict=True)):
            if z1 < z + 0.4 and z1 is not roof:
                continue
            own, floor = sides.wall_of(look, name, k + 1), k + 1
            w.mats = self.mats | ({"wall": material(*own)} if own else {})
            foot, z, blind = z, z1, party > z1 - 1.0
            row = self.row(wall, floor, s0)
            row = self.usual_row(wall, floor, w.len, len(tops)) if row is None else row
            with self.m.inferred(lambda mat: not sure and mat[1].startswith(("window", "door"))):
                if (
                    floor == 1
                    and first
                    and not blind
                    and self.shops(w, wall, s0, foot, z1, detail, row)
                ):
                    continue
                sides.strip(w, foot, z1, [] if blind else row, look, detail, z0 - foot)
        own = sides.wall_of(look, name, "top") or sides.wall_of(look, name, len(levels))
        w.mats = self.mats | ({"wall": material(*own)} if own else {})
        w.flat(0, w.len, z, self.top, "wall")
        w.mats = self.mats
        if party > self.top - 0.5:
            return
        self.trimmings(w, wall, s0, low, levels, roof, detail, start)

    def entrances(self, w, wall, s0, ground, low, levels, detail):
        """Steps and stone fronts at the doors of the ground floor (entrances.py); the building's
        doors stand in the mesh's houses then, for their walks. Returns [(from, to, head)] of the
        doors, over which no band runs."""
        name = wall[2]
        rows = [q for q in self.look.get("entrances", []) if q.get("side", "front") == name]
        row = [r for r in self.row(wall, 1, s0) or [] if r[1] in sides.DOORS] if rows else []
        lo, hi = self.extent.get(name, (0, 0))
        told, doors, steps, gaps = self.look.get("unverified"), [], [], []
        for q in rows:
            s = lo + (hi - lo) * q.get("at", 0.5) - wall[3] - s0
            near = min(row, key=lambda r: abs(r[0] - s), default=None)
            if near is None or abs(near[0] - s) > 1.5:
                continue
            wide, tall, sill, _ = sides.size(*near[1:])
            foot = max(low + levels[0] + sill, ground)
            with self.m.inferred(lambda mat: isinstance(told, list) and "entrances" in told):
                on = entrances.draw(q, w, (near[0], wide / 2, foot, foot + tall), ground, detail)
            steps += [on] if on else []
            half = max(wide, q.get("portal", {}).get("wide", 0)) / 2
            gaps.append((near[0] - half, near[0] + half, foot + tall))
            doors.append(w.at(near[0], 0)[:2])
        if doors:
            self.m.houses.append(SimpleNamespace(
                row={"id": self.key}, fronts=steps,
                doorway=(w.at(0, 0)[:2], w.at(w.len, 0)[:2], *doors)))  # fmt: skip
        return gaps

    def shops(self, w, wall, s0, z0, z1, detail, row):
        """The storefronts on this piece of the ground floor; the wall between them. Whether there
        were any."""
        name, t0 = wall[2], wall[3] + s0
        return shops(w, self.look, name, self.extent.get(name, (0, 0)), t0, z0, z1, detail, row,
                     lambda t: self.seen(t, name, wall))  # fmt: skip

    def trimmings(self, w, wall, s0, low, levels, roof, detail, start):
        """Bands, pilasters, bays, cornice and the parapet's outline on one piece of wall."""
        name, look = wall[2], self.look
        lo, hi = self.extent.get(name, (0, 0))
        look = look | {k: [q for q in look[k] if q.get("body", self.number) == self.number]
                       for k in ("bands", "pilasters", "bays", "cornices", "parapets",
                                 "escapes", "balconies")
                       if k in look}  # fmt: skip
        if self.aside(wall):  # it has the plain edge of the roof, not the front's ornament
            plain = [q for q in look.get("cornices", []) if q["kind"] == "cap"]
            look = look | {"pilasters": [], "bands": [], "parapets": [], "cornices": plain}
        told = look.get("unverified")
        up = start > low + 1.0  # a body on a roof has no fire escape of the house under it
        look = look | {"escapes": [], "balconies": []} if up else look
        fittings.draw(look, (name,), Spots(self, w, wall, s0), low, levels, self.top,
                      told if isinstance(told, list) else (), detail)  # fmt: skip
        here = lambda q: name in q.get("sides", ["front"])  # noqa: E731
        for q in look.get("bands", []):
            z = low + (q["z"] if "z" in q else levels[min(q.get("floor", 1), len(levels)) - 1])
            if here(q) and z >= start - 0.05:  # not under a body that stands on a roof
                mats = w.mats | {"band": paint(q["color"], q.get("mat"))}
                v = Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], mats)
                cuts = sorted(g[:2] for g in self.gaps if z < g[2])
                for a, b in zip([0, *(c[1] for c in cuts)], [*(c[0] for c in cuts), w.len],
                                strict=True):  # fmt: skip
                    if b - a > 0.05:
                        v.slab(a, b, z, z + q.get("high", 0.25), q.get("out", 0.05), "band",
                               ends=False)  # fmt: skip
        for q in look.get("pilasters", []):
            if here(q):
                mats = w.mats | {"wall": material(*q["wall"]) if "wall" in q else w.mats["wall"]}
                v, half = (
                    Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], mats),
                    q.get("wide", 0.5) / 2,
                )
                for at in q["at"]:
                    s = min(max(lo + (hi - lo) * at - wall[3] - s0, half), w.len - half)
                    if abs(lo + (hi - lo) * at - wall[3] - s0 - s) < half + 0.1:
                        v.slab(s - half, s + half, low + q.get("from", 0.0),
                               low + q.get("to", roof - low),
                               q.get("out", 0.12), "wall", under=bool(q.get("from")))  # fmt: skip
                        if q.get("flutes") and detail:
                            flutes(v, s, half, low + q.get("from", 0.0),
                                   low + q.get("to", roof - low), q)  # fmt: skip
        for q in look.get("bays", []):
            t = lo + (hi - lo) * q["at"]
            s, half = t - wall[3] - s0, q.get("wide", 2.6) / 2
            if (
                q.get("side", "front") == name
                and half <= s <= w.len - half
                and self.seen(t, name, wall)
            ):
                floors = q.get("floors", [2])
                if min(floors) > len(levels):  # a low body has not so many floors
                    continue
                z0 = low + levels[min(floors) - 1]
                z1 = low + levels[max(floors)] if max(floors) < len(levels) else roof
                spec = q | ({"paint": material(*q["wall"])} if "wall" in q else {})
                porches.bay_window(w, s, z0, z1 - 0.1, spec, look, detail, len(floors),
                                   low - 0.3 if min(floors) == 1 else None)  # fmt: skip
        for q in look.get("pents", []):
            if q.get("side", "front") == name:
                a, b = (lo + (hi - lo) * q.get(k, d) - wall[3] - s0
                        for k, d in (("from", 0), ("to", 1)))  # fmt: skip
                a, b = max(a, 0.0), min(b, w.len)
                if b - a > 0.3 and self.seen(wall[3] + s0 + (a + b) / 2, name, wall):
                    z = low + q.get("z", levels[min(1, len(levels) - 1)] - 0.3)
                    v = Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2],
                             recolored(w.mats, q.get("colors", {})))  # fmt: skip
                    porches.house_roof(v, a, b, q.get("deep", 0.6), z, "shed", q.get("rise", 0.4))
        for q in look.get("cornices", [{"kind": "plain"}] if name == "front" else []):
            if here(q) and q["kind"] == "pediment":
                s = lo + (hi - lo) * q.get("at", 0.5)
                if self.seen(s, name, wall) and 0 <= s - wall[3] - s0 <= w.len:
                    pediment(w, q, s - wall[3] - s0, low + q["z"] if "z" in q else self.top)
            elif here(q) and q["kind"] != "none":
                cornice(w, q, low + q["z"] if "z" in q else self.top, detail)
        for q in look.get("parapets", []):
            if here(q):
                gable(w, q, lo - wall[3] - s0, hi - wall[3] - s0, self.top)


def shops(w, look, name, extent, t0, z0, z1, detail, row, seen=lambda t: True):
    """The storefronts of a look on a piece of the ground floor that begins at `t0` of its side;
    the wall between them. Whether there were any."""
    lo, hi = extent
    found = []
    for q in look.get("shops") or []:
        if q.get("side", "front") != name:
            continue
        a, b = (lo + (hi - lo) * q.get(k, d) - t0 for k, d in (("from", 0), ("to", 1)))
        a, b = max(a, 0.0), min(b, w.len)
        if b - a > 1.2 and seen(t0 + (a + b) / 2):
            found.append((a, b, q))
    if not found:
        return False
    end = 0.0
    for a, b, q in [*sorted(found, key=lambda f: f[0]), (w.len, w.len, None)]:
        if a - end > 0.02:
            part = Wall(w.m, w.at(end, 0)[:2], w.at(a, 0)[:2], w.mats)
            here = [(s - end, kind, more) for s, kind, more in row if end < s < a]
            sides.strip(part, z0, z1, here, look, detail)
        if q:
            storefront(w, a, b, z0, z1, q, detail)
        end = b
    return True


def cornice(w, q, top, detail):
    """'plain', 'bracket' (a tin cornice on brackets), 'dentil', 'corbel' (steps of brick), 'tile'
    (a small sloped roof; `slate`: of flat slates) or 'cap' (a stone on the parapet)."""
    kind, high, deep = q["kind"], q.get("high", 0.6), q.get("deep", 0.4)
    mats = w.mats | {"c": paint(q["color"], q.get("mat")) if "color" in q else w.mats["trim"]}
    w = Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], mats)
    if kind == "cap":
        w.slab(-0.03, w.len + 0.03, top - 0.05, top + 0.1, 0.06, "c", back=-0.34)
    elif kind == "corbel":
        n = q.get("rows", 4)
        for k in range(n):
            z = top - high + high * k / n
            w.slab(0, w.len, z, z + high / n, deep * (k + 1) / n, "c" if "color" in q else "wall")
        w.slab(0, w.len, top, top + 0.08, deep + 0.04, "trim", back=-0.34)
    elif kind == "tile":
        a = [w.at(-0.1, top - high, deep), w.at(w.len + 0.1, top - high, deep),
             w.at(w.len + 0.1, top, 0), w.at(-0.1, top, 0)]  # fmt: skip
        kind = "shingle" if q.get("slate") else "rooftile"
        w.m.poly(a, (kind, w.mats["c"][1].replace("trim", "roof"), w.mats["c"][2]))
        w.slab(-0.1, w.len + 0.1, top - high - 0.1, top - high, deep, "trim")
    else:
        w.slab(-deep * 0.6, w.len + deep * 0.6, top - high * 0.35, top + 0.05, deep, "c", back=-0.3)
        w.slab(0, w.len, top - high, top - high * 0.35, deep * 0.35, "c")
        step = {"bracket": q.get("step", 1.1), "dentil": 0.32}.get(kind)
        if step and detail:
            n, half = max(2, round(w.len / step)), 0.09 if kind == "bracket" else 0.07
            low = top - high * (1.15 if kind == "bracket" else 0.6)
            for k in range(n if detail > 1 or kind == "bracket" else 0):
                s = w.len * (k + 0.5) / n
                w.slab(s - half, s + half, low, top - high * 0.35, deep * 0.8, "c", back=deep * 0.3)


def flutes(w, s, half, z0, z1, q):
    """The grooves of a pilaster, `flutes` of them, between its foot and its head."""
    n, out, tone = q["flutes"], q.get("out", 0.12), w.mats["wall"][2]
    dark = "#" + "".join(f"{int(tone[i : i + 2], 16) * 7 // 10:02x}" for i in (1, 3, 5))
    w.mats = w.mats | {"groove": paint(dark)}
    w.slab(s - half - 0.05, s + half + 0.05, z0, z0 + 0.2, out + 0.05, "wall")
    w.slab(s - half - 0.05, s + half + 0.05, z1 - 0.2, z1, out + 0.05, "wall")
    for k in range(n):
        t, wide = s - half + 2 * half * (k + 0.5) / n, half * 0.45 / n
        w.flat(t - wide, t + wide, z0 + 0.3, z1 - 0.28, "groove", out + 0.006)


def pediment(w, q, s, top):
    """A curved pediment, broken in its middle, round `s` of the wall: `wide`, `high`, `deep`,
    `gap` (the open share of it), a round medallion `disc` metres wide in the gap and a moulding
    under it. `top`: where its curve would close."""
    half, high, deep = q.get("wide", 3.0) / 2, q.get("high", 0.6), q.get("deep", 0.25)
    mats = w.mats | {"c": paint(q["color"], q.get("mat")) if "color" in q else w.mats["trim"]}
    w = Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], mats)
    thick = min(0.16, high * 0.3)
    foot, rise = top - high + thick, high - 2 * thick
    w.slab(s - half, s + half, foot - thick, foot, deep, "c")
    big = (half * half + rise * rise) / (2 * rise)  # the circle through both ends and the top
    curve = lambda t: foot + rise - big + math.sqrt(big * big - t * t)  # noqa: E731
    put, at, n, end = lambda *p: w.m.poly(list(p), mats["c"]), w.at, 6, half * q.get("gap", 0.25)
    for way in (-1, 1):
        ts = sorted(way * (end + (half - end) * k / n) for k in range(n + 1))
        for t, u in zip(ts, ts[1:], strict=False):
            a, b, y, z = s + t, s + u, curve(t), curve(u)
            put(at(a, y, deep), at(b, z, deep), at(b, z + thick, deep), at(a, y + thick, deep))
            put(at(a, y + thick, deep), at(b, z + thick, deep), at(b, z + thick), at(a, y + thick))
            put(at(a, y), at(b, z), at(b, z, deep), at(a, y, deep))
        for t, turn in ((ts[0], 1), (ts[-1], -1)):
            a, y = s + t, curve(t)
            put(*[at(a, y), at(a, y, deep), at(a, y + thick, deep), at(a, y + thick)][::turn])
    if q.get("disc"):
        r, z = q["disc"] / 2, foot + rise / 2 + thick / 2
        ring = [(math.cos(math.tau * k / 14), math.sin(math.tau * k / 14)) for k in range(14)]
        for big, out in ((r, deep * 0.6), (r * 0.72, deep * 0.6 + 0.04)):
            put(*[at(s + big * x, z + big * y, out) for x, y in ring])


def cut(line, end):
    """What a line of (place, height) has between 0 and `end`, with the heights where it is cut."""
    out = []
    for (a, ha), (b, hb) in zip(line, line[1:], strict=False):
        if b < 0 or a > end or b < a:
            continue
        at = lambda s, a=a, b=b, ha=ha, hb=hb: ha + (hb - ha) * (s - a) / (b - a)  # noqa: E731
        for q in ((a, ha) if a >= 0 else (0.0, at(0.0)), (b, hb) if b <= end else (end, at(end))):
            if not out or q != out[-1]:
                out.append(q)
    return out


def gable(w, q, lo, hi, top):
    """The outline of a parapet over the roof: `line`, [(share of the side, metres)]."""
    line = [(lo + (hi - lo) * at, h) for at, h in q["line"]]
    mats = w.mats | ({"wall": material(*q["wall"])} if "wall" in q else {})
    w = Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], mats)
    line = cut(line, w.len)
    if len(line) < 2:
        return
    for (a, ha), (b, hb) in zip(line, line[1:], strict=False):
        if b - a < 0.02 or max(ha, hb) < 0.02:
            continue
        put, at = w.m.poly, w.at
        put([at(a, top), at(b, top), at(b, top + hb), at(a, top + ha)], w.mats["wall"])
        put([at(b, top, -0.3), at(a, top, -0.3), at(a, top + ha, -0.3), at(b, top + hb, -0.3)],
            w.mats["wall"])  # fmt: skip
        put([at(a, top + ha, 0.06), at(b, top + hb, 0.06), at(b, top + hb, -0.34),
             at(a, top + ha, -0.34)], w.mats["trim"])  # fmt: skip
        put([at(a, top + ha - 0.12, 0.05), at(b, top + hb - 0.12, 0.05), at(b, top + hb, 0.05),
             at(a, top + ha, 0.05)], w.mats["trim"])  # fmt: skip
    for (s, h), way in ((line[0], 1), (line[-1], -1)):
        ends = [w.at(s, top, -0.3), w.at(s, top), w.at(s, top + h), w.at(s, top + h, -0.3)]
        w.m.poly(ends[::way], w.mats["wall"])


def storefront(w, a, b, z0, z1, q, detail):
    """One shop from a to b: `doors` (`leaves`: 2 for double doors) and `stairs` (shares of the
    shop; a stair's door is solid), `pane`, `base` (the wall under the glass) and its height
    `sill`, `head` (where the glass ends), `frame`, `sign` {color, high, z, text, ink, light},
    `awning` {color, kind, deep, high}, `recess` (how deep the doors lie), `shutter` (rolled
    down), `wall` (its own piers)."""
    mats = w.mats | {"frame": paint(q.get("frame", "#3a3d40"), "metal")}
    if "wall" in q:
        mats["wall"] = material(*q["wall"])
    mats["base"] = material(*q["base"]) if "base" in q else mats["wall"]
    f = Wall(w.m, w.at(a, 0)[:2], w.at(b, 0)[:2], mats)
    wide, sill = f.len, q.get("sill", 0.5)
    head = min(z0 + q.get("head", 2.75), z1 - 0.35)
    pier, deep, back = q.get("pier", 0.25), 0.12, q.get("recess", 0.0)
    pier = min(pier, max((wide - 1.0) / 2, 0.02))  # a narrow front keeps its door, not its piers
    half = 0.85 if q.get("leaves") == 2 and wide > 1.8 + 2 * pier else 0.5
    half = min(half, wide / 2 - pier)
    doors = [(wide * at, half, "door") for at in q.get("doors", [0.5])]
    doors += [(wide * at, min(half, 0.5), "stair") for at in q.get("stairs", [])]
    f.flat(0, wide, head, z1, "wall")
    end, runs = pier, []
    f.flat(0, pier, z0, head, "wall")
    f.flat(wide - pier, wide, z0, head, "wall")
    for s, half, kind in sorted(doors):
        s = min(max(s, pier + half), wide - pier - half)
        if s - half < end - 0.01:
            continue
        runs.append((end, s - half))
        entry(f, s - half, s + half, z0, head, kind, back if kind == "door" else 0.1, deep)
        end = s + half
    runs.append((end, wide - pier))
    for c, d in runs:
        if d - c < 0.05:
            continue
        if d - c < 0.35 or q.get("closed"):
            f.flat(c, d, z0, head, "wall")
            continue
        f.flat(c, d, z0, z0 + sill, "base")
        f.opening(c, d, z0 + sill, head, deep, "pane", "wall", False, min(detail, 1))
        n = max(1, round((d - c) / q.get("pane", 1.7)))
        for k in range(n + 1 if detail else 0):
            s = min(max(c + (d - c) * k / n, c + 0.03), d - 0.03)
            f.flat(s - 0.03, s + 0.03, z0 + sill, head, "frame", -deep + 0.02)
        if q.get("transom") and detail:
            z = head - q["transom"]
            f.flat(c, d, z - 0.03, z + 0.03, "frame", -deep + 0.02)
        if q.get("shutter"):
            f.flat(c, d, z0 + sill, head, "sill", -0.02)
    sign, awning = q.get("sign"), q.get("awning")
    if sign:
        band(f, sign, z0, head, z1, pier, detail)
    if awning:
        shade(f, awning, z0, head + (0.08 if sign else awning.get("high", 0.9) * 0.55), pier)


def entry(f, a, b, z0, head, kind, back, deep):
    """A door in a storefront, `back` metres behind the glass, with its light over it."""
    at, put = f.at, lambda mat, *p: f.m.poly(list(p), f.mats[mat])
    o, top = -(deep + back), z0 + 2.15
    put("glass", at(a, z0, 0), at(a, z0, o), at(a, head, o), at(a, head, 0))
    put("glass", at(b, z0, o), at(b, z0, 0), at(b, head, 0), at(b, head, o))
    put("trim", at(a, head, o), at(b, head, o), at(b, head, 0), at(a, head, 0))
    put("base", at(a, z0 + 0.02, 0), at(b, z0 + 0.02, 0), at(b, z0 + 0.02, o), at(a, z0 + 0.02, o))
    if kind == "stair":
        f.flat(a, b, z0, top, "door", o)
    else:
        f.flat(a, b, z0, top, "glass", o)
        sides.leaves(f, a, b, z0, top, 2 if b - a > 1.5 else 1, o + 0.02, "frame", 0.09, 0.25)
    f.flat(a, b, top, head, "glass", o)
    f.flat(a, b, top - 0.03, top + 0.04, "frame", o + 0.03)


def band(f, sign, z0, head, z1, pier, detail):
    """The sign over a shop: its words where they are known, else the trade that the map has there
    or a worn face (`letters.fill`); `text: ""` keeps a board without words that is so in the
    street."""
    board = sign.get("color", "#3a3a3c")
    f.mats = f.mats | {"sign": paint(board, "metal"),
                       "ink": paint(sign.get("ink", ink(board)), "metal"),
                       "worn": paint(mixed(board, ink(board), 0.08), "metal")}  # fmt: skip
    z = z0 + sign["z"] if "z" in sign else head + 0.1
    high = min(sign.get("high", 0.7), z1 - z - 0.02)
    lo, hi = pier * 0.5, f.len - pier * 0.5
    a, b = (lo + (hi - lo) * sign.get(k, d) for k, d in (("from", 0), ("to", 1)))
    if high < 0.15:
        return
    f.slab(a, b, z, z + high, sign.get("out", 0.12), "sign")
    text = sign.get("text")
    if detail and (text or text is None and high >= 0.3):
        letters.fill(f, a, b, z, z + high, "ink", sign.get("out", 0.12) + 0.015, text)


def shade(f, q, z0, top, pier):
    """An awning: 'slope', 'round' (a barrel) or 'box'; `stripe`: a second colour, in upright
    stripes `step` wide, the first at both ends."""
    cloth = paint(q.get("color", "#2f4f3a"), "plaster")
    f.mats = f.mats | {"cloth": cloth, "stripe": paint(q.get("stripe", "#ffffff"), "plaster")}
    a, b = (f.len * q.get(k, d) for k, d in (("from", 0), ("to", 1)))
    a, b = max(a, pier * 0.5), min(b, f.len - pier * 0.5)
    deep, high = q.get("deep", 1.1), q.get("high", 0.9)
    top = z0 + q["z"] if "z" in q else top
    kind = q.get("kind", "slope")
    line = {"slope": [(0, top), (deep, top - high), (deep, top - high - 0.22)],
            "box": [(0, top), (deep, top), (deep, top - high)],
            "round": [(deep * math.sin(t), top - high * (1 - math.cos(t)))
                      for t in (math.pi / 2 * k / 4 for k in range(5))]}[kind]  # fmt: skip
    n = 2 * max(1, round((b - a) / q.get("step", 0.3) / 2)) + 1 if "stripe" in q else 1
    for (o0, za), (o1, zb) in zip(line, line[1:], strict=False):
        for k in range(n):
            c, d = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
            p = [f.at(c, zb, o1), f.at(d, zb, o1), f.at(d, za, o0), f.at(c, za, o0)]
            f.m.poly(p, f.mats["stripe" if k % 2 else "cloth"])
            f.m.poly(p[::-1], f.mats["stripe" if k % 2 else "cloth"])
    for s, way in ((a, 1), (b, -1)):
        end = [f.at(s, z, o) for o, z in line] + [f.at(s, line[-1][1], 0)]
        for ring in (end, end[::-1]):
            f.m.poly(ring, f.mats["cloth"])
        del way
