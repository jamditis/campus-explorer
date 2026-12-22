"""The road bridge that carries Yogi Berra Drive over the railway (#590): deck, walks, low walls,
parapets, shields over the tracks, piers and abutments, from the measures in footprint.json."""

import kit

SKIRT = 0.6  # metres: how far the approaches' sides reach down into the bank


def _lerp(a, b, k):
    return a + (b - a) * k


def at_s(rows, s, side):
    """(t, z) of a strip's south (0) or north (-1) edge at s, between its rows."""
    pts = [row[side] for row in rows]
    a, b = next(((a, b) for a, b in zip(pts, pts[1:], strict=False) if s <= b[0]), pts[-2:])
    k = min(1.0, max(0.0, (s - a[0]) / (b[0] - a[0])))
    return _lerp(a[1], b[1], k), _lerp(a[2], b[2], k)


def line_columns(road, line):
    """The road's rows cut at the edges of the two centre lines. Per row: south edge, the four line
    edges, north edge; so the paint is part of the surface and nothing lies on top of it."""
    s0, s1 = road[0][1][0], road[-1][1][0]
    off = [
        -line["gap"] / 2 - line["width"],
        -line["gap"] / 2,
        line["gap"] / 2,
        line["gap"] / 2 + line["width"],
    ]
    out = []
    for south, mid, north in road:
        c = _lerp(line["west"], line["east"], (mid[0] - s0) / (s1 - s0))
        cut = []
        for o in off:
            t = c + o
            a, b = (south, mid) if t <= mid[1] else (mid, north)
            k = (t - a[1]) / (b[1] - a[1])
            cut.append([_lerp(a[i], b[i], k) for i in range(3)])
        out.append([south, *cut, north])
    return out


