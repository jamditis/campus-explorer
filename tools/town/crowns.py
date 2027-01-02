"""No branch and no trunk in a house: every tree of the plan against all that is built, when all of
it stands. The survey gives a tree's top and its width, not where the trunk is to half a metre, so
a tree whose crown meets a wall or a roof steps away from it, grows narrower, or both, by as little
as will do; one that finds no place goes (UNVERIFIED, each of them).

The crown's outline is the viewer's own (viewer/tree-grow-math.js HABIT), so what is clear here is
clear on the screen.
"""

import math
import re
from pathlib import Path

import numpy as np
from shapely import contains_xy, prepare
from shapely.ops import unary_union

GROWS = Path(__file__).parents[2] / "viewer" / "tree-grow-math.js"
BUILT = ("wall_", "roof_", "window", "stone_", "brick_")  # what houses are made of, by material
RUNS = ("hedge", "fence_")  # what stands in rows, a length beside the next
CELL, LOW = 0.5, 2.0  # metres: a cell of the map of roofs; what is lower is a step or a fence
PORCH = 4.0  # metres over the ground: the highest roof of a porch or a kiosk
FREE = 0.25  # metres between the leaves and a wall
UNEVEN = 1.07  # a crown is so much wider here and there than its outline (`lobes`)
STEPS = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4]
SHARES = [1, 0.92, 0.84, 0.76, 0.68, 0.6, 0.52, 0.45]


def outlines(text=None):
    """{species: half the crown's width at twenty heights, as shares of half its whole width}."""
    text = text or GROWS.read_text()
    out = {}
    for name, body in re.findall(r"^  ([A-Z]\w+): \{(.*?)^  \},", text, re.M | re.S):
        box = float(re.search(r"box: ([\d.]+)", body)[1])
        row = [float(v) for v in re.search(r"outline: \[([^\]]+)\]", body)[1].split(",")]
        out[name] = np.array(row) * 2 / box
    return out


def low_edge(row, high, wide, far):
    """The height over the foot at which a crown `wide` metres in half first reaches each of the
    distances `far` from its axis; without end where it never does. The trunk counts from the
    ground up."""
    z = np.linspace(0, high, 60)
    reach = np.interp(z / high, (np.arange(len(row)) + 0.5) / len(row), row) * wide * UNEVEN
    reach = np.maximum(reach + FREE * (reach > 0.05), 0.35)
    hit = reach >= np.asarray(far)[..., None]
    return np.where(hit.any(-1), z[hit.argmax(-1)], np.inf)


class Roofs:
    """How high what is built reaches over each cell of the map."""

    def __init__(self, mesh, ground):
        self.lo, self.top = self.cells(mesh, BUILT)
        self.ground = ground
        # a porch or a kiosk has a roof of trim: what is as low as that is no balcony
        self.trim = self.cells(mesh, ("trim_",))

    @staticmethod
    def cells(mesh, names):
        """The corner of the map and the highest point of what `names` make in each of its cells."""
        spots = [np.empty((0, 3))]
        for (mat, *_), (pos, _, idx) in mesh.parts.items():
            if not mat[1].startswith(names) or not idx:
                continue
            t = np.asarray(pos, float)[np.asarray(idx).reshape(-1, 3)]
            side = np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1)
            cuts = np.ceil(side / (CELL * 0.8)).astype(int).clip(1, 200)
            for n in np.unique(cuts):
                a, b = np.meshgrid(np.arange(n + 1), np.arange(n + 1))
                a, b = a[a + b <= n] / n, b[a + b <= n] / n
                k = np.stack([a, b, 1 - a - b], 1)
                spots.append(np.einsum("kc,tcx->tkx", k, t[cuts == n]).reshape(-1, 3))
        at = np.concatenate(spots)
        lo = np.floor(at[:, :2].min(0) / CELL) - 1 if len(at) else np.zeros(2)
        ij = (at[:, :2] / CELL - lo).astype(int)
        size = ij.max(0) + 2 if len(at) else (1, 1)
        top = np.full(size, -np.inf)
        np.maximum.at(top, (ij[:, 0], ij[:, 1]), at[:, 2])
        return lo, top

    def near(self, x, y, r):
        """(x, y, top) of the cells within `r` that carry something higher than a fence."""
        i0, j0 = (np.floor(np.array([x - r, y - r]) / CELL) - self.lo).astype(int)
        i1, j1 = (np.ceil(np.array([x + r, y + r]) / CELL) - self.lo).astype(int)
        a, b = max(i0, 0), max(j0, 0)
        part = self.top[a : max(i1, 0), b : max(j1, 0)]
        i, j = np.nonzero(part > self.ground(x, y) + LOW)
        q = np.stack([i + a, j + b], 1)
        return np.column_stack([(q + self.lo + 0.5) * CELL, part[i, j]])

    def over(self, x, y, r=0.1):
        """Whether a house, or a roof of trim no higher than a porch's, stands over (x, y)."""
        at = np.array([(x + i, y + j) for i in (-r, r) for j in (-r, r)])
        for (lo, top), most in (((self.lo, self.top), np.inf), (self.trim, PORCH)):
            i, j = np.floor(at / CELL - lo).astype(int).T
            if min(i.min(), j.min()) < 0 or i.max() >= len(top) or j.max() >= len(top[0]):
                continue
            high = top[i, j] - self.ground(x, y)
            if ((high > LOW) & (high < most)).all():
                return True
        return False


