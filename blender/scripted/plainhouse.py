"""A plain house from a short plan: closed blocks with a roof each, rows of windows, doors, a
porch, dormers, chimneys and a garage door, in some 250 triangles. Pure; faces look out.

A plan stands in an area's `buildings` with the style `plain_house` (README, "Plain houses"). Its
`frame` has its `origin` in the model and the way `toward` which s runs: to the right for who looks
at the front. u runs into the house, z is the model's height. The numbers of a block are those that
a scan from the air gives: `s` and `u` are the edges of its roof, `eaves` and `ridge` the heights of
the roof's upper side there. The walls stand `over` inside the edges."""

import math

SLAB = 0.16  # m, upright, from a roof's upper side to its underside
BASE = 0.35  # m of masonry above the ground at least
UNDER = 0.2  # m that the masonry ends under the ground floor, also where a slope shows more of it
SUNK = 0.5  # m that the walls go on below the ground, if the plan gives no `sunk` for a slope
STOREY = 2.75  # m from floor to floor
LIFT = 0.6  # m, the ground floor over the ground
FOOT = "_foundation_UNVERIFIED"
OVER = (0.35, 0.25)  # m, the roof before the wall at the eaves and at the gables
WINDOW = {"wide": 1.05, "high": 1.5, "sill": 0.75}  # m, with the frame; the sill over the floor
APART = {"front": 3.4, "right": 6.0, "back": 5.0, "left": 6.0}  # m from window to window
MOST = 10  # windows a house gets by itself: those of the front first, then the sides, then the back
FRAME, PROUD, BACK = 0.1, 0.04, 0.01  # m: a frame's width, how far it stands out, how deep it sits
TIMBER = 0.03  # m that the boards of a timber frame stand out of the plaster
DOOR = (1.15, 2.15)  # m, with the frame
GARAGE = (2.7, 2.25)
RISE, TREAD, LANDING = 0.18, 0.28, 1.0
POST = 0.14
FACES = ("front", "right", "back", "left")

# {key: (kind, name, colour, roughness, metal)}: most are those of the houses on Normal Avenue
# (avenuehouses/materials.py), so that a street of houses adds few materials to a tile.
MATERIALS = {
    "white": ("plaster", "avenue_white_siding", "#e3e5e2", 0.8, 0),
    "pale_blue": ("plaster", "avenue_38_siding", "#c2cdcf", 0.8, 0),
    "cream": ("plaster", "avenue_cream_siding", "#d9d6c4", 0.85, 0),
    "beige": ("plaster", "avenue_42_siding", "#d2b9a2", 0.85, 0),
    "slate_blue": ("plaster", "avenue_18_siding", "#5d7384", 0.8, 0),
    "red_brown": ("plaster", "avenue_14_shingles", "#8a5848", 0.9, 0),
    "grey_siding": ("plaster", "house_grey_siding", "#8b8c8f", 0.8, 0),
    "dark_brick": ("brick", "house_dark_brick", "#5a4238", 0.9, 0),
    "tan_brick": ("brick", "house_tan_brick", "#a5835f", 0.9, 0),
    "brown_brick": ("brick", "house_brown_brick", "#83604a", 0.9, 0),
    "red_brick": ("brick", "avenue_red_brick", "#7d4a3b", 0.9, 0),
    "trim": ("plaster", "avenue_white_boards", "#eceeea", 0.7, 0),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "door": ("metal", "avenue_dark_door", "#3b4147", 0.5, 0),
    "red_door": ("metal", "avenue_red_brown_door", "#7a2e28", 0.5, 0),
    "white_door": ("metal", "avenue_white_door", "#dfe1de", 0.5, 0),
    "base": ("concrete", "avenue_foundation", "#9c9a92", 0.95, 0),
    # as "base", but a wall by its name: the site build takes flat concrete for paving, and the
    # underside of a foundation is none (tools/web-export/pave.mjs)
    "foundation": ("concrete", "avenue_foundation_wall", "#9c9a92", 0.95, 0),
    "roof_dark_grey": ("plaster", "avenue_roof_dark_grey", "#3d4242", 0.95, 0),
    "roof_mid_grey": ("plaster", "avenue_roof_mid_grey", "#5f6365", 0.95, 0),
    "roof_brown_grey": ("plaster", "avenue_roof_brown_grey", "#756e62", 0.95, 0),
    "roof_grey": ("plaster", "avenue_roof_grey", "#858b85", 0.95, 0),
    "roof_brown": ("plaster", "avenue_roof_brown", "#5b4a42", 0.95, 0),
    "flat_roof": ("rubber", "avenue_flat_roof", "#55585a", 0.95, 0),
}


