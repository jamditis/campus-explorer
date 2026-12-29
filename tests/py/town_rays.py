"""Level rays at a building of the town kit, for its tests: is there a slit or a missing wall?"""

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
