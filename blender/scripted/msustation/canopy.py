"""The butterfly canopy over the platform: a roof that falls to a valley along its middle, brown
steel columns with curved arms and arches between them, lamps, and the glazed windbreaks that fill
some of the bays. Pure; faces are rings of (s, u, z) that look out."""

import math
from itertools import pairwise

from facade import blocks, cells, lowroof
from facade.lines import Line
from facade.relief import merged

from .gallery import level, turned_out


def _valley(plan, s):
    return level(plan["valley"], s)


def columns(plan):
    """The places of the columns, counted from the north, without those where a stair or a lift
    stands in the way."""
    n = plan["columns"]
    at = {k: n["first"] - k * n["pitch"] for k in range(n["count"])}
    return {k: s for k, s in at.items() if not any(a < s < b for a, b in plan["gaps"])}


def _across(rows):
    return turned_out(lowroof.tube(rows))


def leaf(plan, s, inner, side):
    """One wing of the roof between two values of s, from `inner` (its u at either end) out to the
    fascia: sheet with seams, pale deck, the fascia board and the brown purlins under it."""
    half, q, t, out = plan["half"], plan["rise"], plan["thick"], {}
    rows = []
    for a, u in zip(s, inner, strict=True):
        z = _valley(plan, a)
        e = half - 0.02
        rows.append([(a, side * v, z + q * v + h) for v, h in ((u, -t), (e, -t), (e, 0), (u, 0))])
    faces = turned_out(
        [[a[k], b[k], b[k - 3], a[k - 3]] for a, b in [rows] for k in range(4)]
        + [rows[0], rows[1][::-1]]
    )
    out["deck"], out["red"] = [faces[0], faces[1], *faces[3:]], [faces[2]]
    top, low = plan["fascia"]
    edge = q * half
    out["fascia"] = _across(
        [
            [
                (a, side * v, _valley(plan, a) + edge + h)
                for v, h in (
                    (half - 0.02, low),
                    (half + 0.02, low),
                    (half + 0.02, top),
                    (half - 0.02, top),
                )
            ]
            for a in s
        ]
    )
    out["brown"] = []
    for v in plan["purlins"]:
        if v < max(inner) + 0.1:
            continue
        ring = [
            (v - 0.05, -t - 0.16),
            (v + 0.05, -t - 0.16),
            (v + 0.05, -t - 0.001),
            (v - 0.05, -t - 0.001),
        ]
        out["brown"] += _across(
            [[(a, side * w, _valley(plan, a) + q * v + h) for w, h in ring] for a in s]
        )
    n = plan["seams"]
    count = max(1, round((s[1] - s[0]) / n["pitch"]))
    for k in range(count):  # a seam on the sheet, and under every other one a rib of the deck
        x = s[0] + (k + 0.5) * (s[1] - s[0]) / count
        u = inner[0] + (inner[1] - inner[0]) * (x - s[0]) / (s[1] - s[0])
        if half - u < 0.3:
            continue
        for key, h, z in (("red", n["high"], -0.004), ("deck", -n["under"], 0.004 - t))[
            : 2 - k % 2
        ]:
            ring = [(-n["wide"] / 2, z), (n["wide"] / 2, z), (0.0, z + h)]
            out[key] += _across(
                [
                    [(x + a, side * v, _valley(plan, x + a) + q * v + b) for a, b in ring]
                    for v in (u + 0.03, half - 0.04)
                ]
            )
    return out


