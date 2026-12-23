"""What a build's pure faces are checked with: that they close, look out and hold a volume, where a
wall's windows lie, and that no two faces in view lie in one plane. A face is a ring of (s, u, z),
anticlockwise as seen from outside; a part is a list of (material key, faces)."""

import math
from collections import Counter, defaultdict

NEAR = 0.012  # m: closer than this, two parallel faces flicker from afar


def loose(faces):
    """The edges that no neighbouring face runs along the other way."""
    count = Counter()
    for ring in faces:
        at = [tuple(round(c, 4) for c in p) for p in ring]
        count.update((a, b) for a, b in zip(at, at[1:] + at[:1], strict=True) if a != b)
    return [e for e, n in count.items() if count[e[::-1]] != n]


def volume(faces, at=None):
    """The volume that faces close in, measured from `at` or from one of their own corners."""
    at, total = at or faces[0][0], 0.0
    for ring in faces:
        (x0, y0, z0), *rest = [tuple(c - o for c, o in zip(p, at, strict=True)) for p in ring]
        for (x1, y1, z1), (x2, y2, z2) in zip(rest, rest[1:], strict=False):
            total += x0 * (y1 * z2 - y2 * z1) + y0 * (z1 * x2 - z2 * x1) + z0 * (x1 * y2 - x2 * y1)
    return total / 6


def faces_of(parts, *keys):
    """The faces of a part, or only those of some materials."""
    return [ring for key, faces in parts if not keys or key.split()[-1] in keys for ring in faces]


def bounds(faces):
    """((lowest, highest), ...) of s, u and z."""
    return tuple((min(v), max(v)) for v in zip(*(p for ring in faces for p in ring), strict=True))


def islands(faces):
    """The faces gathered into the solids they belong to."""
    groups = []
    for ring in faces:
        at = {tuple(round(c, 4) for c in p) for p in ring}
        near = [g for g in groups if g[0] & at]
        groups = [g for g in groups if not g[0] & at]
        groups.append((at.union(*(g[0] for g in near)), sum((g[1] for g in near), [ring])))
    return [rings for _, rings in groups]


def middle(rings):
    """A point inside a small solid, from which to measure its volume."""
    return tuple(sum(b) / 2 for b in bounds(rings))


def height(faces, s, u):
    """The highest of the faces over a point in plan."""
    best = None
    for ring in faces:
        n = [0.0, 0.0, 0.0]
        inside = False
        for (x0, y0, z0), (x1, y1, z1) in zip(ring, ring[1:] + ring[:1], strict=True):
            n[0] += (y0 - y1) * (z0 + z1)
            n[1] += (z0 - z1) * (x0 + x1)
            n[2] += (x0 - x1) * (y0 + y1)
            if (y0 > u) != (y1 > u) and s < x0 + (u - y0) / (y1 - y0) * (x1 - x0):
                inside = not inside
        if inside and abs(n[2]) > 1e-9:
            x, y, z = ring[0]
            h = z - (n[0] * (s - x) + n[1] * (u - y)) / n[2]
            best = h if best is None else max(best, h)
    return best


def openings(parts, line, deep=0.3, what=("glass",)):
    """The panes that lie less than `deep` behind the wall face `line`, joined where only a bar
    parts them: [(a0, a1, z0, z1, depth)], from left to right and from below. `what` are the
    materials that count as panes."""
    out = []
    for ring in faces_of(parts, *what):
        spots = [line.reach(p[:2]) for p in ring]
        depth = {round(d, 3) for _, d in spots}
        if len(depth) != 1 or not 0 <= min(depth) < deep:
            continue
        a, z = [a for a, _ in spots], [p[2] for p in ring]
        out.append([min(a), max(a), min(z), max(z), depth.pop()])
    near, joined = 0.075, True
    while joined:
        joined = False
        for i, p in enumerate(out):
            for q in out[i + 1 :]:
                if all(max(p[k], q[k]) - min(p[k + 1], q[k + 1]) < near for k in (0, 2)):
                    whole = [f(x, y) for f, x, y in zip((min, max) * 2, p, q, strict=False)]
                    out = [*(o for o in out if o is not p and o is not q), [*whole, p[4]]]
                    joined = True
                    break
            if joined:
                break
    return sorted((tuple(round(v, 3) for v in o) for o in out), key=lambda o: (o[0], o[2]))


