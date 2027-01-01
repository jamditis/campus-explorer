"""Rays at a building of the town kit, for its tests: is there a slit or a missing wall, and how
high is the highest level or sloping face over a place?"""

import math

import numpy as np

ASIDE = 0.004  # metres: a wider slit is found
THIN = 0.02  # metres: how thick a flat bar is at most


def seen_into(m, heights):
    """Places where a level ray from outside first meets the back of a face: an open slit. A ray
    exactly on an edge can slip between two faces that meet there, by the last digit of the
    machine's arithmetic, so a place counts only when a ray beside it and one over or under it
    meet a back too. The open end of a flat iron bar is no slit: the other side of the bar lies
    within THIN of the back that the ray meets there."""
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

        def bar(at, first):
            """Whether another face lies close behind the back of the face `first` at `at`."""
            n = np.cross(e1[first], e2[first])
            n = -n / np.linalg.norm(n)
            p = np.cross(n, e2)
            det = (e1 * p).sum(1)
            det[abs(det) < 1e-9] = np.nan
            s = at - a
            u, q = (s * p).sum(1) / det, np.cross(s, e1)
            v, far = (q * n).sum(1) / det, (q * e2).sum(1) / det
            return bool(((u >= 0) & (v >= 0) & (u + v <= 1) & (far > 1e-4) & (far < THIN)).any())

        def back(start, way=way, p=p, det=det):
            """How far a ray from `start` goes when the first face it meets shows its back."""
            s = start - a
            u, q = (s * p).sum(1) / det, np.cross(s, e1)
            v, far = (q * way).sum(1) / det, (q * e2).sum(1) / det
            hit = np.where((u >= 0) & (v >= 0) & (u + v <= 1) & (far > 0))[0]
            if len(hit) and det[hit[far[hit].argmin()]] < 0:
                first = hit[far[hit].argmin()]
                return None if bar(start + way * far[first], first) else far[first]
            return None

        up = np.array([0.0, 0.0, 1.0])
        for z in heights:
            for k in np.arange(-38, 38, 0.43):
                start = middle - way * 90 + across * k
                start[2] = z
                far = back(start)
                if far is not None and all(
                    any(back(start + side * d) is not None for d in (-ASIDE, ASIDE))
                    for side in (across, up)
                ):
                    out.append((turn, z, *np.round(start + way * far, 1)[:2].tolist()))
    return out


def slits(m, heights):
    """How many places over a metre apart `seen_into` finds: one slit shows at many heights."""
    apart = []
    for hit in seen_into(m, heights):
        if all(math.dist(hit[2:], q) > 1.0 for q in apart):
            apart.append(hit[2:])
    return len(apart)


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
