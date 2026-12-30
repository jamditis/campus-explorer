"""The forms a prop of the street kit is made of, as triangles. Pure but for numpy.

A prop stands on the ground at the origin: metres, x is the way it faces (a bench's sitter, a
lamp's arm and a sign look along x, a car drives along x), y to its left, z up. Every call takes a
`mat` (one of MATS) and a colour '#rrggbb'. Normals are worked out at the end: faces that meet at
less than `CREASE` are one round surface, so a form needs only its points.

LOD: a prop is built three times, `lod` 0 (seen from 1 m on), 1 (from about 18 m) and 2 (from about
70 m, where it is some 30 pixels high: its outline and its colours). `most` in `prop` is the most
triangles that each may have.
"""

import json
import math
from contextlib import contextmanager
from pathlib import Path

import numpy as np

CREASE = math.cos(math.radians(38))
# what the viewer makes of each: viewer/props.js
MATS = (
    "paint",  # painted metal, plastic, stone, wood, soil: its colour alone
    "gloss",  # a car's body: the colour times the instance's own tint
    "glass",  # a car's window, a shelter's pane: dark and smooth
    "lens",  # the glass of a street lamp over a road, lit after dark
    "globe",  # the glass of a walk lamp, lit after dark
    "leaf",  # a clipped or round bush: a closed body, the viewer draws the leaves on it
    "hedge",  # the same for a hedge with level sides
)
PROPS = {}
ASSETS = Path(__file__).with_name("assets")


def prop(name, most=(1800, 450, 70), solid=None, reach=260, unverified=True):
    """Registers a prop. `solid`: (x0, y0, x1, y1, height) of the box that a walker cannot enter, or
    None. `reach`: metres past which it is not drawn. `unverified`: its form is a guess for the
    place, and not read from a photograph of the thing there."""

    def keep(fn):
        assert name not in PROPS, name
        PROPS[name] = {"make": fn, "most": most, "solid": solid, "reach": reach,
                       "unverified": unverified, "about": (fn.__doc__ or "").strip()}  # fmt: skip
        return fn

    return keep


