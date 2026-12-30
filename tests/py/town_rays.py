"""Rays at a building of the town kit, for its tests: is there a slit or a missing wall, and how
high is the highest level or sloping face over a place?"""

import math

import numpy as np


def seen_into(m, heights):
    """Places where a level ray from outside first meets the back of a face: an open slit."""
    tri = np.array([[pos[k] for k in idx[i : i + 3]] for pos, _, idx in m.parts.values()
                    for i in range(0, len(idx), 3)])  # fmt: skip
    a, e1, e2 = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    middle, out = tri.reshape(-1, 3).mean(0), []
    for turn in range(0, 360, 45):
        t = math.radians(turn + 7)
        way = np.array([math.cos(t), math.sin(t), 0.0])
        across = np.array([-way[1], way[0], 0.0])
        p = np.cross(way, e2)
        det = (e1 * p).sum(1)
        det[abs(det) < 1e-9] = np.nan
        for z in heights:
            for k in np.arange(-38, 38, 0.43):
                start = middle - way * 90 + across * k
                start[2] = z
                s = start - a
                u, q = (s * p).sum(1) / det, np.cross(s, e1)
                v, far = (q * way).sum(1) / det, (q * e2).sum(1) / det
                hit = np.where((u >= 0) & (v >= 0) & (u + v <= 1) & (far > 0))[0]
                if len(hit) and det[hit[far[hit].argmin()]] < 0:
                    out.append((turn, z, *np.round(start + way * far[hit].min(), 1)[:2].tolist()))
    return out


def top_at(m, x, y):
    """The height of the highest face that looks up, over a place."""
    tops = []
    for pos, nrm, idx in m.parts.values():
        for i in range(0, len(idx), 3):
            a, b, c = (pos[k] for k in idx[i : i + 3])
            area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if nrm[idx[i]][2] < 0.1 or area < 1e-9:
                continue
            v = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / area
            w = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / area
            if v >= 0 and w >= 0 and v + w <= 1:
                tops.append(a[2] + v * (b[2] - a[2]) + w * (c[2] - a[2]))
    return max(tops)
