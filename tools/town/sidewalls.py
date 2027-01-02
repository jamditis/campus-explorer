"""The plain sheets of a town's walls, found on the drawn mesh, and the usual look of a free side
wall on them (UNVERIFIED): joints, a pale head, a coping and the windows of a corridor on new
buildings; a rebuilt parapet, patches, walled-up and barred windows, a faded field of paint, tie
plates and a pipe on old masonry. It works on what is drawn, so a wall of a module in `hand/` counts
as one that the kit drew. Needs numpy and shapely.

It stays away from the buildings that the place draws itself (OWN of own.py), churches, wooden
walls of houses, and what a look calls `plain`: true, or the sides whose walls are plain in the
street. A side without windows in its look (`[]`, not named in `unverified`) gets none here."""

import math
import zlib
from collections import defaultdict
from types import SimpleNamespace

import numpy as np
import shapely
import sides
from facade import Wall
from looks import paint

CELL, CLEAR = 0.25, 0.9  # metres of a cell; how far a part of this look stays from what is there
LEAST, NARROW, LOW = 24.0, 2.6, 2.6  # a sheet's square metres, width and height
STONE = ("brick", "stone", "square_block", "rubble", "plaster")  # `cat` of walls that grow old
WOOD = ("siding", "shingle", "wood")
HIGH = 11.0  # metres: a building with boards on its wall over this is no wooden house


def upright(m):
    """(triangles, normals, [material], whether of a wall) of the upright faces of a mesh."""
    tri, nrm, mats, number = [], [], [], []
    for key, (pos, n, idx) in m.parts.items():
        at = np.asarray(idx, int).reshape(-1, 3)
        p, n = np.asarray(pos, float), np.asarray(n, float)[at[:, 0]]
        keep = np.abs(n[:, 2]) < 0.05
        if keep.any():
            tri.append(p[at[keep]])
            nrm.append(n[keep])
            number.append(np.full(int(keep.sum()), len(mats)))
            mats.append(key[0])
    return np.concatenate(tri), np.concatenate(nrm), mats, np.concatenate(number)


def rectangle(free):
    """The largest full rectangle of a table of truths: (area, i0, i1, k0, k1)."""
    best, high = (0, 0, 0, 0, 0), np.zeros(free.shape[1], int)
    for i, row in enumerate(free):
        high = np.where(row, high + 1, 0)
        stack = []
        for k, h in enumerate([*high.tolist(), 0]):
            start = k
            while stack and stack[-1][1] >= h:
                start, tall = stack.pop()
                if tall * (k - start) > best[0]:
                    best = (tall * (k - start), i + 1 - tall, i + 1, start, k)
            stack.append((start, h))
    return best


def cover(s, z, s0, z0, shape):
    """The cells whose middles lie in one of the triangles (s, z)."""
    out = np.zeros(shape, bool)
    for a, b in zip((s - s0) / CELL - 0.5, (z - z0) / CELL - 0.5, strict=True):
        i0, i1 = max(math.ceil(a.min() - 1e-6), 0), min(math.floor(a.max() + 1e-6) + 1, shape[0])
        k0, k1 = max(math.ceil(b.min() - 1e-6), 0), min(math.floor(b.max() + 1e-6) + 1, shape[1])
        if i1 <= i0 or k1 <= k0:
            continue
        x, y = np.arange(i0, i1)[:, None], np.arange(k0, k1)[None, :]
        d = [(a[q - 2] - a[q]) * (y - b[q]) - (b[q - 2] - b[q]) * (x - a[q]) for q in range(3)]
        out[i0:i1, k0:k1] |= (np.minimum.reduce(d) >= -1e-6) | (np.maximum.reduce(d) <= 1e-6)
    return out


