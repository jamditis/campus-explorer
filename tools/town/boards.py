"""Words on their boards: each block of words of a town's mesh.Mesh is fitted to the face behind it
(tests/py/test_town_fit.py). `letters.write` notes every word; `fit` runs once, when all is built.

A word's board is the flat face of one material straight behind it. Words that stand close together
on a board are a block, and a block moves and shrinks as one. Round it stays MARGIN of the board's
height, at the most half a letter; on a wall, MARGIN of a letter. Three things are faults: a block
that would get smaller than LEAST, a word that stands half on a face, and one that lies over
another. They need a second line, another board, or `free` (letters before a wall that reach over
its openings)."""

import itertools

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import box
from shapely.ops import unary_union

MARGIN, LEAST = 0.12, 0.6
WALL = 4, 1.5  # a face so many times as high and as wide as its words is a wall and no board
DEEP, LEVEL = 0.3, 0.004  # metres: how far behind a word its board can lie; what is one plane
SPOTS = [(a, b) for a in (0.1, 0.3, 0.5, 0.7, 0.9) for b in (0.25, 0.5, 0.75)]


class Word:
    """A word as it was drawn: its text, the points of its part from `a` to `b`, the middle of its
    foot, its directions along and out, its box (along and up from that middle) and its capitals."""

    def __init__(self, text, part, a, b, foot, along, out, rect, high, free=False):
        self.text, self.part, self.a, self.b, self.free = text, part, a, b, free
        self.foot, self.along, self.out = np.array(foot), np.array(along), np.array(out)
        self.rect, self.high = rect, high

    def over(self, other):
        """Whether it lies over another word of its board."""
        off = other.foot - self.foot
        s, z = float(off @ self.along), float(off[2])
        a, b = box(*self.rect), box(*other.rect)
        part = a.intersection(shapely.affinity.translate(b, s, z)).area
        return abs(off @ self.out) < 2e-3 and part > 0.05 * min(a.area, b.area)


def faces(m, words):
    """(corners, normals, materials) of the upright triangles of a mesh that are not letters."""
    taken = {}
    for w in words:
        taken.setdefault(id(w.part[0]), []).append((w.a, w.b))
    pts, ways, mats = [], [], []
    for key, (pos, nrm, idx) in m.parts.items():
        if not idx:
            continue
        idx = np.asarray(idx, int).reshape(-1, 3)
        up = np.asarray(nrm, float)
        keep = np.abs(up[idx[:, 0], 2]) < 0.02
        for a, b in taken.get(id(pos), ()):
            keep &= (idx[:, 0] < a) | (idx[:, 0] >= b)
        idx = idx[keep]
        pts.append(np.asarray(pos, float)[idx])
        ways.append(up[idx[:, 0], :2])
        mats += [key[0]] * len(idx)
    number = {mat: k for k, mat in enumerate(dict.fromkeys(mats))}
    return np.concatenate(pts), np.concatenate(ways), np.array([number[q] for q in mats])