def plane(ring):
    """(the unit normal, the distance from the origin along it) of a face, or None."""
    n = [0.0, 0.0, 0.0]
    for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
        for k in range(3):
            i, j = (k + 1) % 3, (k + 2) % 3
            n[k] += (p[i] - q[i]) * (p[j] + q[j]) / 2
    size = math.hypot(*n)
    if size < 1e-6:
        return None
    n = tuple(c / size for c in n)
    return n, sum(a * b for a, b in zip(n, ring[0], strict=True))


def within(x, y, ring, i, j):
    """Whether a point lies in a face seen along the third axis; slits to holes cancel out."""
    odd = False
    for p, q in zip(ring, [ring[-1], *ring[:-1]], strict=True):
        if (p[j] > y) != (q[j] > y) and x < p[i] + (y - p[j]) / (q[j] - p[j]) * (q[i] - p[i]):
            odd = not odd
    return odd


class Mass:
    """All faces, sorted into cells of a metre in plan, to ask whether a point is inside."""

    def __init__(self, rings):
        self.cells = defaultdict(list)
        for ring in rings:
            found = plane(ring)
            if found is None or abs(found[0][2]) < 1e-4:
                continue
            box = bounds([ring])
            for s in range(math.floor(box[0][0]), math.floor(box[0][1]) + 1):
                for u in range(math.floor(box[1][0]), math.floor(box[1][1]) + 1):
                    self.cells[s, u].append((ring, *found, box[2][1]))

    def hold(self, p):
        s, u, z = p[0] + 0.0013, p[1] + 0.0021, p[2]
        turns = 0
        for ring, n, d, top in self.cells[math.floor(s), math.floor(u)]:
            if top > z and (d - n[0] * s - n[1] * u) / n[2] > z and within(s, u, ring, 0, 1):
                turns += 1 if n[2] > 0 else -1
        return turns > 0


def pairs(rings):
    """Pairs of flat faces that look the same way out of nearly one plane."""
    planes = [(ring, *found) for ring in rings if (found := plane(ring))]
    seen = set()
    for shift in (0.0, 0.5):  # so that no pair falls between two bins
        bins = defaultdict(list)
        for k, (_, n, d) in enumerate(planes):
            way = tuple(math.floor(50 * c + 0.27) for c in n)
            bins[(*way, math.floor(d / (4 * NEAR) + shift))].append(k)
        for group in bins.values():
            for a, i in enumerate(group):
                for j in group[a + 1 :]:
                    if abs(planes[i][2] - planes[j][2]) < NEAR and (i, j) not in seen:
                        seen.add((i, j))
                        yield planes[i], planes[j]


def shared_planes(flat, rings):
    """Where two of the `flat` faces lie in one plane and look the same way, outside all `rings`:
    there the two flicker."""
    mass, found = Mass(rings), set()
    for (p, n, d), (q, m, e) in pairs(flat):
        if sum(a * b for a, b in zip(n, m, strict=True)) < 0.9995:
            continue
        k = max(range(3), key=lambda c: abs(n[c]))
        i, j = [(1, 2), (0, 2), (0, 1)][k]
        a, b = bounds([p]), bounds([q])
        (x0, x1), (y0, y1) = ((max(a[c][0], b[c][0]), min(a[c][1], b[c][1])) for c in (i, j))
        if x1 - x0 < 0.005 or y1 - y0 < 0.005:
            continue
        for h in range(36):
            at = [0.0, 0.0, 0.0]
            at[i] = x0 + (h % 6 + 0.5) / 6 * (x1 - x0)
            at[j] = y0 + (h // 6 + 0.5) / 6 * (y1 - y0)
            if within(at[i], at[j], p, i, j) and within(at[i], at[j], q, i, j):
                at[k] = (d - n[i] * at[i] - n[j] * at[j]) / n[k]
                if abs(sum(a * b for a, b in zip(m, at, strict=True)) - e) > 2 * NEAR:
                    continue  # far from the origin a slight tilt hides a distance between planes
                out = [c + (NEAR + 0.004) * v for c, v in zip(at, n, strict=True)]
                if not mass.hold(out):
                    found.add(tuple(round(c, 1) for c in at))
    return sorted(found)