BLOCK = "s u along roof eaves ridge peak bends ends deck over foot face pane posts level floor"
KEYS = {  # what a block, a door and a chimney may tell
    "blocks": {*BLOCK.split(), "cover", "wall", "windows"},
    "doors": set("face block at size z kind leaf porch steps ground".split()),
    "chimneys": set("at size foot top wall".split()),
    "rounds": set("at r top foot bands core cover".split()),
    "timbers": set("face block boards".split()),
}


def on(line, v):
    """The height at `v` of a line of (v, z) from left to right."""
    for (a, za), (b, zb) in zip(line, line[1:], strict=False):
        if v <= b or (b, zb) == tuple(line[-1]):
            return za + (zb - za) * (v - a) / (b - a)
    raise ValueError("a roof needs two points at least")


class Block:
    """One part of a house under one roof. `over` and `along` are filled in, and `line` is the
    roof's upper side across its ridge."""

    def __init__(self, plan, house):
        self.plan, self.s, self.u = plan, tuple(plan["s"]), tuple(plan["u"])
        if self.s[0] >= self.s[1] or self.u[0] >= self.u[1]:
            raise ValueError(f"a block's s and u run from the lower to the higher edge: {plan}")
        self.kind = plan.get("roof", "gable")
        self.along = plan.get("along", "s")
        self.over = plan.get("over", (0.05, 0.05) if self.kind == "flat" else OVER)
        self.foot = plan.get("foot", house["foot"])
        self.sunk = self.foot - house.get("sunk", SUNK)
        self.v = self.u if self.along == "s" else self.s  # across the ridge
        self.w = self.s if self.along == "s" else self.u  # along it
        v0, v1 = self.v
        low = plan["eaves"] if isinstance(plan["eaves"], list) else [plan["eaves"]] * 2
        if self.kind in ("flat", "shed"):
            self.line = [(v0, low[0]), (v1, low[1])]
        else:
            peak = plan.get("peak", (v0 + v1) / 2)
            bends = [
                tuple(p) for p in plan.get("bends", ())
            ]  # a roof with a kink: gambrel, saltbox
            self.line = sorted([(v0, low[0]), *bends, (peak, plan["ridge"]), (v1, low[1])])
        if self.kind == "hip":  # the ridge's ends; as far in as the eaves are out, if not told
            reach = [(v1 - v0) / 2] * 2
            self.ends = plan.get("ends", [self.w[0] + reach[0], self.w[1] - reach[1]])
            self.deck = plan.get("deck", [self.line[1][0]] * 2)  # a flat top in a ridge's place

    def walls(self):
        """((s0, s1), (u0, u1)) of the walls."""
        eave, gable = self.over
        v = (self.v[0] + eave, self.v[1] - eave)
        w = (self.w[0] + (eave if self.kind == "hip" else gable), self.w[1] - gable)
        if self.kind == "hip":
            w = (w[0], self.w[1] - eave)
        return (w, v) if self.along == "s" else (v, w)

    def at(self, w, v, z):
        return (w, v, z) if self.along == "s" else (v, w, z)

    def height(self, s, u):
        """The roof's upper side over a point of the plan, or None beside it."""
        if not (self.s[0] <= s <= self.s[1] and self.u[0] <= u <= self.u[1]):
            return None
        w, v = (s, u) if self.along == "s" else (u, s)
        z = on(self.line, v)
        if self.kind == "hip":
            (w0, w1), (e0, e1), (d0, d1) = self.w, self.ends, self.deck
            (v0, low), (_, ridge), (v1, _) = self.line
            up = (
                (w - w0) / (e0 - w0),
                (w1 - w) / (w1 - e1),
                (v - v0) / (d0 - v0),
                (v1 - v) / (v1 - d1),
            )
            z = low + (ridge - low) * min(1, *up)
        return z

    def wall_top(self, face, a):
        """The height where the wall of one face ends at its place `a` (s or u)."""
        (s0, s1), (u0, u1) = self.walls()
        s, u = {"front": (a, u0), "back": (a, u1), "left": (s0, a), "right": (s1, a)}[face]
        return self.height(s, u) - SLAB