def sheets(m, bodies, least=LEAST):
    """The plain rectangles of walls that no neighbour hides: [{a, b, z0, z1, mat, body, top}],
    `a` to `b` from left to right seen from outside. `bodies`: [(outline, top, id)]."""
    tri, nrm, mats, number = upright(m)
    wall = np.array([q[1].startswith("wall_") for q in mats])[number]
    size = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2
    lo, hi = tri.min(1), tri.max(1)
    near = shapely.STRtree(shapely.box(lo[:, 0], lo[:, 1], hi[:, 0] + 1e-3, hi[:, 1] + 1e-3))
    tree, tops = shapely.STRtree([q[0] for q in bodies]), np.array([q[1] for q in bodies])
    turn = np.round(np.degrees(np.arctan2(nrm[:, 1], nrm[:, 0]))).astype(int) % 360
    t, middle = np.radians(turn), tri.mean(1)
    off = np.round((middle[:, 0] * np.cos(t) + middle[:, 1] * np.sin(t)) / 0.1).astype(int)
    planes = defaultdict(list)
    for i in np.nonzero(wall)[0].tolist():
        planes[turn[i], off[i]].append(i)
    out = []
    for rows in planes.values():
        rows = np.array(rows)
        if size[rows].sum() < least:
            continue
        n = nrm[rows[np.argmax(size[rows])]][:2]
        u, flat = np.array([-n[1], n[0]]), float((tri[rows][:, :, :2] @ n).mean())
        s = tri[rows][:, :, :2] @ u
        order, runs, end = np.argsort(s.min(1)), [], -math.inf
        for q in order.tolist():  # walls in one plane with a gap between them are two
            if s[q].min() > end + 0.6:
                runs.append([])
            runs[-1].append(q)
            end = max(end, s[q].max())
        for run in runs:
            if size[rows[run]].sum() >= least:
                out += of_run(tri, rows[run], s[run], n, u, flat, near, nrm, wall, tree, tops,
                              bodies, least, mats, number)  # fmt: skip
    return out


def of_run(tri, rows, s, n, u, flat, near, nrm, wall, tree, tops, bodies, least, mats, number):
    z = tri[rows][:, :, 2]
    s0, s1, z0, z1 = s.min(), s.max(), z.min(), z.max()
    shape = (int((s1 - s0) / CELL), int((z1 - z0) / CELL))
    if min(shape) < 4:
        return []
    free = cover(s, z, s0, z0, shape)
    ends = [n * flat + u * q for q in (s0, s1)]
    strip = shapely.LineString(ends).buffer(1.6)
    at = near.query(strip, predicate="intersects")
    d = tri[at][:, :, :2] @ n - flat
    same = wall[at] & (np.abs(d).max(1) < 0.008) & (nrm[at][:, :2] @ n > 0.99)
    there = at[(d.min(1) > -0.6) & (d.max(1) < 1.5) & (d.max(1) > -0.25) & ~same]
    p, h = tri[there][:, :, :2] @ u, tri[there][:, :, 2]
    for a, b, c, e in zip(p.min(1), p.max(1), h.min(1), h.max(1), strict=True):
        if a > s1 - 0.1 or b < s0 + 0.1 or e < z0 + 0.1 or c > z1 - 0.1:
            continue
        side = CLEAR if a > s0 + 0.45 and b < s1 - 0.45 else 0.1  # a strip at the corner
        rim = CLEAR if c < z1 - 1.3 else 0.1  # a coping or a cornice
        i0, i1 = ((q - s0) / CELL for q in (a - side, b + side))
        k0, k1 = ((q - z0) / CELL for q in (c - rim, e + rim))
        free[max(int(i0), 0) : max(math.ceil(i1), 0), max(int(k0), 0) : max(math.ceil(k1), 0)] = (
            False
        )
    along = s0 + (np.arange(shape[0]) + 0.5) * CELL
    out_, in_ = (n * (flat + q) + u * along[:, None] for q in (0.9, -0.6))
    hide = np.full(shape[0], -math.inf)  # the top of what stands before the wall, but not its own
    inner = tree.query(shapely.points(in_), predicate="within")  # outline, where it stands in it
    mine = {(i, bodies[k][2]) for i, k in zip(*inner.tolist(), strict=True)}
    for i, k in zip(*tree.query(shapely.points(out_), predicate="within").tolist(), strict=True):
        if (i, bodies[k][2]) not in mine:
            hide[i] = max(hide[i], tops[k])
    free &= z0 + np.arange(shape[1]) * CELL > hide[:, None]
    found = []
    while True:
        area, i0, i1, k0, k1 = rectangle(free)
        if area * CELL * CELL < least:
            return found
        free[i0:i1, k0:k1] = False
        wide, tall = (i1 - i0) * CELL, (k1 - k0) * CELL
        if wide < NARROW or tall < LOW:
            continue
        mid = (i0 + i1) // 2
        own = tree.query(shapely.Point(in_[mid]), predicate="within")
        if not len(own):
            continue
        body = max(own.tolist(), key=lambda k: tops[k])
        a, b = (tuple(n * flat + u * (s0 + q * CELL)) for q in (i0, i1))
        low, c = z0 + k0 * CELL, (s0 + (i0 + i1) / 2 * CELL, z0 + (k0 + k1) / 2 * CELL)
        d = np.abs(s.mean(1) - c[0]) + np.abs(z.mean(1) - c[1])
        found.append(SimpleNamespace(
            a=a, b=b, z0=low, z1=low + tall, mat=mats[number[rows[int(d.argmin())]]],
            id=bodies[body][2], top=float(tops[body]), wide=wide, tall=tall,
            head=k1 >= shape[1] - 1, ends=(i0 <= 1, i1 >= shape[0] - 1)))  # fmt: skip


