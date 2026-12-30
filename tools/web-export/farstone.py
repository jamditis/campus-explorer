"""Headstones of a cemetery beside the campus (town.py): rows of small plain stones, without a letter or a sign. Pure, needs
numpy; tested in tests/py/test_farstone.py.

The rows' direction and distances are read off the state's 2020 aerial of the cemetery south-east of Valley Road and Normal
Avenue (EPSG:6527 metres): the rows run 64 degrees from east, along the lanes, 3.4 m apart, and a place in a row is 2.3 m long;
in the strip along the avenue they run with its fence (`across_rows`). Stones stand in runs with gaps between them. Which
places are empty, and every stone's size and grey, is a choice by place: UNVERIFIED.
"""

import math
import zlib

import numpy as np

ROW = math.radians(64)  # the rows' direction, from east
APART, ALONG = 3.4, 2.3  # m between rows, and for a place in a row
RUN, GAPS, EMPTY = (
    5,
    0.5,
    0.4,
)  # places in a run, share of the runs without a stone, share of the places that are empty in the
# others: 0.3 of all have one. The aerial shows one bright stone in 40 m2, and more in shade (UNVERIFIED)
STRIP, LONG = (
    22.0,
    100.0,
)  # m: how deep the strip along an edge is whose rows run with it, and how long that edge is at least
DEEP = 0.24  # m, the foot of a stone from front to back
GREYS = [(0.55, 0.54, 0.51), (0.42, 0.41, 0.40), (0.64, 0.63, 0.59), (0.34, 0.33, 0.33)]


def _share(i, j, salt):
    """A number from 0 to 1 that a place in the rows always gets."""
    return zlib.crc32(f"{i},{j},{salt}".encode()) % 1000 / 1000


def across_rows(ring):
    """[(x0, y0, x1, y1, direction)] of the long edges of a cemetery's outline that run across its rows: a fence along a street."""
    out = []
    for (ax, ay), (bx, by) in zip(ring, ring[1:], strict=False):
        way = math.atan2(by - ay, bx - ax)
        if math.hypot(bx - ax, by - ay) > LONG and abs(math.sin(way - ROW)) > 0.7:
            out.append((ax, ay, bx, by, way))
    return out


def in_strip(edge, x, y):
    """Does (x, y) lie beside the edge, not deeper than STRIP?"""
    ax, ay, bx, by, _ = edge
    dx, dy = bx - ax, by - ay
    n = math.hypot(dx, dy)
    return (
        abs((x - ax) * dy - (y - ay) * dx) / n < STRIP
        and 0 <= ((x - ax) * dx + (y - ay) * dy) / n <= n
    )


def places(box, row=ROW):
    """[(x, y, i, j)] of the places in the box (x0, y0, x1, y1) that have a stone: row i, place j in it. `row`: their direction."""
    c, s = math.cos(row), math.sin(row)
    # along the rows, across them
    at = [(x * c + y * s, y * c - x * s) for x in (box[0], box[2]) for y in (box[1], box[3])]
    (u0, v0), (u1, v1) = np.min(at, 0), np.max(at, 0)
    out = []
    for i in range(math.ceil(v0 / APART), math.floor(v1 / APART) + 1):
        for j in range(math.ceil(u0 / ALONG), math.floor(u1 / ALONG) + 1):
            if _share(i, j // RUN, 5) < GAPS or _share(i, j, 1) < EMPTY:
                continue
            u, v = j * ALONG + 0.5 * (_share(i, j, 2) - 0.5), i * APART
            x, y = u * c - v * s, u * s + v * c
            if box[0] <= x <= box[2] and box[1] <= y <= box[3]:
                out.append((x, y, i, j))
    return out


def stone(x, y, i, j, ground, sink, row=ROW, near=False):
    """(its faces as corner rings, its grey). The broad sides look across the rows. One that a visitor passes (`near`) is an
    upright slab of ten triangles; the others narrow to an edge at the top, which closes them with six."""
    w, h = (
        0.35 + 0.25 * _share(i, j, 3),
        0.55 + 0.55 * _share(i, j, 4),
    )  # half its width, its height over the ground
    c, s, d = math.cos(row), math.sin(row), DEEP / 2
    grey = GREYS[zlib.crc32(f"{i},{j}".encode()) % len(GREYS)]

    def ring(deep, z):
        return [
            (x + u * c - v * s, y + u * s + v * c, z)
            for u, v in ((-w, -deep), (w, -deep), (w, deep), (-w, deep))
        ]

    a, b, e, f = ring(d, ground - sink)
    if near:
        p, q, r, t = ring(d * 0.7, ground + h)
        return [[a, b, q, p], [b, e, r, q], [e, f, t, r], [f, a, p, t], [p, q, r, t]], grey
    p, q = ring(0, ground + h)[:2]
    return [[a, b, q, p], [e, f, p, q], [b, e, q], [f, a, p]], grey