def extruded(profile, w, at, keys):
    """A closed solid: the ring `profile` of (v, z) between two places w; `keys` gives a material
    to each of its sides, then to its two ends. `at(w, v, z)` is the point."""
    turned = at(1, 0, 0) != (1, 0, 0)  # the ridge runs along u: the mirror image
    n, (w0, w1) = len(profile), w
    faces = [(keys[-1], [at(w1, *p) for p in profile])]
    faces.append((keys[-1], [at(w0, *p) for p in reversed(profile)]))
    for i in range(n):
        p, q = profile[i], profile[(i + 1) % n]
        faces.append((keys[i], [at(w0, *p), at(w0, *q), at(w1, *q), at(w1, *p)]))
    return [(k, ring[::-1] if turned else ring) for k, ring in faces]


def box(s, u, z, key):
    """A closed box."""
    ring = [(u[0], z[0]), (u[1], z[0]), (u[1], z[1]), (u[0], z[1])]
    return extruded(ring, s, lambda w, v, h: (w, v, h), [key] * 5)


def slab(block, roof, trim):
    """The roof as one closed sheet: `roof` above, boards at its edges and below."""
    top = block.line
    if block.kind != "hip":
        ring = [(v, z - SLAB) for v, z in top] + top[::-1]
        n = len(top)
        keys = [trim] * n + [roof] * (n - 1) + [trim, trim]
        return extruded(ring, block.w, block.at, keys)
    (v0, z0), (_, ridge), (v1, _) = top
    (w0, w1), (e0, e1), (d0, d1) = block.w, block.ends, block.deck
    if e1 - e0 < 0.05:  # a pyramid
        e0 = e1 = (e0 + e1) / 2
    low = [(w0, v0, z0), (w1, v0, z0), (w1, v1, z0), (w0, v1, z0)]
    high = [(e0, d0, ridge), (e1, d0, ridge), (e1, d1, ridge), (e0, d1, ridge)]
    rings = [[low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]] for i in range(4)] + [high]
    faces = [[p for i, p in enumerate(f) if p != f[i - 1]] for f in rings]
    faces = [(roof, f) for f in faces if len(set(f)) > 2]
    under = [(w, v, z - SLAB) for w, v, z in low]
    faces += [
        (trim, [under[i], under[(i + 1) % 4], low[(i + 1) % 4], low[i]]) for i in range(4)
    ] + [(trim, under[::-1])]
    turned = block.along == "u"
    return [(k, [block.at(*p) for p in (ring[::-1] if turned else ring)]) for k, ring in faces]


