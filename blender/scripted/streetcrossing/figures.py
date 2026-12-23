"""The seven figures of George Segal's Street Crossing, built from measured parts. numpy only.

`figures/<pose>.json` lists the parts of one figure in its own frame: x to its right, y ahead,
z up, metres, the ground at z = 0 and the middle between the feet at x = y = 0. The parts are
worked through in order, like clay on an armature. A part is one shape
  loft   level sections [z, x, y, half-width, front, back, turn] from the hem up, with `hem` as in
         shapes.loft
  tube   a limb along points [x, y, z, radius]
  ball   [x, y, z, half-axis, half-axis, half-axis], turned by `turn`, `tilt`, `roll` degrees
  box    the same with half-sizes
  group  parts of its own, in a frame of its own (`at`, `turn`, `tilt`, `roll`, `size`)
  use    a group kept in figures/common.json (head, hand, shoe); `more` adds parts to it
and what is done with it
  join   added, the seam softened over this width (the default, 0.02)
  cut    taken away, the edge softened over this width
  raise  the surface inside the shape lifted by this much: a hem, a strap, a pocket flap
`ragged` [by, size] makes the shape's own outline uneven, as hand-worked edges are.
Two parts only move the surface that is there already:
  fold   a ridge along a path [x, y, z], `by` high (negative: a groove) and `wide` to each side;
         with `side` [x, y, z] the edge of a layer of cloth that lies on that side of the path,
         running out over `fade` at both ends
  lumps  noise this strong, in bumps of `size`: the hand-worked plaster. `creased` makes it
         rounded ridges with sharp valleys, as cloth creases; `turn`, `tilt`, `roll` give its
         grain, `within` [x, y, z, half-axis, half-axis, half-axis] where it fades out
"""

import json
from functools import cache
from pathlib import Path

import numpy as np
from streetcrossing import shapes, surface

HERE = Path(__file__).resolve().parent / "figures"
FAR = 1.0  # the field where nothing is near
SEAM = 0.02  # the default width of a seam
CLOSER = 0.7  # grid steps at the head, as a part of the others
SHOES = ("shoe", "bent shoe", "boot", "raised shoe", "wedge shoe")
# Soft seams swell on the underside of a shoe as well: every figure ends level with the ground
GROUND = {"name": "ground", "box": [0, 0, -0.1, 2, 2, 0.1], "soft": 0.0, "cut": 0.002}


@cache
def common():
    return json.loads((HERE / "common.json").read_text())


def load(pose):
    """The parts and facts of one figure, its soles cut level with the ground."""
    figure = json.loads((HERE / f"{pose}.json").read_text())
    figure["parts"].append(GROUND)
    return figure


def parts_of(part):
    """The parts of a group, or of the common group it uses and what it adds."""
    own = part.get("group", [])
    return common()[part["use"]] + part.get("more", []) if "use" in part else own


def frame_of(part):
    return shapes.axes(part.get("turn", 0), part.get("tilt", 0), part.get("roll", 0))


def size_of(part):
    """Scale of a group's own frame along its three axes; `mirror` swaps left and right."""
    size = np.broadcast_to(np.asarray(part.get("size", 1.0), float), 3).copy()
    if part.get("mirror"):
        size[0] = -size[0]
    return size


