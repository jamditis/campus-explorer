"""The clubhouse at the north end: a cream block whose corners the road and the field cut at a
slant, under a red standing-seam gable roof; toward the field a balcony with seats, a wide window,
roll-up doors and the red awning lettered BULLPEN; toward the road small windows and a porch.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

import math

from facade import blocks, plates, relief, seams
from facade.drawn import drawn
from facade.lines import Line
from facade.relief import Patch

from .box import glazed

LOW = 0.02  # m: how far a solid reaches into its neighbour


def level(plan, side, s, u):
    """The height of a roof plane, `side` being "road" or "field"."""
    z, a, b = plan["planes"][side]
    return z + a * s + b * u


def ridge(plan, s):
    """Where the two planes meet at `s`: (s, u, z)."""
    (z, a, b), (y, c, d) = plan["planes"]["road"], plan["planes"]["field"]
    u = (y - z + (c - a) * s) / (b - d)
    return s, u, z + a * s + b * u


def outline(plan):
    return [tuple(q) for q in plan["ring"]]


def lower(plan):
    """The walls up to the level of the window heads, with every opening."""
    ring, z, skins = outline(plan), (plan["foot"], plan["split"]), {}
    for w in plan["sides"].values():
        k = w["side"]
        line, long = blocks.side(ring, k)
        patches = [Patch(*q["a"], *q["z"], q["d"], q["what"]) for q in w.get("patches", [])]
        for v in w.get("windows", []):
            patches += glazed(
                v["a"], v["z"], v["deep"], v["posts"], v["rails"], v["bar"], v["frame"]
            )
        for v in w.get("shutters", []):  # slats of a roll-up door
            (a0, a1), (z0, z1) = v["a"], v["z"]
            patches.append(Patch(a0, a1, z0, z1, v["deep"], v["what"]))
            n = round((z1 - z0) / 0.3)
            for i in range(1, n):
                h = z0 + (z1 - z0) * i / n
                patches.append(Patch(a0, a1, h - 0.012, h + 0.012, v["deep"] + 0.015, v["what"]))
        skins[k] = relief.skin(line, (0.0, long), z, patches, face="cream")
    made = blocks.shell(ring, *z, skins)
    made["cream"] += made.pop("wall") + made.pop("dark")
    return made


def upper(plan):
    """The gable over them up to the roof's underside: one solid with two sloping tops."""
    ring, z, t = outline(plan), plan["split"], plan["thick"] + 0.01
    side = ["road", "road", "field", "field", "field", "field", "road"]
    top = [(s, u, level(plan, w, s, u) - t) for (s, u), w in zip(ring, side, strict=True)]
    (s0, u0), (s1, u1) = ring[1], ring[2]

    def meet(p, q):
        """The ridge's end over the wall from p to q."""
        lo, hi = 0.0, 1.0
        for _ in range(40):
            k = (lo + hi) / 2
            s, u = p[0] + k * (q[0] - p[0]), p[1] + k * (q[1] - p[1])
            if (level(plan, "road", s, u) < level(plan, "field", s, u)) == (u0 < u1):
                lo = k
            else:
                hi = k
        return s, u, level(plan, "road", s, u) - t

    north = meet((s0, u0), (s1, u1))
    south = meet(ring[6], ring[5])
    n, faces = len(ring), [[(*p, z) for p in reversed(ring)]]
    for i in range(n):
        j = (i + 1) % n
        head = {1: [north], 5: [south]}.get(i, [])
        faces.append([(*ring[i], z), (*ring[j], z), top[j], *head, top[i]])
    faces.append([top[0], top[1], north, south, top[6]])
    faces.append([north, *top[2:6], south])
    return {"cream": faces}


def longer(p, q, first, last):
    """The two ends of a straight line moved out by a length each."""
    j, k = first / math.dist(p, q), last / math.dist(p, q)
    x, y = zip(
        *((a - j * (b - a), b + k * (b - a)) for a, b in zip(p, q, strict=True)), strict=True
    )
    return x, y


def roof(plan):
    """The two slopes with their seams, the ridge cap, the dark trims and gutters."""
    out, t, r = {"roof": [], "verge": [], "gutter": []}, plan["thick"], plan["roof"]
    s = r["ridge"]
    ends = ridge(plan, s[0]), ridge(plan, s[1])
    rings = {
        "road": [ends[0], *((*q, level(plan, "road", *q)) for q in r["road"]), ends[1]],
        "field": [ends[1], *((*q, level(plan, "field", *q)) for q in r["field"]), ends[0]],
    }
    for ring in rings.values():
        low = [(s, u, z - t) for s, u, z in ring]
        out["roof"] += [ring, low[::-1]]
        n = len(ring)
        out["roof"] += [[low[i], low[(i + 1) % n], ring[(i + 1) % n], ring[i]] for i in range(n)]
        out["roof"] += seams.ribs(ring, r["pitch"], 0.05, 0.05, short=0.05)
    out["roof"] += plates.bar([(p, u, z + 0.05) for p, u, z in ends], 0.32, 0.06)
    for name, k, *more in r["verges"]:
        p, q = rings[name][k], rings[name][k + 1]
        n = math.dist(p[:2], q[:2])
        x, y = (q[1] - p[1]) / n * 0.035, (p[0] - q[0]) / n * 0.035  # to the outside
        out["verge"] += plates.bar(
            [(a + x, b + y, z + 0.03) for a, b, z in longer(p, q, *more)], 0.09, 0.2
        )
    for name, k in r["gutters"]:
        p, q = rings[name][k], rings[name][k + 1]
        p, q = longer(p, q, -0.04, -0.04)
        path, rise = [p[:2], q[:2]], q[2] - p[2]
        profile = [(-0.01, -t - 0.05), (0.09, -t - 0.05), (0.12, -0.03), (-0.01, -0.03)]
        out["gutter"] += blocks.strip(path, [(o, p[2] + h) for o, h in profile], [0.0, rise])
    return out