def body(block, wall, base, floor):
    """The walls of a block up into its roof, closed above and below; `base` is the material of a
    masonry foot, or None for walls that go down into the ground (10 triangles less a block)."""
    (s0, s1), (u0, u1) = block.walls()
    (w0, w1), (v0, v1) = ((s0, s1), (u0, u1)) if block.along == "s" else ((u0, u1), (s0, s1))
    into = SLAB - 0.03
    if block.kind == "hip":
        z = block.height(s0, (u0 + u1) / 2) - into
        top = [(v0, z), (v1, z)]
    else:
        between = [p for p in block.line[1:-1] if v0 < p[0] < v1]
        top = [(v, on(block.line, v) - into) for v in (v0, *(p[0] for p in between), v1)]
    if "foot" in block.plan:  # a dormer stands in the roof below it
        ring = [(v0, block.foot), (v1, block.foot), *top[::-1]]
        return extruded(ring, (w0, w1), block.at, [wall] * (len(ring) + 1))
    b, f = max(block.foot + BASE, floor - UNDER), block.sunk
    if not base:
        ring = [(v0, f), (v1, f), *top[::-1]]
        return extruded(ring, (w0, w1), block.at, [wall] * (len(ring) + 1))
    foot = [(v0, f), (v1, f), (v1, b), (v0, b)]
    upper = [(v0, b), (v1, b), *top[::-1]]
    faces = extruded(foot, (w0, w1), block.at, [base] * 5)
    more = extruded(upper, (w0, w1), block.at, [wall] * (len(upper) + 1))
    del faces[4], more[2]  # one solid: no floor between the foot and the wall
    return faces + more


class Wall:
    """One wall of a block, seen from outside: `a` runs to the right, h up, d out. `place` is the
    s or u of the plan."""

    def __init__(self, block, face):
        (s0, s1), (u0, u1) = block.walls()
        self.block, self.face = block, face
        self.sign = 1 if face in ("front", "right") else -1
        self.ends = (s0, s1) if face in ("front", "back") else (u0, u1)
        self.off = {"front": u0, "back": u1, "left": s0, "right": s1}[face]
        self.out = 1 if face in ("back", "right") else -1

    def at(self, a, h, d):
        """The point at `a` (counted to the right, so against the plan on two of the faces)."""
        p, q = a * self.sign, self.off + d * self.out
        return (p, q, h) if self.face in ("front", "back") else (q, p, h)

    def spot(self, place, d):
        return self.at(place * self.sign, 0, d)[:2]


def opening(wall, place, z, wide, frame, pane, trim, rail=False):
    """A window or a door as one closed solid on the wall: a frame that slants out to its pane.
    With `rail` a bar parts the two sashes."""
    a = place * wall.sign
    a0, a1, (z0, z1) = a - wide / 2, a + wide / 2, z
    back = [(a0, z0), (a1, z0), (a1, z1), (a0, z1)]
    b0, b1, y0, y1 = a0 + frame, a1 - frame, z0 + frame, z1 - frame
    levels = [y0, y1]
    if rail:
        m = (y0 + y1) / 2
        levels = [y0, m - 0.03, m + 0.03, y1]
    front = [(b1, y) for y in levels], [(b0, y) for y in levels]
    faces = []

    def put(key, ring):
        faces.append((key, [wall.at(*p) for p in ring]))

    def far(p):
        return (*p, -BACK)

    def near(p):
        return (*p, PROUD)

    for i in range(len(levels) - 1):
        ring = [front[1][i], front[0][i], front[0][i + 1], front[1][i + 1]]
        put(trim if i == 1 else pane, [near(p) for p in ring])
    put(trim, [far(p) for p in reversed(back)])
    put(trim, [far(back[0]), far(back[1]), near(front[0][0]), near(front[1][0])])
    put(trim, [far(back[1]), far(back[2]), *(near(p) for p in reversed(front[0]))])
    put(trim, [far(back[2]), far(back[3]), near(front[1][-1]), near(front[0][-1])])
    put(trim, [far(back[3]), far(back[0]), *(near(p) for p in front[1])])
    return faces