def mixed(colour, other, k):
    """`k` of the way from one colour to the other."""
    a, b = ([int(c[i : i + 2], 16) for i in (1, 3, 5)] for c in (colour, other))
    return "#" + "".join(f"{round(x + (y - x) * k):02x}" for x, y in zip(a, b, strict=True))


def tinted(mat, other, k):
    """A wall's material in a colour nearer to `other`: the same one in the file (mesh.SHARED)."""
    c = mixed(mat[2], other, k)
    return (mat[0], mat[1].rsplit("_", 1)[0] + "_" + c[1:], c)


def blind(known, side):
    """Whether a source says that a side has no windows."""
    known = known or {}
    rows, told = (known.get("windows") or {}).get(side), known.get("unverified") or ()
    none = rows == [] or (isinstance(rows, dict) and rows and not any(rows.values()))
    return bool(none) and told is not True and not {"windows", f"windows.{side}"} & set(told)


def town(m, buildings, table, years, own, heading):
    """Dresses the plain sheets of a town; `own`: ids of buildings that the place draws itself;
    `heading(b)`: the way a building's front looks. Returns the sheets it dressed."""
    rows = {b["id"]: b for b in buildings}
    done = []
    for q in sheets(m, outlines(buildings)):
        b, known = rows[q.id], table.get(q.id) or {}
        if q.id in own or b.get("use") == "church":
            continue
        if q.mat[0] in WOOD and q.top - b["low"] < HIGH:
            continue
        d = math.dist(q.a, q.b)
        side = sides.side_of(((q.b[1] - q.a[1]) / d, (q.a[0] - q.b[0]) / d), heading(b))
        plain = known.get("plain", ())
        if plain is True or side in plain:
            continue
        q.bare = blind(known, side)
        dress(m, q, known.get("year") or years.get(q.id))
        done.append(q)
    return done


def outlines(buildings):
    """[(outline, top, id)] of every body; a strip up to 2 m wide is a neighbour's edge in the
    scan (build.buildings)."""
    out = []
    for b in buildings:
        for k, (ring, top) in enumerate(b["body"]):
            g = shapely.Polygon(ring)
            if g.buffer(0).is_empty or (k and g.buffer(-1).is_empty):
                continue
            out.append((g.buffer(0), b["low"] + 7 if top is None else top, b["id"]))
    return out


def dice(*of):
    """A number from 0 to 1 that is the same in every build."""
    return zlib.crc32("/".join(map(str, of)).encode()) % 9973 / 9973


def dress(m, q, year):
    """The usual look on one sheet, by its wall and the building's year."""
    seed = f"{q.id}/{round(q.a[0])}/{round(q.a[1])}"
    roll = lambda *of: dice(seed, *of)  # noqa: E731
    whole = lambda *of: dice(q.id, *of)  # the same on every side of a building  # noqa: E731
    pale = whole("pale") < 0.5
    mats = {"wall": q.mat, "trim": paint("#b5b0a4"), "frame": paint("#55585a", "metal"),
            "glass": ("glass", "window", "#2b3640"), "pipe": paint("#8f9292", "metal"),
            "joint": tinted(q.mat, "#1c1c1c", 0.5),
            "filled": tinted(q.mat, *(("#d8cbb8", 0.3) if pale else ("#2c211d", 0.38))),
            "paint": tinted(q.mat, "#ddd8ca", 0.38 + 0.25 * roll("paint")),
            "patch": tinted(q.mat, *(("#2c211d", 0.3) if pale else ("#d8b79a", 0.34))),
            "iron": paint("#3b3836", "metal"), "sill": paint("#a9a397"),
            "panel": tinted(q.mat, *(("#ffffff", 0.4) if pale else ("#33363a", 0.28)))}  # fmt: skip
    w = Wall(m, q.a, q.b, mats)
    old = q.mat[0] in STONE and (year or 1920) < 1950
    with m.inferred():
        if old:
            aged(w, q, roll)
        elif q.mat[0] != "ribbed":
            joined(w, q, roll, whole)
        if q.head:
            with m.nearby():
                pipe(w, q, roll)