def roof(plan):
    """All wings: whole ones, and beside a stair or lift the strip that is left of them."""
    made, s = [], plan["s"][0]
    for hole in [*plan["holes"], None]:
        stop = plan["s"][1] if hole is None else hole["s"][0]
        cuts = [s, *(p[0] for p in plan["valley"] if s < p[0] < stop), stop]
        made += [
            leaf(plan, piece, (0.0, 0.0), side) for piece in pairwise(cuts) for side in (-1, 1)
        ]
        if hole is None:
            break
        for side, key in ((-1, "east"), (1, "west")):
            if min(hole[key]) < plan["half"] - 0.05:
                made.append(leaf(plan, hole["s"], hole[key], side))
        s = hole["s"][1]
    for a, way in ((plan["s"][0], -1), (plan["s"][1], 1)):  # the boards over both ends
        z = _valley(plan, a)
        for side in (-1, 1):
            half, q, (top, low) = plan["half"], plan["rise"], plan["fascia"]
            rows = [
                [
                    (a + way * d, side * v, z + q * v + h)
                    for v, h in ((0, low), (half, low), (half, top), (0, top))
                ]
                for d in (0.001, 0.035)
            ]
            made.append({"fascia": _across(rows)})
    return merged(*made)


def _plate(s, wide, side, ring):
    """A flat piece across the platform: its outline (v, z), v out from the columns' line."""
    return _across([[(s + d, side * v, z) for v, z in ring] for d in (-wide / 2, wide / 2)])


def flange(edge, half):
    """The flat bar under a bent plate, as rows of (across, along, z): three-sided, its flat side
    2 cm off the plate's edge, which runs along (along, z), and its back within the plate."""
    rows = []
    for k, (x, z) in enumerate(edge):
        (x0, z0), (x1, z1) = edge[max(0, k - 1)], edge[min(len(edge) - 1, k + 1)]
        long = math.dist((x0, z0), (x1, z1))
        n = (z1 - z0) / long, (x0 - x1) / long  # away from the plate
        off = [(-half, 0.02), (half, 0.02), (0.0, -0.03)]
        rows.append([(d, x + n[0] * e, z + n[1] * e) for d, e in off])
    return rows


def steel(plan):
    """Columns with their foot plates, the arms that carry both wings and the arches between the
    columns under the valley."""
    n, q, t, out = plan["columns"], plan["rise"], plan["thick"], []
    at = columns(plan)
    w, f, b = n["wide"] / 2, n["flange"], n["web"] / 2
    shape = [(-w, -w), (w, -w), (w, f - w), (b, f - w), (b, w - f), (w, w - f), (w, w), (-w, w),
             (-w, w - f), (-b, w - f), (-b, f - w), (-w, f - w)]  # fmt: skip
    turn = [math.pi / 2 * k / n["parts"] for k in range(n["parts"] + 1)]
    for s in at.values():
        z, foot = _valley(plan, s) - t, level(plan["top"], s)
        rows = [[(s + a, c, h) for a, c in shape] for h in (foot, z - 0.02)]
        out += _across(rows)
        out += blocks.box((s - 0.2, s + 0.2), (-0.2, 0.2), (foot, foot + 0.025))
        for side in (-1, 1):
            # the under edge: a quarter of an oval from the column out to the tip of the arm
            end, drop, tip = n["reach"], n["drop"], n["tip"]
            edge = [
                (
                    w + (end - w) * (1 - math.cos(a)),
                    z + q * end * math.sin(a) - drop + (drop - tip) * math.sin(a),
                )
                for a in turn
            ]
            over = [(end, z + q * end - 0.02), (w, z + q * w - 0.02)]
            out += _plate(s, 0.035, side, [*edge, *over])
            out += _across(
                [[(s + d, side * v, h) for d, v, h in row] for row in flange(edge, 0.075)]
            )
    for k, s in at.items():
        if k + 1 not in at:
            continue
        r, c = at[k + 1] + w, s - w
        under = [r + (c - r) * i / 12 for i in range(13)]
        under = [(x, arch(plan, (r, c), x)) for x in under]
        rows = [
            [
                (a, v, h)
                for a, h in [
                    *under,
                    (c, _valley(plan, c) - t - 0.02),
                    (r, _valley(plan, r) - t - 0.02),
                ]
            ]
            for v in (-0.03, 0.03)
        ]
        out += _across(rows)
        out += _across([[(a, v, h) for v, a, h in row] for row in flange(under, 0.09)])
    return {"brown": out}