def board(wall, line, wide, key):
    """A board on a wall as one closed solid, from one [place, height] to another."""
    (p, z0), (q, z1) = line
    a0, a1 = p * wall.sign, q * wall.sign
    long = math.hypot(a1 - a0, z1 - z0)
    x, y = (z0 - z1) / long * wide / 2, (a1 - a0) / long * wide / 2  # half the width, to its left
    ring = [(a0 - x, z0 - y), (a1 - x, z1 - y), (a1 + x, z1 + y), (a0 + x, z0 + y)]
    near = [wall.at(*c, TIMBER) for c in ring]
    far = [wall.at(*c, -BACK) for c in ring]
    sides = [(i, (i + 1) % 4) for i in range(4)]
    faces = [near, far[::-1]] + [[far[i], far[j], near[j], near[i]] for i, j in sides]
    return [(key, face) for face in faces]


def flight(wall, place, wide, top, ground, out=0.0, landing=LANDING, key="base"):
    """Steps down to the ground before a door, `out` from its wall, as one closed solid."""
    n = max(1, round((top - ground) / RISE))
    rise, a = (top - ground) / n, place * wall.sign
    ring, d, z = [(out - 0.05, top)], out + landing, top  # from the wall outward and down
    ring.append((d, z))
    for _ in range(n - 1):
        z -= rise
        ring += [(d, z), (d + TREAD, z)]
        d += TREAD
    ring += [(d, ground - 0.3), (out - 0.05, ground - 0.3)]
    if landing < 0.01 and n > 1:  # from a porch: its deck is the highest step
        ring = [(out - 0.05, top - rise), *ring[3:]]
    a0, a1 = a - wide / 2, a + wide / 2
    faces = [(key, [wall.at(a0, h, d) for d, h in reversed(ring)])]
    faces.append((key, [wall.at(a1, h, d) for d, h in ring]))
    for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
        faces.append(
            (key, [wall.at(x, h, d) for x, (d, h) in ((a0, p), (a0, q), (a1, q), (a1, p))])
        )
    return faces


def drum(at, r, z, key, cap=None, sides=10):
    """A closed upright prism in place of a cylinder; `cap` is the material of its top."""
    (s, u), (z0, z1) = at, z
    turn = [2 * math.pi * (i + 0.5) / sides for i in range(sides)]
    ring = [(s + r * math.cos(a), u + r * math.sin(a)) for a in turn]
    faces = [(cap or key, [(*p, z1) for p in ring]), (key, [(*p, z0) for p in reversed(ring)])]
    for p, q in zip(ring, ring[1:] + ring[:1], strict=True):
        faces.append((key, [(*p, z0), (*q, z0), (*q, z1), (*p, z1)]))
    return faces


def blocks_of(house):
    """The house's blocks; a `cross` roof is two gables over one outline."""
    out = []
    for kind, keys in KEYS.items():
        if unknown := {key for entry in house.get(kind, ()) for key in entry} - keys:
            raise ValueError(f"{house.get('name')}: unknown in {kind}: {sorted(unknown)}")
    for b in house["blocks"]:
        ways = ("s", "u") if b.get("roof") == "cross" else (b.get("along", "s"),)
        kind = "gable" if len(ways) > 1 else b.get("roof", "gable")
        out += [Block(b | {"roof": kind, "along": way}, house) for way in ways]
    return out


def covered(blocks, own, wall, places, z):
    """Whether something of the house stands before or lies across a window's place."""
    for place in places:
        s, u = wall.spot(place, 0.2)
        for b in blocks:
            if b is own:
                continue
            top = b.height(s, u)
            if top is None:
                continue
            (s0, s1), (u0, u1) = b.walls()
            inside = s0 - 0.1 < s < s1 + 0.1 and u0 - 0.1 < u < u1 + 0.1
            low = top - SLAB if "posts" in b.plan or not inside else b.sunk
            if z[0] < top + 0.05 and z[1] > low - 0.05:
                return True
    return False


