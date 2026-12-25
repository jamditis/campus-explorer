"""Shapes of the railway's bed from its measured line (bed.json), pure Python: one cross-section
swept along both tracks, and the ties as flat pieces in it.

A row of the plan holds the rail tops of both tracks (`west`, `east`), the ground at the two feet
of the bed (`rim`), the height a little farther out where the slope goes under it (`toe`), the
gravel's height halfway between the tracks (`mid`) and how far the gravel lies under the rail tops
(`drop`, negative).
"""

import math

# the columns of the section between which there is no gravel along the platform
INNER = (3, 4)


def _across(west, east):
    """Unit vector from the west track to the east one."""
    dx, dy = east[0] - west[0], east[1] - west[1]
    d = math.hypot(dx, dy)
    return dx / d, dy / d


def rows(plan):
    """The section at every row: nine points [x, y, z] from the west toe to the east one. The toes
    lie under the ground, so that the gravel's slope ends where the ground meets it. `first`: the
    heights of the first row, under the ground before it, out of which the bed comes."""
    shoulder, rim, toe = plan["across"]
    out = []
    for w, e, (gw, ge), (tw, te), mid, drop in zip(
        *(plan[k] for k in ("west", "east", "rim", "toe", "mid", "drop")), strict=True
    ):
        ux, uy = _across(w, e)
        inner = min(shoulder, math.dist(w[:2], e[:2]) / 2 - 0.2)  # the crossovers' tracks lie close

        def at(p, off, z, ux=ux, uy=uy):
            return (p[0] + ux * off, p[1] + uy * off, z)

        out.append(
            [
                at(w, -toe, tw),
                at(w, -rim, gw),
                at(w, -shoulder, w[2] + drop),
                at(w, inner, w[2] + drop),
                ((w[0] + e[0]) / 2, (w[1] + e[1]) / 2, mid),
                at(e, -inner, e[2] + drop),
                at(e, shoulder, e[2] + drop),
                at(e, rim, ge),
                at(e, toe, te),
            ]
        )
    if "first" in plan:
        out[0] = [(x, y, z) for (x, y, _), z in zip(out[0], plan["first"], strict=True)]
    return out


def surface(plan):
    """The bed as (vertices, faces), faces up: strips from row to row, none in the middle between
    the rows of `platform` (its walls stand there). A face closes the bed at either end, down to the
    two heights `ends`: under the ground in the south, the bridge's deck in the north."""
    sec = rows(plan)
    n = len(sec[0])
    verts = [p for row in sec for p in row]
    first, last = plan["platform"]
    faces = []
    for i in range(len(sec) - 1):
        for k in range(n - 1):
            if first <= i < last and k in INNER:
                continue
            a = i * n + k  # rows run north, columns east
            faces.append((a, a + 1, a + n + 1, a + n))
    south, north = plan["ends"]
    for i, z_end, way in ((0, south, -1), (len(sec) - 1, north, 1)):
        foot = len(verts)
        verts += [(x, y, min(z, z_end)) for x, y, z in sec[i]]
        for k in range(n - 1):
            if max(sec[i][k][2], sec[i][k + 1][2]) > z_end:
                a = i * n + k
                faces.append((a, a + 1, foot + k + 1, foot + k)[::way])
    return verts, faces


def measured(line):
    """Distance along a line at each of its points."""
    d = [0.0]
    for p, q in zip(line, line[1:], strict=False):
        d.append(d[-1] + math.dist(p[:2], q[:2]))
    return d


def along(line, x, y):
    """Distance along a line of its nearest point to (x, y)."""
    best, d = (math.inf, 0.0), 0.0
    for p, q in zip(line, line[1:], strict=False):
        ex, ey = q[0] - p[0], q[1] - p[1]
        n = math.hypot(ex, ey)
        t = min(1.0, max(0.0, ((x - p[0]) * ex + (y - p[1]) * ey) / n**2))
        best = min(best, (math.hypot(p[0] + t * ex - x, p[1] + t * ey - y), d + t * n))
        d += n
    return best[1]


def ties(plan):
    """The ties: (material's word, four corners) of each, square to its track; where `long` says so,
    one tie runs through under both tracks. `covered` [metres, level]: over the first metres of a
    track no tie lies higher than `level` under the rail tops, and those the gravel hides are left
    out, so the ties come out of the gravel one by one."""
    t = plan["ties"]
    length, width = t["size"]
    out = []
    for track in ("west", "east"):
        line = plan[track]
        other = plan["east" if track == "west" else "west"]
        dist = measured(line)
        long = [[along(line, *p) for p in pair] for pair in t["long"]]
        kinds = [
            (
                along(line, *k["from"]) if "from" in k else 0.0,
                along(line, *k["to"]) if "to" in k else dist[-1],
                k["of"],
            )
            for k in t["kinds"]
            if k["track"] == track
        ]
        n = int((dist[-1] - t["ends"][0] - t["ends"][1]) / t["step"])
        i = 0
        for j in range(n + 1):
            d = t["ends"][0] + j * t["step"]
            while dist[i + 1] < d:
                i += 1
            k = (d - dist[i]) / (dist[i + 1] - dist[i])
            p = [a + (b - a) * k for a, b in zip(line[i], line[i + 1], strict=True)]
            gravel = plan["drop"][i] + (plan["drop"][i + 1] - plan["drop"][i]) * k
            drop = gravel + t["proud"]
            if d < t.get("covered", (0, 0))[0]:
                drop = min(drop, t["covered"][1])
                if drop < gravel + 0.005:
                    continue
            hx, hy = line[i + 1][0] - line[i][0], line[i + 1][1] - line[i][1]
            h = math.hypot(hx, hy)
            hx, hy = hx / h, hy / h
            sx, sy = hy, -hx  # to the east of the way north
            a, b, za, zb = -length / 2, length / 2, p[2], p[2]
            if any(lo <= d <= hi for lo, hi in long):
                if track == "east":
                    continue  # the west track's reach under it
                q = [u + (v - u) * k for u, v in zip(other[i], other[i + 1], strict=True)]
                b += (q[0] - p[0]) * sx + (q[1] - p[1]) * sy
                zb = q[2]
            of = next(o for lo, hi, o in kinds if lo - 1e-6 <= d <= hi + 1e-6)
            c = [
                (p[0] + sx * u + hx * v, p[1] + sy * u + hy * v, z + drop)
                for u, v, z in (
                    (a, -width / 2, za),
                    (b, -width / 2, zb),
                    (b, width / 2, zb),
                    (a, width / 2, za),
                )
            ]
            out.append((of, c))
    return out