def arch(plan, ends, s):
    """The height of the under edge of the arch between two columns: a flat oval."""
    low, high = plan["arch"]
    x = 2 * (s - ends[0]) / (ends[1] - ends[0]) - 1
    return _valley(plan, s) - low + (low - high) * math.sqrt(max(0.0, 1 - x**4))


def windbreaks(plan, bays):
    """The glazed screens in the bays that follow the columns `bays`: grey frames under the arch and
    a band with the station's name; and the places of the names, (s, u, z, way)."""
    n, at, made, names = plan["windbreak"], columns(plan), [], []
    w = plan["columns"]["wide"] / 2
    low, high = n["band"]
    crown = n["crown"]
    for k in bays:
        r, c = at[k + 1] + w, at[k] - w
        line, long = Line((r, -n["thick"] / 2), 0), c - r
        bends = [long * i / 16 for i in range(1, 16)]
        body = cells.glazed((0.0, long), (0.0, crown), n, n["lites"], [(low + high) / 2])
        body.append(((0.0, long), (0.0, n["thick"]), (0.0, n["foot"]), "grey"))
        body.append(((0.0, long), (0.0, n["thick"]), (low, high), "grey"))

        def place(x, d, z, line=line, r=r, c=c):
            s, u = line.at(x, d)
            floor = level(plan["top"], s)
            if z > high + 0.05:
                top = arch(plan, (r, c), s) - 0.02 - floor
                z = top - (crown - z) if z > crown - 0.12 else z
            return s, u, floor + z

        made.append(
            cells.body([b if b[3] != "frame" else (*b[:3], "grey") for b in body], place, bends)
        )
        middle = (r + c) / 2
        for way in (-1, 1):
            names.append(
                [middle, way * (n["thick"] / 2 + 0.004), level(plan["top"], middle) + low, way]
            )
    return merged(*made), names


def lamps(plan):
    """A pendant lamp with a clear bowl over either side of every bay, and what holds it."""
    n, at, hoods, bowls, bars = plan["lamp"], columns(plan), [], [], []
    for k, s in at.items():
        if k + 1 not in at:
            continue
        s -= plan["columns"]["pitch"] / 2
        for side in (-1, 1):
            u = side * n["out"]
            z = _valley(plan, s) + plan["rise"] * n["out"] - plan["thick"]
            top = z - n["drop"]
            r = n["radius"]
            skin, ends = blocks.turned(
                (s, u), [(r, top - 0.1), (r, top - 0.05), (0.45 * r, top)], 8
            )
            hoods += [*skin, *ends]
            skin, ends = blocks.turned(
                (s, u), [(0.45 * r, top - 0.3), (0.8 * r, top - 0.22), (0.94 * r, top - 0.105)], 8
            )
            bowls += [*skin, *ends]
            bars.append(("brown", 0.02, (s, u, top - 0.01), (s, u, z - 0.01)))
    return {"hood": hoods, "bowl": bowls}, bars


def parts(plan):
    seen, names = windbreaks(plan, plan["windbreaks"])
    guessed, _ = windbreaks(plan, plan["windbreaks_unverified"])
    plan["words"] = [
        {
            "text": text,
            "at": [s, u, z + h],
            "toward": 0 if way < 0 else 180,
            "high": high,
            "long": long,
            "what": "black",
        }
        for s, u, z, way in names
        for text, h, high, long in plan["windbreak"]["name"]
    ]
    faces, bars = lamps(plan)
    return [
        ("", list(merged(roof(plan), steel(plan)).items()), []),
        ("_windbreaks", list(seen.items()), []),
        ("_windbreaks_south_UNVERIFIED", list(guessed.items()), []),
        ("_lamps", list(faces.items()), bars),
    ]