def rows(house, blocks, taken):
    """[(wall, place, (z0, z1), wide)]: the windows that the plan does not tell one by one. Each
    storey has a row along each wall, where the wall is high enough and nothing stands before
    it. `taken` are the doors, [(wall's block, face, place, wide, (z0, z1))]."""
    size = WINDOW | house.get("window", {})
    floor, out, more = house.get("floor", house["foot"] + LIFT), [], []
    for block in blocks:
        told = block.plan.get("windows", house.get("windows", {}))
        if "posts" in block.plan or told is False:
            continue
        faces = (block.plan["face"],) if "face" in block.plan else FACES
        for face in faces:
            wall = Wall(block, face)
            (a0, a1), long = wall.ends, wall.ends[1] - wall.ends[0]
            n = told.get(face) if isinstance(told, dict) else None
            if isinstance(n, list):  # each window by itself: [place, sill, wide, high]
                out += [(wall, p, (z, z + h), w) for p, z, w, h in n]
                continue
            if n is None:
                n = max(1, round(long / APART[face]))
            wide, high = min(size["wide"], long - 0.4), size["high"]
            if "face" in block.plan:  # a dormer: one row below its eaves
                top = min(block.wall_top(face, a) for a in wall.ends) - 0.08
                n = told.get(face, max(1, round(long / 2.0)))
                levels = [(top - min(high, block.plan.get("pane", 1.0)), top)]
            else:
                levels = [
                    (floor + k * STOREY + size["sill"], floor + k * STOREY + size["sill"] + high)
                    for k in range(4)
                ]
            for z0, z1 in levels:
                spots = [a0 + (i + 0.5) / n * long for i in range(n)]
                fits = [_fit(block, face, p, wide, (z0, z1)) for p in spots]
                if not any(fits) and n > 1:  # under a gable's peak one is left
                    spots = [(a0 + a1) / 2]
                    fits = [_fit(block, face, p, wide, (z0, z1)) for p in spots]
                for p, z in zip(spots, fits, strict=True):
                    if not z:
                        continue
                    ends = (p - wide / 2, p, p + wide / 2)
                    door = any(
                        b is block
                        and f == face
                        and abs(p - q) < (wide + w) / 2 + 0.1
                        and z[0] < d1
                        and z[1] > d0
                        for b, f, q, w, (d0, d1) in taken
                    )
                    if not door and not covered(blocks, block, wall, ends, z):
                        more.append((wall, p, z, wide))
    more.sort(key=lambda w: {"front": 0, "back": 2}.get(w[0].face, 1))
    return out + more[: house.get("most", MOST)]


def _fit(block, face, place, wide, z):
    """A window's heights, moved down a little or cut a little where the roof is low, or None."""
    top = min(block.wall_top(face, place + k * wide / 2) for k in (-1, 0, 1)) - 0.06
    if z[1] <= top:
        return z
    drop = z[1] - top
    if drop <= 0.35:
        return (z[0] - drop, z[1] - drop)
    return (z[0] - 0.35, top) if top - (z[0] - 0.35) >= 0.85 else None


