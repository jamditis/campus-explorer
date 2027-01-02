"""Walls of city buildings with real openings: bays, floors, reveals, glass, piers, storefronts and
cornices. Pure: no numpy, no shapely (tests/py/test_town_facade.py).

A wall is one edge of an outline (anticlockwise), so its outside is to the right of a -> b. All
openings of a wall come from a style:

  bay       metres of wall for one window (or one group of `group` windows)
  win       (width, height) of a window
  sill      metres from a floor to its windows
  group     windows side by side in a bay, 0.25 m apart
  reveal    how deep the glass lies in the wall
  pier      (width, depth) of a pier between two bays, proud of the wall; None for none
  bands     True for a string course at every floor line
  cornice   (height, depth) of the cornice; None for none
  arch      True for round heads on the top floor
  glazing   'sash' (a mullion and a meeting rail), 'pane' (nothing) or 'grid' (steel sash)
  shop      True for storefronts on the ground floor of a street side
  curtain   True for a glass wall: mullions and floor bands on glass, no wall between
"""

import math

STYLE = {
    "bay": 3.6, "win": (1.3, 1.9), "sill": 0.8, "group": 1, "reveal": 0.18, "pier": None,
    "bands": False, "cornice": (0.7, 0.45), "arch": False, "glazing": "sash", "shop": True,
    "curtain": False, "sills": False, "parapet": 0.9, "base": None, "storey": 3.7,
}  # fmt: skip


SHALLOW = 0.085  # metres: how deep a part is whose underside is not drawn


def floors_of(low, high, base, storey, count=None):
    """Floor levels from the ground to the parapet's foot: the ground floor is `base` high, the
    others share the rest evenly. `count`: the number of floors, when it is known."""
    rest = high - low - base
    n = max(0, (count - 1) if count else round(rest / storey))
    if rest < 2.3:
        n = 0
    return [low, *(low + base + rest * i / n for i in range(n))] if n else [low]


def bays_of(length, bay, margin=0.5):
    """Middles of the bays along a wall and their width: whole bays, the same margin at both
    ends."""
    n = int((length - 2 * margin) / bay + 0.35)
    if n < 1:
        return [], 0.0
    w = (length - 2 * margin) / n
    return [margin + w * (i + 0.5) for i in range(n)], w