def inside(near, x, y, z, high, wide, row):
    """How many cells of the houses near the crown of a tree reaches into."""
    if not len(near):
        return 0
    far = np.maximum(np.hypot(near[:, 0] - x, near[:, 1] - y) - CELL / 2, 0)
    return int((low_edge(row, high, wide, far) + z < near[:, 2]).sum())


def clear(m, p, say=print):
    """Puts the trees of the plan clear of what `m` holds. Returns how many (stood in a house, moved
    or narrower, taken out)."""
    kinds, rows = p.d["kinds"], outlines()
    roofs = Roofs(m, p.z)
    laid = getattr(p, "laid", {})
    hard = unary_union([laid.get(k) or p.shape(k) for k in ("road", "pave", "lot", "yard")])
    close = hard.buffer(0.5, quad_segs=2)
    prepare(hard)
    prepare(close)
    things = [r[1:3] for r in p.props.rows] if getattr(p, "props", None) else []
    grates = [r[1:3] for r in p.props.rows if r[0] == "grate_tree"] if things else []
    things = np.array(things or [(1e9, 1e9)])
    out, bad, moved, gone = [], 0, 0, 0
    for t in p.d["trees"]:
        x, y, high, wide, k = t[:5]
        near = roofs.near(x, y, wide * 1.2 + STEPS[-1] + 1)
        row = rows.get(kinds[k])
        if row is None or not inside(near, x, y, p.z(x, y), high, wide, row):
            out.append(t)
            continue
        bad += 1
        fixed = any(math.dist(g, (x, y)) < 0.6 for g in grates) or contains_xy(hard, x, y)
        others = [q[:2] for q in p.d["trees"] if q is not t and math.dist(q[:2], (x, y)) < 9]
        others = np.array(others or [(1e9, 1e9)])
        found = place(near, p, close, things, others, (x, y, high, wide), row, fixed)
        if not found:  # a tree so near a wall is a slim one
            slim = kinds.index("PinOak") if "PinOak" in kinds else k
            found = place(near, p, close, things, others, (x, y, high * 0.8, wide * 0.7),
                          rows[kinds[slim]], fixed)  # fmt: skip
            k = slim if found else k
        if not found:
            gone += 1
            continue
        moved += 1
        out.append([*found, k, *t[5:]])
    p.d["trees"] = out
    if len(things) and getattr(p, "props", None):
        say(f"{open_hedges(p, roofs)} hedges, fences and carts stood in houses: taken out")
    say(f"crowns: {bad} of {len(out) + gone} trees stood in a house: {moved} moved or narrower, "
        f"{gone} taken out")  # fmt: skip
    return bad, moved, gone


def open_hedges(p, roofs=None):
    """A length of hedge or fence with a trunk in it is left out: the tree was there first. So is a
    parked car whose side touches one, and a hedge, a fence or a cart that stands in a house (a
    module by hand can reach past the plan's outline)."""
    trunks = np.array([t[:2] for t in p.d["trees"]] or [(1e9, 1e9)])
    keep, says, sunk = [], {}, 0
    for n, row in enumerate(p.props.rows):
        kind, x, y, _, turn = row[:5]
        if kind.startswith((*RUNS, "car_")):
            deep, long = (2.75, 1.15) if kind.startswith("car_") else (0.55, 1.5)
            c, s = math.cos(turn), math.sin(turn)
            u = (trunks - (x, y)) @ np.array([[c, -s], [s, c]])  # along its face, along its run
            if ((abs(u[:, 0]) < deep) & (abs(u[:, 1]) < long)).any():
                continue
        if roofs and kind.startswith((*RUNS, "cart_")) and roofs.over(x, y):
            sunk += 1
            continue
        if n in p.props.says:
            says[len(keep)] = p.props.says[n]
        keep.append(row)
    p.props.rows, p.props.says = keep, says
    return sunk


def place(near, p, close, things, others, tree, row, fixed):
    """The nearest spot and the widest crown that will do: [x, y, height, half width] or None."""
    x, y, high, wide = tree
    best = None
    for step in [0] if fixed else STEPS:
        for a in range(16 if step else 1):
            q = x + step * math.cos(a * math.pi / 8), y + step * math.sin(a * math.pi / 8)
            if step and (
                contains_xy(close, *q)
                or np.hypot(*(things - q).T).min() < 0.7
                or np.hypot(*(others - q).T).min() < min(3.0, np.hypot(*(others - (x, y)).T).min())
            ):
                continue
            for share in SHARES:
                cost = step + 9 * (1 - share)
                if best and cost >= best[0]:
                    break
                if wide * share < 0.7:
                    break
                tall = high * (1 - 0.35 * (1 - share))
                if not inside(near, *q, p.z(*q), tall, wide * share, row):
                    best = cost, [round(q[0], 2), round(q[1], 2), round(tall, 1),
                                  round(wide * share, 2)]  # fmt: skip
                    break
    return best and best[1]