def parts(house):
    """[(label, [(material key, faces), ...], [])]: the walls and roofs, their masonry foot, and
    what hangs on them. No scan shows how high the foot reaches, so it is no part of the shell."""
    blocks = blocks_of(house)
    wall, trim = house.get("wall", "white"), house.get("trim", "trim")
    roof, base = house.get("roof", "roof_dark_grey"), house.get("base")
    floor = house.get("floor", house["foot"] + LIFT)
    shell, foot, more = [], [], []
    for b in blocks:
        cover = b.plan.get("cover", "flat_roof" if b.kind == "flat" else roof)
        shell += slab(b, cover, trim)
        if "posts" not in b.plan:
            for piece in body(b, b.plan.get("wall", wall), base, floor):
                (foot if piece[0] == base else shell).append(piece)
            continue
        deck = b.plan.get("level", floor - 0.1)
        if deck > b.foot:
            (s0, s1), (u0, u1) = b.plan.get("floor", (b.s, b.u))
            more += box((s0, s1), (u0, u1), (b.sunk, deck), "base")
        for s, u in b.plan["posts"]:
            z = b.height(s, u) - SLAB + 0.03, (deck if deck > b.foot else b.foot - 0.3)
            r = POST / 2
            more += box((s - r, s + r), (u - r, u + r), (z[1] - 0.02, z[0]), trim)
    for c in house.get("chimneys", ()):
        (s, u), (a, b) = c["at"], (x / 2 for x in c["size"])
        low = c.get("foot")
        if low is None:  # out of the roof, or up from the ground beside the house
            under = [h - 0.8 for k in blocks if (h := k.height(s, u)) is not None]
            low = min(under, default=house["foot"] - SUNK)
        shell += box((s - a, s + a), (u - b, u + b), (low, c["top"]), c.get("wall", "red_brick"))
    for d in house.get("rounds", ()):  # a round porch of several floors: a core with bands round it
        low, top = d.get("foot", house["foot"]) - house.get("sunk", SUNK), d["top"]
        shell += drum(d["at"], d["r"] - 0.3, (low, top - 0.1), d.get("core", wall))
        shell += drum(d["at"], d["r"], (top - 0.4, top), trim, d.get("cover", roof))
        for z in d.get("bands", ()):
            more += drum(d["at"], d["r"], z, trim)
    taken = []
    for d in house.get("doors", ()):
        w = Wall(blocks[d.get("block", 0)], d["face"])
        garage = d.get("kind") == "garage"
        wide, high = d.get("size", GARAGE if garage else DOOR)
        sill = d.get("z", house["foot"] if garage else floor)
        leaf = "white_door" if garage else d.get("leaf", "door")
        if leaf:  # without one: only steps, those at the end of a porch
            taken.append((w.block, d["face"], d["at"], wide, (sill, sill + high)))
            more += opening(w, d["at"], (sill, sill + high), wide, FRAME, leaf, trim)
        if not garage and sill - house["foot"] > 0.1:
            out = d.get("porch", 0.0)  # steps from a porch's edge, not from the wall
            ground = d.get("ground", house["foot"])
            size = d.get("steps", 1.5)
            if size:
                more += flight(w, d["at"], size, sill - 0.04, ground, out, 0.0 if out else LANDING)
    for t in house.get("timbers", ()):
        w = Wall(blocks[t.get("block", 0)], t["face"])
        for p, z0, q, z1, wide in t["boards"]:
            more += board(w, ((p, z0), (q, z1)), wide, trim)
    rails = house.get("rails", ())
    for w, place, z, wide in rows(house, blocks, taken):
        more += opening(w, place, z, wide, FRAME, "glass", trim, w.face in rails)
    return [
        (label, _gathered(faces), [])
        for label, faces in (("_shell", shell), (FOOT, foot), ("_openings_UNVERIFIED", more))
        if faces
    ]


def _gathered(faces):
    out = {}
    for key, ring in faces:
        out.setdefault(key, []).append(ring)
    return list(out.items())


def triangles(house):
    """How many triangles a house has."""
    return sum(len(r) - 2 for _, pieces, _ in parts(house) for _, faces in pieces for r in faces)


def outline(house):
    """The plan box of the walls in the model, for the trees that keep clear of them: one ring
    round all blocks with walls and round porches."""
    boxes = [b.walls() for b in blocks_of(house) if "posts" not in b.plan and "foot" not in b.plan]
    s = min(b[0][0] for b in boxes), max(b[0][1] for b in boxes)
    u = min(b[1][0] for b in boxes), max(b[1][1] for b in boxes)
    for d in house.get("rounds", ()):
        (a, b), r = d["at"], d["r"]
        s, u = (min(s[0], a - r), max(s[1], a + r)), (min(u[0], b - r), max(u[1], b + r))
    (x, y), (dx, dy) = house["frame"]["origin"], house["frame"]["toward"]
    n = math.hypot(dx, dy)
    return [
        (round(x + (a * dx - b * dy) / n, 2), round(y + (a * dy + b * dx) / n, 2))
        for a, b in ((s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1]))
    ]
