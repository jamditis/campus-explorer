"""The plain sheets of a town's walls, found on the drawn mesh, and the usual look of a free side
wall on them (UNVERIFIED): joints, a pale head, a coping and the windows of a corridor on new
buildings; a rebuilt parapet, patches, walled-up and barred windows, a faded field of paint, tie
plates and a pipe on old masonry. It works on what is drawn, so a wall of a module in `hand/` counts
as one that the kit drew. Needs numpy and shapely.

It stays away from the buildings that the place draws itself (OWN of own.py), churches, wooden
walls of houses, and what a look calls `plain`: true, or the sides whose walls are plain in the
street. A side whose windows a look gives and does not name in `unverified` gets no others here."""

import math
import zlib
from types import SimpleNamespace

import mesh
import numpy as np
import shapely
import sides
from facade import Wall
from looks import paint

CELL, CLEAR = 0.25, 0.9  # metres of a cell; how far a part of this look stays from what is there
LEAST, NARROW, LOW = 24.0, 2.6, 2.6  # a sheet's square metres, width and height
REACH = 45.0  # metres along a wall in which its other pieces are looked for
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


def along(tree, p, q, wide):
    """What lies within `wide` metres of the line p to q. A tree gives the boxes round a slanting
    line, so it is asked for short pieces of it."""
    n = max(1, math.ceil(math.dist(p, q) / 5))
    at = np.linspace(p, q, n + 1)
    lo, hi = np.minimum(at[1:], at[:-1]) - wide, np.maximum(at[1:], at[:-1]) + wide
    return np.unique(tree.query(shapely.box(lo[:, 0], lo[:, 1], hi[:, 0], hi[:, 1]))[1])


def runs(tri, nrm, wall, near, least):
    """The walls that lie in one plane and go on without a gap, from the largest face on: [(rows of
    their triangles, the normal, its distance from the middle of the map)]. Each has its own plane:
    two walls far apart in almost the same one would else get a common plane beside both."""
    size = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2
    used = ~wall
    for i in np.argsort(-size).tolist():
        if size[i] < 2.0:
            return
        if used[i]:
            continue
        n = nrm[i][:2] / np.hypot(*nrm[i][:2])
        u, flat = np.array([-n[1], n[0]]), float((tri[i][:, :2] @ n).mean())
        ends = [
            n * flat + u * (q + k)
            for q, k in zip(
                ((tri[i][:, :2] @ u).min(), (tri[i][:, :2] @ u).max()), (-REACH, REACH), strict=True
            )
        ]
        at = along(near, *ends, 0.05)
        at = at[~used[at]]
        at = at[(np.abs(tri[at][:, :, :2] @ n - flat).max(1) < 0.03) & (nrm[at][:, :2] @ n > 0.99)]
        s = tri[at][:, :, :2] @ u
        order, run, end = np.argsort(s.min(1)), [], -math.inf
        for q in order.tolist():
            if s[q].min() > end + 0.6:
                if i in run:
                    break
                run = []
            run.append(at[q])
            end = max(end, s[q].max())
        used[run] = True
        if size[run].sum() >= least:
            yield np.array(run), n, flat