class Wall:
    """One wall in its own frame: s along it, z up, `out` metres in front of it."""

    def __init__(self, mesh, a, b, mats):
        self.m, self.a, self.mats = mesh, a, mats
        self.len = math.dist(a, b)
        self.u = ((b[0] - a[0]) / self.len, (b[1] - a[1]) / self.len)
        self.n = (self.u[1], -self.u[0])

    def at(self, s, z, out=0.0):
        a, u, n = self.a, self.u, self.n
        return (a[0] + u[0] * s + n[0] * out, a[1] + u[1] * s + n[1] * out, z)

    def flat(self, s0, s1, z0, z1, mat, out=0.0):
        if s1 - s0 > 1e-3 and z1 - z0 > 1e-3:
            if mat == "garage" and s1 - s0 > 2 and z1 - z0 > 1.8 and hasattr(self.m, "gates"):
                self.m.gates.append((self.at((s0 + s1) / 2, z0), self.n, s1 - s0))
            self.m.poly(
                [self.at(s0, z0, out), self.at(s1, z0, out), self.at(s1, z1, out),
                 self.at(s0, z1, out)], self.mats[mat],
            )  # fmt: skip

    def slab(self, s0, s1, z0, z1, out, mat, back=0.0, ends=True, under=True):
        """A box in front of the wall: front, top, underside and both ends. A sill or a casing has
        no underside: over so little depth nobody sees it, and a town has 100,000 of them."""
        self.flat(s0, s1, z0, z1, mat, out)
        at, put = self.at, lambda *p: self.m.poly(list(p), self.mats[mat])
        put(at(s0, z1, out), at(s1, z1, out), at(s1, z1, back), at(s0, z1, back))
        if under and out - back > SHALLOW:
            put(at(s0, z0, back), at(s1, z0, back), at(s1, z0, out), at(s0, z0, out))
        if ends:
            put(at(s0, z0, back), at(s0, z0, out), at(s0, z1, out), at(s0, z1, back))
            put(at(s1, z0, out), at(s1, z0, back), at(s1, z1, back), at(s1, z1, out))

    def opening(self, s0, s1, z0, z1, depth, glazing, wall="wall", arch=False, detail=2):
        """The reveals and the glass of one window; the wall round it is the caller's."""
        at, put = self.at, lambda mat, *p: self.m.poly(list(p), self.mats[mat])
        top = z1 - (s1 - s0) / 2 if arch else z1
        if detail:
            put(wall, at(s0, z0), at(s0, z0, -depth), at(s0, top, -depth), at(s0, top))
            put(wall, at(s1, z0, -depth), at(s1, z0), at(s1, top), at(s1, top, -depth))
            put("trim", at(s0, z0), at(s1, z0), at(s1, z0, -depth), at(s0, z0, -depth))
            if not arch:
                put(wall, at(s0, z1, -depth), at(s1, z1, -depth), at(s1, z1), at(s0, z1))
        if arch:
            r, c = (s1 - s0) / 2, (s0 + s1) / 2
            arc = [(c + r * math.cos(t), top + r * math.sin(t))
                   for t in (math.pi * k / 8 for k in range(9))]  # fmt: skip
            put(
                "glass", at(s0, z0, -depth), at(s1, z0, -depth), *(at(s, z, -depth) for s, z in arc)
            )
            for (sa, za), (sb, zb) in zip(arc, arc[1:], strict=False):
                put(wall, at(sa, za, -depth), at(sa, za), at(sb, zb), at(sb, zb, -depth))
                corner = (s1, z1) if (sa + sb) / 2 > c else (s0, z1)
                put(wall, at(sa, za), at(*corner), at(sb, zb))
            put(wall, at(s0, z1), at(c, z1), at(s1, z1))
        else:
            self.flat(s0, s1, z0, z1, "glass", -depth)
        if detail < 2 or glazing == "pane":
            return
        f, o, mid = 0.05, -depth + 0.03, (s0 + s1) / 2
        if glazing == "sash":
            self.flat(s0, s1, (z0 + top) / 2 - f / 2, (z0 + top) / 2 + f / 2, "frame", o)
            if s1 - s0 > 1.5:
                self.flat(mid - f / 2, mid + f / 2, z0, z1, "frame", o)
        elif glazing == "grid":
            n = max(2, round((s1 - s0) / 0.9))
            for k in range(1, n):
                s = s0 + (s1 - s0) * k / n
                self.flat(s - 0.02, s + 0.02, z0, top, "frame", o)
            rows = max(2, round((z1 - z0) / 0.9))
            for k in range(1, rows):
                z = z0 + (z1 - z0) * k / rows
                self.flat(s0, s1, z - 0.02, z + 0.02, "frame", o)
        for sa, sb in ((s0, s0 + f), (s1 - f, s1)):
            self.flat(sa, sb, z0, top, "frame", o)

    def row(self, z0, z1, holes, detail, depth, glazing, arch=False, wall="wall"):
        """A strip of wall from z0 to z1 with `holes` [(s0, s1, h0, h1)] from left to right; a hole
        can say itself, as a fifth, whether it has a round head."""
        if not holes:
            self.flat(0, self.len, z0, z1, wall)
            return
        if len({h[2:] for h in holes}) > 1:  # a door among windows: each with its own heights
            s = 0.0
            for a, b, h0, h1, *own in holes:
                self.flat(s, a, z0, z1, wall)
                self.flat(a, b, z0, h0, wall)
                self.flat(a, b, h1, z1, wall)
                self.opening(a, b, h0, h1, depth, glazing, wall, own[0] if own else arch, detail)
                s = b
            self.flat(s, self.len, z0, z1, wall)
            return
        h0, h1, *own = holes[0][2:]
        arch = own[0] if own else arch
        self.flat(0, self.len, z0, h0, wall)
        self.flat(0, self.len, h1, z1, wall)
        s = 0.0
        for a, b, *_ in holes:
            self.flat(s, a, h0, h1, wall)
            self.opening(a, b, h0, h1, depth, glazing, wall, arch, detail)
            s = b
        self.flat(s, self.len, h0, h1, wall)


def shopfront(w, z0, z1, detail):
    """The ground floor of a street side: glass between piers, a door in every third bay, a sign
    band over it."""
    mids, bw = bays_of(w.len, 4.6, 0.35)
    if not mids or z1 - z0 < 2.8:
        w.flat(0, w.len, z0, z1, "wall")
        return
    head = z1 - min(1.1, (z1 - z0) * 0.24)
    holes = [(s - bw / 2 + 0.28, s + bw / 2 - 0.28, z0 + 0.45, head) for s in mids]
    w.row(z0, z1, holes, min(detail, 1), 0.3, "pane", wall="base")
    for k, (a, b, h0, h1) in enumerate(holes):
        if detail < 2:
            continue
        o, mid = -0.26, (a + b) / 2
        w.flat(a, b, h1 - 0.7, h1 - 0.62, "frame", o)
        for s in (a + 0.03, (a + mid) / 2, mid, (b + mid) / 2, b - 0.03):
            w.flat(s - 0.03, s + 0.03, h0, h1, "frame", o)
        if k % 3 == 1:  # the door: a dark leaf down to the pavement in front of the low wall
            w.flat(mid - 0.95, mid + 0.95, z0, h0, "frame", 0.01)
    w.slab(0.2, w.len - 0.2, head + 0.12, z1 - 0.12, 0.12, "sign")
    if detail > 1 and w.len > 2.5 and "ink" in w.mats:
        boards(w, head + 0.12, z1 - 0.12)