def reach(part):
    """A box round a part: its lowest and highest corner."""
    if "loft" in part:
        r = np.asarray(part["loft"], float)
        wide = np.max(r[:, 3:6], axis=1) * 1.42
        low = [(r[:, 1] - wide).min(), (r[:, 2] - wide).min(), r[:, 0].min()]
        high = [(r[:, 1] + wide).max(), (r[:, 2] + wide).max(), r[:, 0].max()]
        if "hem" in part:
            low[2] -= wide.max() * (abs(part["hem"][0]) + abs(part["hem"][1])) + part["hem"][2]
        return np.array(low), np.array(high)
    if "tube" in part:
        p = np.asarray(part["tube"], float)
        return (p[:, :3] - p[:, 3:]).min(axis=0), (p[:, :3] + p[:, 3:]).max(axis=0)
    if "fold" in part:
        p = np.asarray(part["fold"], float)
        return p.min(axis=0) - part["wide"], p.max(axis=0) + part["wide"]
    if "ball" in part or "box" in part:
        p = np.asarray(part.get("ball", part.get("box")), float)
        out = np.abs(frame_of(part).T) @ p[3:]
        return p[:3] - out, p[:3] + out
    if "within" in part:
        p = np.asarray(part["within"], float)
        return p[:3] - p[3:], p[:3] + p[3:]
    if "group" in part or "use" in part:
        ends = [reach(p) for p in parts_of(part) if not {"lumps", "cut", "raise"} & set(p)]
        low, high = np.min([e[0] for e in ends], axis=0), np.max([e[1] for e in ends], axis=0)
        corner = np.array(np.meshgrid(*zip(low, high, strict=True))).reshape(3, -1)
        world = frame_of(part).T @ (corner * size_of(part)[:, None])
        world += np.array(part.get("at", [0, 0, 0]), float)[:, None]
        return world.min(axis=1), world.max(axis=1)
    return np.full(3, -np.inf), np.full(3, np.inf)


def shape(part, x, y, z, margin, bold):
    """Distance to one part's own shape."""
    if "loft" in part:
        cut = part.get("square", 2.0), part.get("soft", 0.008), part.get("hem")
        return shapes.loft(x, y, z, part["loft"], *cut)
    if "tube" in part:
        return shapes.tube(x, y, z, part["tube"], part.get("flat"))
    if "ball" in part:
        p = part["ball"]
        return shapes.ball(x, y, z, p[:3], p[3:], frame_of(part))
    if "box" in part:
        p = part["box"]
        return shapes.box(x, y, z, p[:3], p[3:], frame_of(part), part.get("soft", 0.01))
    if not {"at", "turn", "tilt", "roll", "size", "mirror"} & set(part):
        return field(parts_of(part), x, y, z, margin, bold)
    size = size_of(part)
    p = shapes.local(x, y, z, part.get("at", [0, 0, 0]), frame_of(part))
    p = [np.asarray(a / s) for a, s in zip(p, size, strict=True)]
    small = np.abs(size).min()
    return field(parts_of(part), *p, margin / small, bold) * small


def window(part, x, y, z, margin):
    """Where in the coordinate arrays a part can matter: slices of a grid, or a mask of points."""
    low, high = reach(part)
    low, high = low - margin, high + margin
    if x.ndim == 3 and x.shape[1:] == (1, 1) and y.shape[0] == 1 and z.shape[0] == 1:
        ends = [
            (np.searchsorted(a.ravel(), lo), np.searchsorted(a.ravel(), hi, side="right"))
            for a, lo, hi in zip((x, y, z), low, high, strict=True)
        ]
        i, j, k = (slice(*e) for e in ends)
        return (i, j, k), (x[i], y[:, j], z[:, :, k])
    keep = (x >= low[0]) & (x <= high[0]) & (y >= low[1]) & (y <= high[1])
    keep = keep & (z >= low[2]) & (z <= high[2])
    return keep, (x[keep], y[keep], z[keep])


def bump(part, x, y, z):
    """Height of a fold: `by` on its path, fading to nothing `wide` away and at its open ends."""
    p = np.asarray(part["fold"], float)
    if "side" in part:
        ends = part.get("fade", 0.0)
        return part["by"] * shapes.lap(x, y, z, p, part["side"], part["wide"], ends=ends)
    if len(p) == 2:
        p = np.insert(p, 1, p.mean(axis=0), axis=0)
    thin = np.zeros(len(p))
    if np.linalg.norm(p[0] - p[-1]) > part["wide"]:  # not a ring
        thin[[0, -1]] = -0.8 * part["wide"]
    away = shapes.tube(x, y, z, np.c_[p, thin], steps=3) / part["wide"]
    return part["by"] * np.maximum(1 - away * away, 0) ** 2


def worked(part, x, y, z):
    """Height of the uneven, hand-worked or creased surface."""
    own = shapes.local(x, y, z, [0, 0, 0], frame_of(part))
    n = shapes.lumps(*own, part["size"], part.get("seed", 1))
    if part.get("creased"):
        n = 1.7 * np.sqrt(n * n + 0.004) - 0.6
    if "within" in part:
        p = part["within"]
        n = n * np.maximum(
            1 - sum(((a - b) / r) ** 2 for a, b, r in zip((x, y, z), p, p[3:], strict=False)), 0
        )
    return part["lumps"] * n