def behind(w, pts, ways, mats, tree):
    """(the face behind a word in the word's own frame, its plane, whether it is a board): the plane
    of one material that most of its SPOTS see first, else the nearest that holds more than half of
    the word. None without any."""
    x0, z0, x1, z1 = w.rect
    reach = max(4.0, 1.5 * (x1 - x0))
    (x, y, z), u, n = w.foot, w.along, w.out
    near = tree.query(box(x - reach, y - reach, x + reach, y + reach))
    near = near[(ways[near] @ n[:2] > 0.9995)]
    near = near[(pts[near, :, 2].min(1) < z + z1 + 3) & (pts[near, :, 2].max(1) > z + z0 - 3)]
    off = pts[near] - w.foot
    deep = -(off @ n)
    flat = (np.ptp(deep, axis=1) < LEVEL) & (deep[:, 0] > 2e-4) & (deep[:, 0] < DEEP)
    near, off, deep = near[flat], off[flat], deep[flat, 0]
    if not len(near):
        return None
    tri = shapely.polygons(np.stack([off @ u, off[:, :, 2]], -1))
    planes = []  # [material, depth, how many spots see it first]
    for a, b in SPOTS:
        spot = shapely.Point(x0 + (x1 - x0) * a, z0 + (z1 - z0) * b)
        hit = np.flatnonzero(shapely.intersects(tri, spot))
        for k in hit[np.argsort(deep[hit])]:
            mat, d = mats[near[k]], deep[k]
            old = next((q for q in planes if q[0] == mat and abs(q[1] - d) < LEVEL), None)
            if old is None:
                planes.append(old := [mat, d, 0])
            old[2] += bool(k == hit[np.argmin(deep[hit])])
    own, half = box(*w.rect), None
    most = len(SPOTS) / 2
    planes.sort(key=lambda q: (q[2] <= most, q[1]))  # what most spots see first, then the nearest
    for mat, d, _ in planes:
        same = (np.abs(deep - d) < LEVEL) & (mats[near] == mat)
        whole = unary_union(shapely.buffer(tri[same], 1e-3, join_style="mitre"))
        face = max(shapely.get_parts(whole), key=lambda g: g.intersection(own).area)
        part = face.intersection(own).area / own.area
        if part > 0.5:
            return face, round(float(w.foot @ n - d), 2), True
        half = half or (part > 0.02 and (face, 0.0, False))
    return half or None


def room(face, rect):
    """How far a box can go (left, right, down, up; metres from 0) before it leaves the face."""
    x0, z0, x1, z1 = rect
    a, c, b, d = face.bounds
    gaps = [g.bounds for g in shapely.get_parts(box(a - 9, z0, b + 9, z1).difference(face))]
    mid = (x0 + x1) / 2
    left = max([g[2] for g in gaps if g[0] + g[2] < 2 * mid], default=a)
    right = min([g[0] for g in gaps if g[0] + g[2] >= 2 * mid], default=b)
    x0, x1 = max(x0, left + 1e-3), min(x1, right - 1e-3)
    gaps = [g.bounds for g in shapely.get_parts(box(x0, c - 9, x1, d + 9).difference(face))]
    mid = (z0 + z1) / 2
    low = max([g[3] for g in gaps if g[1] + g[3] < 2 * mid], default=c)
    high = min([g[1] for g in gaps if g[1] + g[3] >= 2 * mid], default=d)
    return left, right, low, high


def middle(rows):
    a = np.array(rows)
    return (a[:, 0].min() + a[:, 2].max()) / 2, (a[:, 1].min() + a[:, 3].max()) / 2


def placed(face, rows, highs, k):
    """The move (along, up) that puts a block of boxes, `k` times as large, on the face with its
    margin, the shortest there is; None when it has no room."""
    cx, cz = middle(rows)
    rows = [(cx + (a - cx) * k, cz + (b - cz) * k, cx + (c - cx) * k, cz + (d - cz) * k)
            for a, b, c, d in rows]  # fmt: skip
    wide, tall = (max(q[i + 2] for q in rows) - min(q[i] for q in rows) for i in (0, 1))
    go = [0.0, 0.0]
    for _ in range(3):  # the free room is another one where the block has moved to
        lo, hi = [-np.inf, -np.inf], [np.inf, np.inf]
        for (a, b, c, d), high in zip(rows, highs, strict=True):
            at = a + go[0], b + go[1], c + go[0], d + go[1]
            left, right, low, up = room(face, at)
            gap = min(MARGIN * (up - low), high * k / 2)
            if up - low > WALL[0] * tall and right - left > WALL[1] * wide:
                gap = MARGIN * high * k
            lo = [max(lo[0], left + gap - a), max(lo[1], low + gap - b)]
            hi = [min(hi[0], right - gap - c), min(hi[1], up - gap - d)]
        if lo[0] > hi[0] + 1e-6 or lo[1] > hi[1] + 1e-6:
            return None
        new = [min(max(0.0, a), b) for a, b in zip(lo, hi, strict=True)]
        if np.allclose(new, go, atol=1e-5):
            return new
        go = new
    return go