def joined(w, q, roll, whole):
    """A new wall: control joints, a head of another tone, a metal coping, a corridor's windows."""
    storey, half, step = 2.9 + 0.5 * whole("storey"), 0.045, 4.4 + 3.4 * whole("step")
    rows = [q.z1 - 0.9 - storey * k for k in range(int((q.tall - 1.2) / storey) + 1)]
    n = max(1, round(q.wide / step))
    for z in rows:
        w.flat(0, w.len, z - half, z + half, "joint", 0.012)
    for k in range(1, n):
        s = w.len * k / n
        w.flat(s - half, s + half, q.z0, q.z1, "joint", 0.016)
    if q.tall > 6 and q.head:
        w.flat(0, w.len, rows[0] + half, q.z1, "panel", 0.008)
    if not q.bare and q.wide > 8 and q.tall > 6 and whole("windows") < 0.75:
        s = w.len * (round(n * (0.2 + 0.6 * roll("at")) - 0.5) + 0.5) / n  # between two joints
        wide = 0.9 if whole("wide") < 0.6 else 1.5
        for z in rows[:-1]:
            sides.flat_window(w, s, z - storey + 0.75, wide, 1.4, {}, panes=False)
    if q.head and q.top - q.z1 < 0.4:
        w.slab(0, w.len, q.z1 - 0.06, q.z1 + 0.1, 0.05, "pipe", ends=False)


def aged(w, q, roll):
    """Old masonry: its parapet laid anew, patches, walled-up and barred windows, a faded field."""
    brick = q.mat[0] != "plaster"
    if q.head:
        w.flat(0, w.len, q.z1 - 0.75 - 0.6 * roll("head"), q.z1, "patch", 0.008)
    rows = [q.z1 - 3.2 - 3.5 * k for k in range(int((q.tall - 0.9) / 3.5))]
    n = max(1, int((q.wide - 1.2) / (2.9 + 1.4 * roll("bay"))))
    field = brick and q.wide > 7 and q.tall > 4.4 and roll("field") < 0.45
    if field:
        a = w.len * (0.08 + 0.2 * roll("from"))
        b = min(a + max(5.0, w.len * (0.4 + 0.25 * roll("long"))), w.len - 0.6)
        z = rows[0] - 0.5
        w.flat(a, b, z, z + 2.3, "paint", 0.008)
        for c, d in ((z + 0.14, z + 0.22), (z + 2.08, z + 2.16)):
            w.flat(a + 0.15, b - 0.15, c, d, "wall", 0.014)
    for r, z in enumerate(rows):
        for k in range(n):
            s, h = w.len * (k + 0.5) / n, roll(r, k)
            if (field and r == 0) or s < 1.3 or s > w.len - 1.3:
                continue
            if q.bare or not brick:  # only where a wall was mended
                if h < 0.3 and brick:
                    high, half = 0.8 + 1.2 * roll("h", r, k), 0.5 + 0.6 * roll("w", r, k)
                    w.flat(s - half, s + half, z, z + high, "patch", 0.008)
                continue
            if h < 0.28:
                barred(w, s, z + 0.3)
            elif h < 0.68:
                w.flat(s - 0.48, s + 0.48, z, z + 1.65, "filled", 0.008)
                w.flat(s - 0.6, s + 0.6, z - 0.14, z, "sill", 0.03)
    if brick and roll("ties") < 0.5:
        with w.m.nearby():
            for z in rows:
                for k in range(n + 1):
                    s = 0.45 + (w.len - 0.9) * k / n
                    w.flat(s - 0.13, s + 0.13, z + 2.25, z + 2.51, "iron", 0.03)


def barred(w, s, z):
    """A small window with an iron grate."""
    sides.flat_window(w, s, z, 0.8, 1.15, {}, panes=False)
    w.flat(s - 0.5, s + 0.5, z - 0.2, z - 0.1, "sill", 0.045)
    with w.m.nearby():
        for k in range(4):
            w.flat(s - 0.3 + 0.2 * k - 0.014, s - 0.3 + 0.2 * k + 0.014, z, z + 1.15, "iron", 0.06)


def pipe(w, q, roll):
    """A downspout with its box under the roof, near one end of the wall."""
    s = 0.35 if roll("pipe") < 0.5 else w.len - 0.35
    w.slab(s - 0.06, s + 0.06, q.z0, q.z1 - 0.9, 0.11, "pipe", under=False)
    w.slab(s - 0.17, s + 0.17, q.z1 - 0.9, q.z1 - 0.55, 0.2, "pipe")