def field(parts, x, y, z, margin=0.04, bold=1.0):
    """Distance to a list of parts, worked through in order. x, y, z are the axes of a grid
    (shapes (n, 1, 1), (1, n, 1), (1, 1, n)) or equal lists of points. `bold` makes folds and
    raised edges that many times as high and leaves the lumps out: that surface is thinned, so
    that the triangles left lie along the lines drawn from the photographs."""
    d = np.full(np.broadcast_shapes(x.shape, y.shape, z.shape), FAR)
    for part in parts:
        wide = max(margin, part.get("join", SEAM) + 0.02)  # a seam works as far out as it is wide
        at, p = window(part, x, y, z, wide)
        here = d[at]
        if here.size == 0:
            continue
        if "fold" in part:
            d[at] = here - bold * bump(part, *p)
            continue
        if "lumps" in part:
            if bold != 1.0:
                continue
            skin = np.abs(here) < 0.03
            q = [np.broadcast_to(a, here.shape)[skin] for a in p]
            here[skin] -= worked(part, *q)
            d[at] = here
            continue
        s = shape(part, *p, wide, bold)
        if "ragged" in part:
            s = s - part["ragged"][0] * shapes.lumps(*p, part["ragged"][1], 3)
        if "cut" in part:
            d[at] = shapes.both(here, -s, part["cut"])
        elif "raise" in part:
            lifted = shapes.both(here - bold * part["raise"], s, part.get("seam", 0.004))
            d[at] = shapes.join(here, lifted, part.get("seam", 0.004))
        else:
            d[at] = shapes.join(here, s, part.get("join", SEAM))
    return d


def lines(parts, step):
    """Grid lines about `step` apart round the parts, closer together round the head."""
    ends = [reach(p) for p in parts if not {"lumps", "cut", "fold", "raise"} & set(p)]
    low = np.min([e[0] for e in ends], axis=0) - 2.5 * step
    high = np.max([e[1] for e in ends], axis=0) + 2.5 * step
    head = next((np.array(p["at"]) for p in parts if p["name"] == "head"), low - 1)
    out = []
    for a, b, h in zip(low, high, head, strict=True):
        line = [a]
        while line[-1] < b:
            line.append(line[-1] + step * (CLOSER if abs(line[-1] - h) < 0.12 else 1))
        out.append(np.array(line))
    return out


def finer(rough, grid):
    """Three times finer grid lines, the rough values on them, and which of the new nodes lie in a
    rough cell the surface can pass through."""
    fine = [np.interp(np.arange(3 * len(a) - 2) / 3, np.arange(len(a)), a) for a in grid]
    near = np.abs(rough) < 1.1 * max(np.diff(a).max() for a in grid)
    for axis in range(3):  # a cell counts when one of its corners is near
        near = np.moveaxis(near, axis, 0)
        near = np.moveaxis(near[:-1] | near[1:], 0, axis)
    for axis in range(3):  # all four nodes of a cell along each axis
        near = np.repeat(np.moveaxis(near, axis, 0), 3, axis=0)
        near = np.concatenate([near, near[-1:]])
        near[1:] |= near[:-1].copy()
        near = np.moveaxis(near, 0, axis)
    return fine, rough[np.ix_(*(np.arange(len(a)) // 3 for a in fine))], near


def solid(parts, step=0.007, bold=1.0):
    """Field on a grid `step` apart, exact only next to the surface."""
    grid = lines(parts, 3 * step)
    x, y, z = grid
    rough = field(parts, x[:, None, None], y[None, :, None], z[None, None, :], bold=bold)
    fine, d, near = finer(rough, grid)
    i, j, k = np.nonzero(near)
    d[near] = field(parts, fine[0][i], fine[1][j], fine[2][k], bold=bold)
    return d, fine


def mesh(parts, step=0.007, bold=1.0):
    """Vertices and quads of a figure, in one closed piece."""
    return surface.largest(*surface.nets(*solid(parts, step, bold)))