def sheets(m, bodies, least=LEAST):
    """The plain rectangles of walls that no neighbour hides: [{a, b, z0, z1, mat, id, top}],
    `a` to `b` from left to right seen from outside. `bodies`: [(outline, top, id)]."""
    tri, nrm, mats, number = upright(m)
    wall = np.array([q[1].startswith("wall_") for q in mats])[number]
    lo, hi = tri.min(1), tri.max(1)
    near = shapely.STRtree(shapely.box(lo[:, 0], lo[:, 1], hi[:, 0] + 1e-3, hi[:, 1] + 1e-3))
    tree, tops = shapely.STRtree([q[0] for q in bodies]), np.array([q[1] for q in bodies])
    out = []
    for run, n, flat in runs(tri, nrm, wall, near, least):
        u = np.array([-n[1], n[0]])
        out += of_run(tri, run, tri[run][:, :, :2] @ u, n, u, flat, near, nrm, wall, tree, tops,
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
    at = along(near, *ends, 1.6)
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
    places = s0 + (np.arange(shape[0]) + 0.5) * CELL
    out_, in_ = (n * (flat + q) + u * places[:, None] for q in (0.9, -0.6))
    hide = np.full(shape[0], -math.inf)  # the top of what stands before the wall, but not its own
    inner = tree.query(shapely.points(in_), predicate="within")  # outline, where it stands in it
    mine = {(i, bodies[k][2]) for i, k in zip(*inner.tolist(), strict=True)}
    for i, k in zip(*tree.query(shapely.points(out_), predicate="within").tolist(), strict=True):
        if (i, bodies[k][2]) not in mine:
            hide[i] = max(hide[i], tops[k])
    free &= z0 + np.arange(shape[1]) * CELL > hide[:, None]
    found = []
    for name, columns in owners(inner.T.tolist(), bodies, tops, shape[0]):
        mine = free & columns[:, None]
        while True:
            area, i0, i1, k0, k1 = rectangle(mine)
            if area * CELL * CELL < least:
                break
            mine[i0:i1, k0:k1] = False
            wide, tall = (i1 - i0) * CELL, (k1 - k0) * CELL
            behind = [tops[k] for q, k in inner.T.tolist() if q == (i0 + i1) // 2]
            if wide < NARROW or tall < LOW or not behind:
                continue
            a, b = (tuple(n * flat + u * (s0 + q * CELL)) for q in (i0, i1))
            low, c = z0 + k0 * CELL, (s0 + (i0 + i1) / 2 * CELL, z0 + (k0 + k1) / 2 * CELL)
            d = np.abs(s.mean(1) - c[0]) + np.abs(z.mean(1) - c[1])
            found.append(SimpleNamespace(
                a=a, b=b, z0=low, z1=low + tall, mat=mats[number[rows[int(d.argmin())]]],
                id=name, top=float(max(behind)), wide=wide, tall=tall,
                head=k1 >= shape[1] - 1, ends=(i0 <= 1, i1 >= shape[0] - 1)))  # fmt: skip
    return found


def owners(within, bodies, tops, n):
    """[(building, whether each of the `n` columns of a wall is its own)]: two buildings side by
    side can have their walls in one plane. `within`: [(column, body behind it)]; a column with
    nothing behind it goes with the one before."""
    best = {}
    for i, k in within:
        if i not in best or tops[k] > tops[best[i]]:
            best[i] = k
    if not best:
        return []
    last, names = bodies[best[min(best)]][2], []
    for i in range(n):
        last = bodies[best[i]][2] if i in best else last
        names.append(last)
    return [(q, np.array([v == q for v in names])) for q in dict.fromkeys(names)]


def mixed(colour, other, k):
    """`k` of the way from one colour to the other."""
    a, b = ([int(c[i : i + 2], 16) for i in (1, 3, 5)] for c in (colour, other))
    return "#" + "".join(f"{round(x + (y - x) * k):02x}" for x, y in zip(a, b, strict=True))


def tinted(mat, other, k):
    """A wall's material in a colour nearer to `other`: the same one in the file (mesh.SHARED)."""
    c = mixed(mat[2], other, k)
    return (mat[0], mat[1].rsplit("_", 1)[0] + "_" + c[1:], c)


def light(mat):
    """Whether a wall is nearly white: a line on it needs less contrast."""
    return sum(int(mat[2][i : i + 2], 16) for i in (1, 3, 5)) > 3 * 205


def told(known, side):
    """Whether a source gives a side's windows, or says that it has none: no more are added."""
    known = known or {}
    rows, guessed = (known.get("windows") or {}).get(side), known.get("unverified") or ()
    if rows is None or guessed is True:
        return False
    return not {"windows", f"windows.{side}"} & set(guessed)


def town(m, buildings, table, years, own, heading):
    """Dresses the plain sheets of a town; `own`: ids of buildings that the place draws itself;
    `heading(b)`: the way a building's front looks. Returns the sheets it dressed."""
    rows, boxes = {b["id"]: b for b in buildings}, guesses(m)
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
        q.bare = told(known, side)
        one = mesh.Mesh(math.inf)
        dress(one, q, known.get("year") or years.get(q.id))
        fold(m, one, boxes)
        done.append(q)
    return done


def group(mat, i, j, own):
    """What the parts of one draw have in common, besides being guesses."""
    return mat[0], mat[1].split("_")[0], i, j, own


def grow(boxes, key, at):
    lo, hi = boxes.get(key, (math.inf, -math.inf))
    boxes[key] = np.minimum(lo, at.min(0)), np.maximum(hi, at.max(0))


def guesses(m):
    """{group: (lowest, highest corner)} of the guesses in `m`."""
    boxes = {}
    for key, (pos, _, _) in m.parts.items():
        if key[4] and len(pos):
            grow(boxes, group(*key[:4]), np.asarray(pos, float))
    return boxes


def cut(cell, pos, nrm, idx):
    """{square: (points, normals, triangles)} of a part, cut where it crosses a square's border."""
    out = {}
    for k in range(0, len(idx), 3):
        three = [pos[q] for q in idx[k : k + 3]]
        spans = []
        for v in list(zip(*three, strict=True))[:2]:
            low, high = math.floor(min(v) / cell), math.ceil(max(v) / cell)
            spans.append(range(low, max(high, low + 1)))
        for i in spans[0]:
            for j in spans[1]:
                piece = mesh.between(three, (1, 0), i * cell, (i + 1) * cell)
                piece = mesh.between(piece, (0, 1), j * cell, (j + 1) * cell)
                to = out.setdefault((i, j), ([], [], []))
                n = len(to[0])
                to[0].extend(piece)
                to[1].extend([nrm[idx[k]]] * len(piece))
                to[2].extend(n + q for r in range(1, len(piece) - 1) for q in (0, r, r + 1))
    return out


def fold(m, one, boxes):
    """Adds the parts of one wall to `m`. Each kind of material with a guess in it is one draw in
    its square, and the viewer draws it when its box is in view. So a part is cut at the border of
    a square, and goes in a kind whose box holds it already, best its own, else in the one that
    grows least: the colour stays. `boxes`: of guesses(m), kept up to date."""
    for (mat, _, _, own, guess), part in one.parts.items():
        corners = {tuple(math.floor(v / m.cell) for v in p[:2]) for p in part[0]}
        pieces = {corners.pop(): part} if len(corners) == 1 else cut(m.cell, *part)
        for square, (pos, nrm, idx) in pieces.items():
            if not idx:
                continue
            at, key, new = np.asarray(pos, float), group(mat, *square, own), mat
            lo, hi = at.min(0), at.max(0)

            def out(q, lo=lo, hi=hi):
                """How far the part reaches out of a draw's box."""
                return max(0.0, *(boxes[q][0] - lo), *(hi - boxes[q][1]))

            if key[1] in mesh.SHARED:
                kinds = [(mat[0], k) for k in (key[1], "wall", "trim", "roof")]
                others = [(*k, *key[2:]) for k in (*kinds, ("concrete", "trim"))]
                others = [q for q in others if q in boxes]
                held = [q for q in others if out(q) < 2.0]
                key = held[0] if held else min(others, key=out, default=key)
                new = (key[0], f"{key[1]}_{mat[2][1:]}", mat[2])
            grow(boxes, key, at)
            to = m.parts.setdefault((new, *square, own, guess), ([], [], []))
            k = len(to[0])
            to[0].extend(pos)
            to[1].extend(nrm)
            to[2].extend(k + q for q in idx)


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
            "joint": tinted(q.mat, "#1c1c1c", 0.28 if light(q.mat) else 0.5),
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
