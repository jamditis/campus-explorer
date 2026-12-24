"""What stands at the doors: steps, ramps with their rails, the roofs' posts and brackets, lamps and
letter boxes. Pure: {material key: faces}."""

import math
from itertools import pairwise

from facade import fitted
from facade.beams import beam, box, slab
from facade.lapped import upright
from facade.lines import Line
from facade.masonry import prism

from .planes import side


def steps(n):
    """A flight against a wall with a landing at its head, in one solid."""
    face = side(n["side"], n["wall"])
    top, out, rise = n["top"], -n["landing"], (n["top"] - n["ground"]) / n["rises"]
    ring = [(0.05, n["ground"] - 0.5), (0.05, top), (out, top)]
    for _ in range(n["rises"] - 1):
        top -= rise
        ring += [(out, top), (out - n["tread"], top)]
        out -= n["tread"]
    ring.append((out, n["ground"] - 0.5))
    return {n["key"]: beam(upright(face.line), ring, *face.a(n["at"]))}


def deck(n):
    """A ramp or a landing of any profile: `profile` is its upper side, [(place, z), ...], along
    the wall that looks `side`; it lies between two places across it and goes down to `foot`."""
    face = side(n["side"], n["wall"])
    ring = [(face.sign * p, z) for p, z in n["profile"]]
    ring = ring if ring[0][0] > ring[-1][0] else ring[::-1]
    solid = [(ring[-1][0], n["foot"]), (ring[0][0], n["foot"]), *ring]
    return {n["key"]: slab(upright(face.line), solid, *n["deep"])}


def block(n):
    face = side(n["side"], n["wall"])
    return {n["key"]: box(upright(face.line), face.a(n["at"]), n["deep"], n["z"])}


def post(n):
    out, half = [], n["wide"] / 2
    for s, u in n["at"]:
        ring = [
            (s - half, u - half),
            (s + half, u - half),
            (s + half, u + half),
            (s - half, u + half),
        ]
        out += prism(ring, *n["z"])
    return {n["key"]: out}


def bracket(n):
    """Triangular brackets under a hood: `reach` out and `tall`, one at each place."""
    face, out = side(n["side"], n["wall"]), []
    r, z, t = n["reach"], n["z"], n["tall"]
    ring = [(0.03, z - t), (0.03, z), (-r, z), (-r, z - 0.07), (-0.06, z - t)]
    for p in n["at"]:
        a = face.sign * p
        out += beam(upright(face.line), ring, a - 0.035, a + 0.035)
    return {n["key"]: out}


def pediment(n):
    """The gable of a hood: a panel under its rakes on a level cornice."""
    face = side(n["side"], n["wall"])
    a, half, (z0, z1) = face.sign * n["middle"], n["half"], n["z"]
    ring = [(a - half, z0), (a + half, z0), (a, z1)]
    return {n["key"]: slab(upright(face.line), ring, *n["deep"])}


def arch(n):
    """A hood with a round top: a shell of shingles over a white boarded front."""
    face, (z0, crown), half = side(n["side"], n["wall"]), n["z"], n["half"]
    rise, middle, thick = crown - z0, face.sign * n["middle"], 0.06
    radius = (half**2 + rise**2) / (2 * rise)
    end, count = math.asin(half / radius), 12

    def ring(r):
        turn = [end * (1 - 2 * i / count) for i in range(count + 1)]  # from right to left
        return [(middle + r * math.sin(t), crown - radius + r * math.cos(t)) for t in turn]

    at, (front, back) = upright(face.line), n["deep"]
    outer, inner, shell = ring(radius), ring(radius - thick), []
    for (p, q), (v, w) in zip(pairwise(outer), pairwise(inner), strict=True):
        band = [at(a, front, h) for a, h in (p, q, w, v)]
        rear = [at(a, back, h) for a, h in (p, q, w, v)]
        shell += [band, rear[::-1], [band[0], rear[0], rear[1], band[1]],
                  [band[2], rear[2], rear[3], band[3]]]  # fmt: skip
    for a, b in ((outer[0], inner[0]), (inner[-1], outer[-1])):
        shell.append([at(*a[:1], front, a[1]), at(*b[:1], front, b[1]),
                      at(*b[:1], back, b[1]), at(*a[:1], back, a[1])])  # fmt: skip
    board = ring(radius - thick + 0.01)
    low = min(h for _, h in board) - n["board"]
    board = [*board, (board[-1][0], low), (board[0][0], low)]
    return {"roof": shell, "trim": slab(at, board, front + 0.05, back - 0.01)}