def boards(w, z0, z1):
    """Words on the sign band of a row of shops, one for about every 11 m."""
    import letters  # only here: it needs shapely

    n = max(1, round(w.len / 11))
    for k in range(n):
        s = w.len * (k + 0.5) / n
        letters.fill(w, s - 0.42 * w.len / n, s + 0.42 * w.len / n, z0, z1, "ink", 0.135)


def curtain(w, levels, top, detail, style):
    """A glass wall: a pane for each bay and floor, floor bands and mullions on it."""
    mids, bw = bays_of(w.len, style["bay"], 0.1)
    if not mids:
        w.flat(0, w.len, levels[0], top, "wall")
        return
    for z0, z1 in zip(levels, [*levels[1:], top], strict=True):
        band = 0.0 if z0 == levels[0] else min(0.9, (z1 - z0) * 0.24)
        w.flat(0, w.len, z0, z0 + band, "wall", 0.02)
        for s in mids:
            w.flat(s - bw / 2, s + bw / 2, z0 + band, z1, "glass")
    if detail:
        for s in [0.05, *(m + bw / 2 for m in mids)]:
            w.slab(s - 0.05, s + 0.05, levels[0], top, 0.14, "frame", under=False)


def wall(mesh, a, b, low, high, mats, style, side="street", near=2, floors=None, party=None):
    """One wall from the ground `low` to the parapet's top `high`.

    `side`: 'street' (all openings), 'back' (plain windows, no storefront, no cornice) or 'party'
    (against a neighbour that reaches up to `party`: nothing under it). `near`: 2 beside the walk
    (window frames up to 16 m), 1 without frames, 0 glass flat on the wall for what is far away.
    """
    detail = near
    st = STYLE | style
    w = Wall(mesh, a, b, mats)
    if w.len < 0.05 or high - low < 0.3:
        return
    if side == "party" and party is not None and party > high - 3:
        w.flat(0, w.len, low, high, "wall")
        return
    roof = high - st["parapet"]
    shop = st["shop"] and side == "street"
    base = st["base"] or (4.6 if st["shop"] and roof - low > 7 else st["storey"])
    levels = floors_of(low, roof, base, st["storey"], floors)
    if st["curtain"] and side != "party":
        curtain(w, levels, high, detail, st)
        return
    mids, bw = bays_of(w.len, st["bay"])
    g, (ww, wh) = st["group"], st["win"]
    half = (g * ww + (g - 1) * 0.25) / 2
    if half * 2 > bw - 0.35:  # a narrow wall takes what fits
        half = max(0.0, (bw - 0.35) / 2)
        ww = (half * 2 - (g - 1) * 0.25) / g
    tops = [*levels[1:], roof]
    for k, (z0, z1) in enumerate(zip(levels, tops, strict=True)):
        if k == 0 and shop:
            shopfront(w, z0, z1, detail)
            continue
        detail = near if z0 - low < 16 else min(near, 1)
        blind = side == "party" and party is not None and z0 < party + 0.5
        h0 = z0 + (st["sill"] if k or not st["shop"] else 1.2)
        h1 = min(h0 + wh, z1 - 0.3)
        holes = [] if blind or ww < 0.45 or h1 - h0 < 0.6 else [
            (s - half + i * (ww + 0.25), s - half + i * (ww + 0.25) + ww, h0, h1)
            for s in mids for i in range(g)
        ]  # fmt: skip
        arch = st["arch"] and side == "street" and k == len(levels) - 1 and k > 0
        if detail == 0 and holes:
            w.flat(0, w.len, z0, z1, "wall")
            for s0, s1, a0, a1 in holes:
                w.flat(s0, s1, a0, a1, "glass", 0.04)
        else:
            w.row(z0, z1, holes, detail, st["reveal"], st["glazing"], arch)
            for s0, s1, a0, a1 in holes if st["sills"] and detail > 1 else []:
                w.slab(s0 - 0.08, s1 + 0.08, a0 - 0.13, a0, 0.07, "trim")
                w.flat(s0 - 0.08, s1 + 0.08, a1, a1 + 0.2, "trim", 0.02)
        if st["bands"] and k and detail and side == "street":
            w.slab(0, w.len, z0 - 0.12, z0 + 0.12, 0.1, "trim", ends=False)
    detail = near
    w.flat(0, w.len, roof, high, "wall")
    if side != "street":
        return
    if st["pier"] and detail and mids:
        pw, pd = st["pier"]
        foot = tops[0] if shop else low
        for s in [mids[0] - bw / 2, *(m + bw / 2 for m in mids)]:
            s0, s1 = max(0.0, s - pw / 2), min(w.len, s + pw / 2)
            w.slab(s0, s1, foot, roof, pd, "wall", under=foot > low)
    if st["cornice"]:
        ch, cd = st["cornice"]
        w.slab(-cd, w.len + cd, high - ch, high + 0.05, cd, "trim", back=-0.3)
        if detail:
            w.slab(-cd * 0.5, w.len + cd * 0.5, high - ch - 0.3, high - ch, cd * 0.5, "trim")