def sized(face, rows, highs):
    """(size, move along, move up) of a block on a face: as large as it was when it has room."""
    go = placed(face, rows, highs, 1.0)
    if go is not None:
        return 1.0, *go
    low, high, best = 0.05, 1.0, None
    for _ in range(12):
        k = (low + high) / 2
        go = placed(face, rows, highs, k)
        low, high, best = (k, high, (k, *go)) if go is not None else (low, k, best)
    return best


def blocks(rows):
    """The boxes that stand over one another with less than a line between them, or in one line with
    less than two letters' height between them, as lists of their numbers."""
    out = []
    for i, (a, b, c, d) in enumerate(rows):
        mine = [i]
        for other in [*out]:
            for j in other:
                e, f, g, h = rows[j]
                tall = min(d - b, h - f)
                aside, over = max(a, e) - min(c, g), max(b, f) - min(d, h)
                if (aside < 0 and over < 1.2 * tall) or (aside < 2 * tall and over < -0.7 * tall):
                    mine += other
                    out.remove(other)
                    break
        out.append(mine)
    return out


def fit(m):
    """Fits the words of a mesh to their boards, in place. Returns what it did and what is wrong, as
    lines of text with the words and where they are (metres of the place's frame)."""
    did, wrong, boards = [], [], {}
    if not m.words:
        return did, wrong
    pts, ways, mats = faces(m, m.words)
    low, high = pts[:, :, :2].min(1), pts[:, :, :2].max(1)
    tree = shapely.STRtree(shapely.box(*(low - 1e-3).T, *(high + 1e-3).T))

    def name(w, text=None):
        return f"{text or w.text!r} at {w.foot[0]:.1f}, {w.foot[1]:.1f}"

    for w in m.words:
        got = None if w.free else behind(w, pts, ways, mats, tree)
        if got is None:
            continue
        face, plane, good = got
        if not good:
            if box(*w.rect).intersection(face).area > 0.02 * box(*w.rect).area:
                wrong.append(f"{name(w)} stands half on a face")
            continue
        # in a frame that all words of the board share
        s, z = float(w.foot @ w.along), float(w.foot[2])
        face = shapely.affinity.translate(face, s, z)
        row = (w.rect[0] + s, w.rect[1] + z, w.rect[2] + s, w.rect[3] + z)
        way = round(float(np.arctan2(w.out[1], w.out[0])), 2)
        key = way, plane, *(round(v, 1) for v in face.bounds)
        boards.setdefault(key, (face, []))[1].append((w, row))
    for face, rows in boards.values():
        for some in blocks([row for _, row in rows]):
            words, own = [rows[i][0] for i in some], [rows[i][1] for i in some]
            got = sized(face, own, [w.high for w in words])
            for w, v in itertools.combinations(words, 2):
                if w.text != v.text and w.over(v):
                    wrong.append(f"{name(w)} lies over {v.text!r}")
            names = name(words[0], " / ".join(dict.fromkeys(w.text for w in reversed(words))))
            if got is None or got[0] < LEAST:
                wrong.append(f"{names} has no room on its board")
                continue
            k, along, up = got
            if k == 1 and not along and not up:
                continue
            did.append((names, k, along, up))
            cx, cz = middle(own)
            for w in words:
                u, pos = w.along, w.part[0]
                for i in range(w.a, w.b):
                    p = np.array(pos[i])
                    s, z = p @ u - cx, p[2] - cz
                    p = p + u * (s * (k - 1) + along) + np.array([0, 0, z * (k - 1) + up])
                    pos[i] = tuple(map(float, p))
                s, z = w.foot @ u - cx, w.foot[2] - cz
                w.foot = w.foot + u * (s * (k - 1) + along) + [0, 0, z * (k - 1) + up]
                w.rect, w.high = tuple(v * k for v in w.rect), w.high * k
    return did, wrong