def build(plan, name):
    ox, oy = plan["origin"]
    ux, uy = plan["axis"]

    def place(p):
        s, t, z = p
        return (ox + ux * s - uy * t, oy + uy * s + ux * t, z)

    # no "rail" in object or material names: the site build takes such paving for a handrail
    # (pave.mjs)
    base = name.removesuffix("_UNVERIFIED")
    # the viewer tones plain asphalt down (look.js); this comes out as the painted sheets beside it
    asphalt = kit.mat("asphalt", "drive_over_road", kit.srgb("#b4b3b1"), rough=0.95)
    yellow = kit.mat("paint", "drive_over_line_yellow", kit.srgb("#e8ba28"), rough=0.8)
    paving = kit.mat("concrete", "drive_over_walk", kit.srgb("#c9c3b8"), rough=0.9)
    concrete = kit.mat("concrete", "drive_over_concrete", kit.srgb("#b9b4a9"), rough=0.9)
    steel = kit.mat("metal", "drive_over_steel", kit.srgb("#8d9296"), rough=0.6, metal=0.4)
    objects = []

    def done(b, recalc=True):
        ob = b.finish(recalc=recalc)
        ob["tile"] = "railbridge"
        objects.append(ob)

    def strip(b, rows, mats):
        """A surface facing up from rows of (s, t, z); `mats` has one material per column."""
        for a, c in zip(rows, rows[1:], strict=False):
            for k, material in enumerate(mats):
                quad = [place(p) for p in (a[k], c[k], c[k + 1], a[k + 1])]
                b.faces(quad, [(0, 1, 2), (0, 2, 3)], material)

    def side(b, rows, k, depth, material, north):
        """An upright face down from edge k of a strip."""
        for a, c in zip(rows, rows[1:], strict=False):
            p, q = place(a[k]), place(c[k])
            low = [(x, y, z - depth) for x, y, z in (p, q)]
            quad = [p, low[0], low[1], q]
            b.faces(quad[::-1] if north else quad, [(0, 1, 2, 3)], material)

    def bar(b, s0, s1, t0, t1, zlow, top0, top1, material):
        """A straight member along the bridge with a sloping top."""
        v = [
            place(p)
            for p in (
                (s0, t0, zlow), (s1, t0, zlow), (s1, t1, zlow), (s0, t1, zlow),
                (s0, t0, top0), (s1, t0, top1), (s1, t1, top1), (s0, t1, top0),
            )
        ]  # fmt: skip
        f = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        b.faces(v, f, material)

    # road and walks
    b = kit.Builder(base + "_road_UNVERIFIED")
    strip(b, line_columns(plan["road"], plan["line"]), [asphalt, yellow, asphalt, yellow, asphalt])
    done(b, recalc=False)
    b = kit.Builder(base + "_walks_UNVERIFIED")
    for where, rows in plan["walks"].items():
        strip(b, rows, [paving])
        side(b, rows, 1 if where == "north" else 0, SKIRT, concrete, where == "north")
    done(b, recalc=False)

    # what stands on the deck, and the deck
    b = kit.Builder(base + "_concrete_UNVERIFIED")
    deck, w, p = plan["deck"], plan["walls"], plan["parapets"]
    for t in w["at"]:
        half = w["width"] / 2
        bar(b, w["from"], w["to"], t - half, t + half, deck["slab"], *w["top"], concrete)
    for t in p["at"]:
        half = p["width"] / 2
        bar(b, p["from"], p["to"], t - half, t + half, deck["ledge"] - 0.1, *p["top"], concrete)
    bar(b, deck["from"], deck["to"], -deck["half"], deck["half"], deck["slab"],
        deck["ledge"], deck["ledge"], concrete)  # fmt: skip
    # curbs between the low walls and the curbs of the roads at both ends
    curb = plan["curbs"]
    for sgn, k in ((-1, 0), (1, -1)):
        for stops in ((plan["road"][0][k][0], w["from"]), (w["to"], 22.8, plan["road"][-1][k][0])):
            rows = []
            for s in stops:
                t, z = at_s(plan["road"], s, k)
                rows.append((s, t, z))
            for a, c in zip(rows, rows[1:], strict=False):
                out = sgn * curb["width"]
                ring = [a, c, (c[0], c[1] + out, c[2]), (a[0], a[1] + out, a[2])]
                if sgn < 0:
                    ring = ring[::-1]
                v = [place((s, t, z - 0.2)) for s, t, z in ring]
                v += [place((s, t, z + curb["rise"])) for s, t, z in ring]
                f = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
                b.faces(v, f, concrete)
    done(b)

    # what carries it
    b = kit.Builder(base + "_supports_UNVERIFIED")
    pier, ab = plan["piers"], plan["abutments"]
    for s in pier["at"]:
        half = pier["thick"] / 2
        bar(b, s - half, s + half, -pier["half"], pier["half"], pier["foot"],
            deck["slab"], deck["slab"], concrete)  # fmt: skip
    for s, end in zip(ab["at"], (deck["from"], deck["to"]), strict=True):
        a, c = sorted((s, end))
        bar(b, a, c, -deck["half"], deck["half"], ab["foot"], deck["slab"], deck["slab"], concrete)
    done(b)

    # shields over the wires, and lamp posts
    b = kit.Builder(base + "_shields_UNVERIFIED")
    sh = plan["shield"]
    n = round((sh["to"] - sh["from"]) / sh["post"])
    for t in p["at"]:
        z0 = min(p["top"])
        bar(b, sh["from"], sh["to"], t - 0.02, t + 0.02, z0, sh["top"], sh["top"], steel)
        for i in range(n + 1):
            s = _lerp(sh["from"], sh["to"], i / n)
            bar(b, s - 0.04, s + 0.04, t - 0.06, t + 0.06, z0, sh["top"] + 0.03, sh["top"] + 0.03,
                steel)  # fmt: skip
    lamps = plan["lamps"]
    for s, t in lamps["at"]:
        b.tube(place((s, t, 124.0)), place((s, t, lamps["top"])), 0.06, steel, 8, radius1=0.04)
        head = lamps["top"] + 0.1
        bar(b, s - 0.12, s + 0.12, t - 0.1, t + 0.55, lamps["top"], head, head, steel)
    done(b)
    return objects