def linear(c):
    v = np.array([int(c[i : i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def shade(c, k):
    """A colour `k` times as light."""
    return "#" + "".join(
        f"{min(255, max(0, round(int(c[i : i + 2], 16) * k))):02x}" for i in (1, 3, 5)
    )


class Shape:
    def __init__(self):
        self.tri, self.col, self.at = {}, {}, [np.eye(4)]

    # ---- where the next form goes ----
    @contextmanager
    def move(self, x=0.0, y=0.0, z=0.0, turn=0.0, pitch=0.0, roll=0.0, scale=1.0):
        """What is added inside stands at (x, y, z), turned anticlockwise about z by `turn`, then
        its nose pushed down by `pitch` (about y) and rolled about x, in degrees. A scale of -1
        along one axis (a 3-tuple) mirrors."""
        a, b, c = (math.radians(v) for v in (turn, pitch, roll))
        rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
        rx = np.array([[1, 0, 0], [0, math.cos(c), -math.sin(c)], [0, math.sin(c), math.cos(c)]])
        m = np.eye(4)
        m[:3, :3] = rz @ ry @ rx @ np.diag(np.broadcast_to(scale, 3).astype(float))
        m[:3, 3] = x, y, z
        self.at.append(self.at[-1] @ m)
        try:
            yield self
        finally:
            self.at.pop()

    # ---- forms ----
    def tris(self, pts, faces, mat, colour):
        """Triangles by their corners' numbers, anticlockwise from outside. `colour`: one, or one
        for each face."""
        assert mat in MATS, mat
        if not len(faces):
            return
        m = self.at[-1]
        p = np.asarray(pts, float) @ m[:3, :3].T + m[:3, 3]
        t = p[np.asarray(faces, int)]
        if np.linalg.det(m[:3, :3]) < 0:
            t = t[:, ::-1]
        area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
        if isinstance(colour, str):
            c = np.broadcast_to(linear(colour), (len(t), 3))
        else:
            c = np.array([linear(v) for v in colour])
        self.tri.setdefault(mat, []).append(t[area > 1e-9])
        self.col.setdefault(mat, []).append(c[area > 1e-9])

    def poly(self, pts, mat, colour):
        """A flat convex face, anticlockwise from outside."""
        self.tris(pts, [(0, i, i + 1) for i in range(1, len(pts) - 1)], mat, colour)

    def box(self, c, size, mat, colour, bevel=0.0):
        """A box round its middle `c`, with its upright and level edges cut by `bevel`."""
        h = np.array(size) / 2
        if bevel <= 0:
            s = [(x, y, z) for z in (-1, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            q = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            f = [t for a, b, d, e in q for t in ((a, b, d), (a, d, e))]
            self.tris(np.array(s) * h + c, f, mat, colour)
            return
        b = min(bevel, *(h * 0.98))
        rows = []
        for z, k in ((-h[2], b), (-h[2] + b, 0), (h[2] - b, 0), (h[2], b)):
            x, y = h[0] - k, h[1] - k
            rows.append([(c[0] + i, c[1] + j, c[2] + z) for i, j in (
                (-x + b, -y), (x - b, -y), (x, -y + b), (x, y - b), (x - b, y), (-x + b, y),
                (-x, y - b), (-x, -y + b))])  # fmt: skip
        self.loft(rows, mat, colour)

    def loft(self, rows, mat, colour, caps=True, closed=True):
        """A skin over rings of the same number of points, each anticlockwise seen from the side the
        rings go toward (from above, when they go up). `colour`: one, or one for each gap between
        two rings. `closed`: False for a sheet whose rows are open lines. `caps`: both ends shut
        (convex rings only), or (first, last)."""
        n, pts = len(rows[0]), [p for r in rows for p in r]
        span = n if closed else n - 1
        for i in range(len(rows) - 1):
            f = []
            for j in range(span):
                a, b = i * n + j, i * n + (j + 1) % n
                f += [(a, b, b + n), (a, b + n, a + n)]
            self.tris(pts, f, mat, colour if isinstance(colour, str) else colour[i])
        ends = (caps, caps) if isinstance(caps, bool) else caps
        one = colour if isinstance(colour, str) else None
        if ends[0]:
            self.poly(list(rows[0])[::-1], mat, one or colour[0])
        if ends[1]:
            self.poly(list(rows[-1]), mat, one or colour[-1])

    def lathe(self, profile, mat, colour, n=12, at=(0, 0), turn=0.0, squash=1.0):
        """A form turned round the upright axis at `at`: `profile` is [(radius, height), ...] from
        below to above. A radius of 0 shuts it; an open end is not shut. `squash`: y against x."""
        rows = []
        for r, z in profile:
            a = [turn + 2 * math.pi * i / n for i in range(n)]
            rows.append([(at[0] + max(r, 0) * math.cos(t), at[1] + max(r, 0) * math.sin(t) * squash,
                          z) for t in a])  # fmt: skip
        self.loft(rows, mat, colour, caps=False)

    def tube(self, path, r, mat, colour, n=8, caps=True):
        """A round bar along `path` (points); `r` one radius or one for each point. n=4 is a square
        bar."""
        p = np.asarray(path, float)
        rr = np.broadcast_to(r, len(p))
        step = np.diff(p, axis=0)
        step = step / np.linalg.norm(step, axis=1)[:, None]
        way = np.vstack([step[:1], step[:-1] + step[1:], step[-1:]])
        way = way / np.linalg.norm(way, axis=1)[:, None]
        side = np.cross(way[0], (0, 0, 1.0))
        if np.linalg.norm(side) < 1e-3:
            side = np.array([1.0, 0, 0])
        rows, turn = [], math.pi / n
        for i in range(len(p)):
            side = side - way[i] * side.dot(way[i])
            side = side / np.linalg.norm(side)
            up = np.cross(side, way[i])
            # a mitred corner stays as thick as the bar
            wide = 1 / max(0.35, abs(way[i].dot(step[min(i, len(step) - 1)])))
            a = [turn + 2 * math.pi * k / n for k in range(n)]
            rows.append(
                [tuple(p[i] + rr[i] * wide * (math.cos(t) * up + math.sin(t) * side)) for t in a]
            )
        self.loft(rows, mat, colour, caps)

    def ball(self, c, r, mat, colour, n=10, rings=6, low=-1.0, high=1.0):
        """An ellipsoid with the half axes `r` (one or three), cut at the heights `low` and `high`
        (-1 its foot, 1 its top); a cut is left open."""
        r = np.broadcast_to(r, 3)
        rows = []
        for i in range(rings + 1):
            s = math.asin(low) + (math.asin(high) - math.asin(low)) * i / rings
            rows.append(
                [
                    (
                        c[0] + r[0] * math.cos(s) * math.cos(t),
                        c[1] + r[1] * math.cos(s) * math.sin(t),
                        c[2] + r[2] * math.sin(s),
                    )
                    for t in np.arange(n) * 2 * math.pi / n
                ]
            )
        self.loft(rows, mat, colour, caps=False)

    def plate(self, outline, t, mat, colour, back=None):
        """A flat sheet in the y-z plane that looks along x: `outline` [(y, z), ...] anticlockwise
        as its reader sees it (y runs to the reader's right... so give it as seen from +x, with y
        growing to the left of the thing), `t` thick; `back`: the colour of its rear and rim."""
        area = sum(
            a[0] * b[1] - b[0] * a[1]
            for a, b in zip(outline, [*outline[1:], outline[0]], strict=True)
        )
        o = list(outline) if area > 0 else list(outline)[::-1]
        front, rear = [(t / 2, y, z) for y, z in o], [(-t / 2, y, z) for y, z in o]
        self.poly(front, mat, colour)
        self.poly(rear[::-1], mat, back or colour)
        n = len(o)
        for i in range(n):
            j = (i + 1) % n
            self.poly([rear[i], rear[j], front[j], front[i]], mat, back or colour)

    def taken(self, name, lod, mat="paint", tint=None):
        """A ready CC0 model that kit_take.mjs made small (assets/NAME.json); `tint`: one colour for
        all of it, its own light and dark kept."""
        d = json.loads((ASSETS / f"{name}.json").read_text())[lod]
        p, c = np.array(d["p"]).reshape(-1, 3) / 1000, np.array(d["c"]).reshape(-1, 3)
        f = np.array(d["f"]).reshape(-1, 3)
        k = c[f].mean(1)
        if tint:
            grey = k.mean(1) / max(1, k.mean())
            k = np.clip(
                np.array([int(tint[i : i + 2], 16) for i in (1, 3, 5)]) * grey[:, None], 0, 255
            )
        self.tris(p, f, mat, ["#" + bytes(int(v) for v in r).hex() for r in k])

    # ---- the end ----
    def count(self):
        return sum(len(t) for v in self.tri.values() for t in v)

    def done(self):
        """{mat: (points, normals, linear colours, faces)}, points shared where all three agree."""
        out = {}
        for mat, parts in self.tri.items():
            t, c = np.concatenate(parts), np.concatenate(self.col[mat])
            if not len(t):
                continue
            face = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            unit = face / np.linalg.norm(face, axis=1)[:, None]
            key = np.unique(
                np.round(t.reshape(-1, 3) / 5e-5).astype(np.int64), axis=0, return_inverse=True
            )[1].ravel()
            order = np.argsort(key, kind="stable")
            ends = np.flatnonzero(np.diff(key[order])) + 1
            nrm = np.empty((len(key), 3))
            for g in np.split(order, ends):
                f = g // 3
                near = unit[f] @ unit[f].T > CREASE
                s = near @ face[f]
                nrm[g] = s / np.linalg.norm(s, axis=1)[:, None]
            pos, col = t.reshape(-1, 3), np.repeat(c, 3, axis=0)
            row = np.round(np.hstack([pos * 2e4, nrm * 500, col * 4000])).astype(np.int64)
            _, first, idx = np.unique(row, axis=0, return_index=True, return_inverse=True)
            out[mat] = pos[first], nrm[first], col[first], idx.reshape(-1, 3)
        return out
