"""Roofs of shingles in courses: a closed board and over it course upon course, each lifted at its
foot over the one below. Pure; a roof is a flat convex ring of (s, u, z), anticlockwise as seen from
outside. The courses are open toward the board."""

import math
import random

from facade.patchwork import _edges
from route46.sheets import sheet

from .stones import cut

UP = (0.0, 0.0, 1.0)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def _unit(a):
    n = math.sqrt(_dot(a, a))
    return tuple(x / n for x in a)


def axes(ring):
    """A corner of the face, the level way along it, the way up it, and the way out of it."""
    n = [0.0, 0.0, 0.0]
    for p, q in _edges(ring):
        for k in range(3):
            i, j = (k + 1) % 3, (k + 2) % 3
            n[k] += (p[i] - q[i]) * (p[j] + q[j])
    out = _unit(n)
    along = _unit(_cross(UP, out))
    return ring[0], along, _cross(out, along), out


def courses(ring, step, lift, tones, seed=1, tab=None):
    """{what: faces}. `tones` are [(material, share), ...]; with `tab`, the length of a run of
    shingles, each run draws its own, else each course does."""
    at, along, up, out = axes(ring)
    flat = []
    for p in ring:
        d = tuple(a - b for a, b in zip(p, at, strict=True))
        flat.append((_dot(d, along), _dot(d, up)))
    chance, made = random.Random(seed), {}
    names, shares = zip(*tones, strict=True)
    low, high = min(p[1] for p in flat), max(p[1] for p in flat)
    n = max(1, round((high - low) / step))
    step = (high - low) / n

    def put(a, d, h):
        return tuple(
            o + a * x + d * y + h * z for o, x, y, z in zip(at, along, up, out, strict=True)
        )

    for i in range(n):
        d0, d1 = low + i * step, low + (i + 1) * step
        strip, _ = cut(flat, (0, d0), (1, d0)) if i else (flat, None)
        _, strip = cut(strip, (0, d1), (1, d1)) if i < n - 1 else (None, strip)
        runs = [strip]
        if tab:
            a, end = min(p[0] for p in strip), max(p[0] for p in strip)
            a += tab * chance.uniform(0.3, 1)
            while a < end - 0.3 * tab:
                off, runs[-1] = cut(runs[-1], (a, 0), (a, 1))
                runs[-1:] = [off, runs[-1]]
                a += tab * chance.uniform(0.6, 1.4)
        for run in runs:
            run = [p for p, q in _edges(run) if math.dist(p, q) > 1e-6]
            if len(run) < 3:
                continue
            faces = made.setdefault(chance.choices(names, shares)[0], [])
            faces.append([put(a, d, 0.03 + lift * (d1 - d) / step) for a, d in run])
            for p, q in _edges(run):
                if abs(p[1] - d0) + abs(q[1] - d0) < 1e-6:
                    faces.append(
                        [put(*p, 0), put(*q, 0), put(*q, lift + 0.03), put(*p, lift + 0.03)]
                    )
    return made


def parts(plan):
    """[(label, pieces, rods)]: the boards of the `roofs`, and their courses under a label of their
    own."""
    out = {}
    for k, v in enumerate(plan["roofs"]):
        ring, name = [tuple(p) for p in v["ring"]], v.get("part", "_roof")
        out.setdefault(name, {}).setdefault(v["under"], []).extend(sheet(ring, v["thick"]))
        for what, faces in courses(
            ring, v["step"], v["lift"], v["tones"], k + 7, v.get("tab")
        ).items():
            out.setdefault("_shingles" + name, {}).setdefault(what, []).extend(faces)
    return [(label, list(made.items()), []) for label, made in out.items()]