def door(n):
    """A door that stands before a wall and the masonry under it, in a casing of its own."""
    face = side(n["side"], n["wall"])
    unit = {"casing": [0.09, 0.075], "sash": -0.045, "back": 0.04}
    made = fitted.panelled_door(upright(face.line), face.a(n["at"]), n["z"], unit, n["panels"])
    return {**made, n["key"]: made.pop("door")}


def _runs(path):
    """Each straight piece of a path on the ground: (its number, its length, whether the path turns
    at its two ends, a place along it as in lapped.py with `h` over the ground)."""
    ways = [math.atan2(q[1] - p[1], q[0] - p[0]) for p, q in pairwise(path)]
    turns = [False, *(abs(b - a) > 0.05 for a, b in pairwise(ways)), False]
    for k, (p, q) in enumerate(pairwise(path)):
        long = math.dist(p[:2], q[:2])
        line, up = Line(tuple(p[:2]), math.degrees(ways[k])), (q[2] - p[2]) / long
        yield (
            k,
            long,
            turns[k : k + 2],
            lambda a, d, h, w=line, z=p[2], up=up: (
                *w.at(a, d),
                z + up * a + h,
            ),
        )


def _spots(long, n):
    """Where the posts of a piece stand: at even distances and just inside its ends."""
    count, end = max(1, round(long / n["posts"])), n["post"] / 2 + 0.015
    return [min(max(i * long / count, end), long - end) for i in range(count + 1)]


def _posts(at, k, long, n, d, h):
    """The posts of a piece: the last of one is the first of the next."""
    wide, out = n["post"], []
    for a in _spots(long, n)[min(k, 1) :]:
        out += box(at, (a - wide / 2, a + wide / 2), (d, d + wide), h)
    return out


def fence(n):
    """A picket fence along points on the ground: posts, two rails and pickets, flat
    on the outside and with one ridge behind."""
    out, wide, top = [], n["picket"], n["top"]
    for k, long, turn, at in _runs(n["path"]):
        for h in n["rails"]:
            h -= 0.015 * (k % 2)  # where two runs meet, their rails cross
            out += box(
                at, (0.027 * turn[0], long - 0.027 * turn[1]), (0.0, 0.04), (h - 0.04, h + 0.04)
            )
        out += _posts(at, k, long, n, 0.012, (-0.4, top + 0.03))
        count = round(long / (wide + n["gap"]))
        for i in range(count):
            a = (i + 0.5) * long / count - wide / 2
            plan = [(a, -0.018), (a + wide, -0.018), (a + wide / 2, 0.006)]
            foot, head = ([at(*p, h) for p in plan] for h in (0.06, top))
            out += [head, foot[::-1]]
            out += [[foot[j - 1], foot[j], head[j], head[j - 1]] for j in range(3)]
    return {n["key"]: out}


def rail(n):
    """A timber rail along points on a deck: posts, a broad upper and a foot rail, upright bars."""
    out, top, bar, half = [], n["top"], n["bar"] / 2, n["post"] / 2
    for k, long, turn, at in _runs(n["path"]):
        low = 0.015 * (k % 2)
        ends = -0.03 * turn[0], long + 0.03 * turn[1]
        out += box(at, ends, (-half - 0.02, half + 0.02), (top - 0.045 - low, top - low))
        out += box(at, (0.0, long), (-0.03, 0.03), (0.09 - low, 0.14 - low))
        out += _posts(at, k, long, n, -half, (-0.1, top - 0.04))
        count = round(long / n["step"])
        for i in range(count):
            a = (i + 0.5) * long / count
            if any(abs(a - p) < half + bar + 0.015 for p in _spots(long, n)):
                continue  # a post stands here
            out += box(at, (a - bar, a + bar), (-bar, bar), (0.12, top - 0.04))
    return {n["key"]: out}


KINDS = {
    f.__name__: f for f in (steps, deck, block, post, bracket, pediment, arch, door, fence, rail)
}


def made(n):
    return KINDS[n["kind"]](n)