def pipes(plan):
    """The downspouts: white boxes on the road's wall, dark round pipes at the field's corners."""
    out, rods = {"white": []}, []
    u = outline(plan)[0][1]
    for s in plan["pipes"]["road"]["s"]:
        z0, z1 = plan["pipes"]["road"]["z"]
        out["white"] += blocks.box((s - 0.06, s + 0.06), (u - 0.1, u + LOW), (z0, z1))
    for run in plan["pipes"]["field"]:
        rods += [("gutter", 0.05, tuple(p), tuple(q)) for p, q in zip(run, run[1:], strict=False)]
    return out, rods


def awning(plan):
    """The red awning over the roll-up doors of the bullpen, with its letters."""
    w = plan["awning"]
    line, _ = blocks.side(outline(plan), 1)
    a0, a1 = w["a"]
    made = []
    out, (z0, z1), top, t = w["out"], w["z"], w["top"], 0.05
    section = [
        (-out, z0),
        (0.05 - out, z0),
        (0.05 - out, z1 - t),
        (LOW, top - t),
        (LOW, top),
        (-out, z1),
    ]
    left = [(*line.at(a0, d), z) for d, z in section]
    right = [(*line.at(a1, d), z) for d, z in section]
    n = len(section)
    made += [[left[i], left[(i + 1) % n], right[(i + 1) % n], right[i]] for i in range(n)]
    made += [left[::-1], right]
    face = Line(line.at(0.0, -out), math.degrees(math.atan2(line.w[1], line.w[0])))
    return {"awning": made, "letter": drawn(face, w["word"], (-0.004, 0.016), tuple(w["at"]))}


def small(plan):
    """Lamps, louvres and panels that stand on the walls."""
    out, ring = {}, outline(plan)
    for f in plan["fittings"]:
        line, _ = blocks.side(ring, f["side"])
        (a0, a1), (z0, z1) = f["a"], f["z"]
        ring_ = [line.at(a0, -f["out"]), line.at(a1, -f["out"]), line.at(a1, LOW), line.at(a0, LOW)]
        out.setdefault(f["what"], []).extend(prism(ring_, z0, z1))
    return out


def prism(ring, z0, z1):
    n = len(ring)
    out = [
        [(*ring[i], z0), (*ring[(i + 1) % n], z0), (*ring[(i + 1) % n], z1), (*ring[i], z1)]
        for i in range(n)
    ]
    return [*out, [(*p, z1) for p in ring], [(*p, z0) for p in reversed(ring)]]


def balcony(plan):
    """The balcony before the upper glazing: a slab in dark steel on a flat truss, with its rail and
    two rows of seats."""
    b = plan["balcony"]
    ring, (z0, z1) = [tuple(q) for q in b["ring"]], b["z"]
    *sides, floor, under = prism(ring, z0, z1)
    out = {"curb": [floor], "rail": [*sides, under], "seat": []}
    edge = ring[1:] + ring[:1]
    rods = []
    for p, q in zip(edge, edge[1:], strict=False):
        n = max(1, round(math.dist(p, q) / 1.2))
        for h in b["rail"]:
            rods.append(("rail", 0.02, (*p, z1 + h), (*q, z1 + h)))
        for i in range(n + 1):
            at = tuple(x + (y - x) * i / n for x, y in zip(p, q, strict=True))
            rods.append(("rail", 0.022, (*at, z1 - LOW), (*at, z1 + b["rail"][-1])))
    for p, q in b["struts"]:
        rods.append(("rail", 0.05, tuple(p), tuple(q)))
    for r in b["seats"]:
        for i in range(r["n"]):
            s, u, z = r["s"] + i * r["pitch"], r["u"], z1 + r["up"]
            out["seat"] += blocks.box((s, s + 0.44), (u - 0.2, u + 0.2), (z + 0.36, z + 0.42))
            out["seat"] += blocks.box(
                (s + 0.02, s + 0.42), (u - 0.24, u - 0.184), (z + 0.4, z + 0.84)
            )
            out["rail"] += blocks.box(
                (s + 0.18, s + 0.26), (u - 0.16, u + 0.1), (z1 - LOW, z + 0.37)
            )
    return out, rods


def parts(plan):
    extra, rods = pipes(plan)
    made = relief.merged(lower(plan), upper(plan), roof(plan), extra, awning(plan), small(plan))
    deck, more = balcony(plan)
    d = plan["porch_door"]
    line, _ = blocks.side(outline(plan), 0)
    ring = [
        line.at(a, d["deep"] + e)
        for a, e in ((d["a"][0], -0.03), (d["a"][1], -0.03), (d["a"][1], LOW), (d["a"][0], LOW))
    ]
    return [
        ("", list(made.items()), rods),
        ("_balcony", list(deck.items()), more),
        ("_porch_door_UNVERIFIED", [("door", prism(ring, *d["z"]))], []),
    ]
