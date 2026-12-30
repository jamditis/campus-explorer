"""The walls, piers and windows of the stone church, told by lists in its plan file. Pure; faces are
rings of (s, u, z) that look out. Along a wall `a` runs to the right as seen from outside."""

from facade import patchwork
from facade.carved import Side
from facade.lines import Line
from facade.masonry import prism

from . import pointed, stones


def line_of(v):
    return Line(v["at"], v["toward"])


def _add(out, label, made):
    held = out.setdefault(label, {})
    for what, faces in made.items():
        held.setdefault(what, []).extend(faces)


def strips(ring, places, wide, level):
    """Lead lines over a pane: upright ones at `places`, level ones each `level` metres."""
    a0, a1 = min(p[0] for p in ring), max(p[0] for p in ring)
    z0, z1 = min(p[1] for p in ring), max(p[1] for p in ring)
    out = []
    for i in range(1, places + 1):
        a = a0 + (a1 - a0) * i / (places + 1)
        out.append([(a - wide / 2, z0), (a + wide / 2, z0), (a + wide / 2, z1), (a - wide / 2, z1)])
    n = max(1, round((z1 - z0) / level))
    for i in range(1, n):
        z = z0 + (z1 - z0) * i / n
        out.append([(a0, z - wide / 2), (a1, z - wide / 2), (a1, z + wide / 2), (a0, z + wide / 2)])
    kept = []
    for bar in out:
        for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
            bar, _ = stones.cut(bar, p, q)
            if len(bar) < 3:
                break
        else:
            kept.append(bar)
    return kept


def wall(v, tones):
    """(the closed wall with its windows, the stones and lead lines over it)."""
    line = line_of(v)
    body = patchwork.skin(line, pointed.pieces(v), v["thick"], v["what"])
    film = {}
    for i, ring in enumerate(v.get("cover", [])):  # convex rings; they may pass the wall's ends
        ring, kind = [tuple(p) for p in ring], v["stones"] | {"seed": v["stones"]["seed"] + 50 * i}
        for what, faces in stones.laid(line, ring, pointed.outlines(v), kind, tones).items():
            film.setdefault(what, []).extend(faces)
    for o in v.get("openings", []):
        for q in o.get("lights", []):
            if "leads" in q:
                deep = o["deep"] + q.get("back", 0.05) - 0.03
                bars = strips(pointed.shape(q), q["leads"][0], 0.016, q["leads"][1])
                film.setdefault("lead", []).extend(
                    [(*line.at(a, deep), z) for a, z in bar] for bar in bars
                )
    return body, film


def frustum(low, high, z0, z1):
    """A block between two level rectangles (s0, s1, u0, u1)."""
    a, b = (
        [(r[0], r[2], z), (r[1], r[2], z), (r[1], r[3], z), (r[0], r[3], z)]
        for r, z in ((low, z0), (high, z1))
    )
    return [a[::-1], b, *([a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]] for i in range(4))]


HEADINGS = {"south": 0, "east": 90, "north": 180, "west": 270}


def pier(v, tones):
    """A buttress: a core of mortar, stones on the sides that show, and a sloping cap."""
    (s0, s1), (u0, u1), (z0, z1) = v["s"], v["u"], v["z"]
    body = {"mortar": prism([(s0, u0), (s1, u0), (s1, u1), (s0, u1)], z0, z1)}
    film = {}
    for i, name in enumerate(v["sides"]):
        side = Side({"south": u0, "east": s1, "north": u1, "west": s0}[name], HEADINGS[name])
        a0, a1 = side.a((s0, s1) if name in ("south", "north") else (u0, u1))
        ring = [
            (a0, max(z0, v.get("ground", z0))),
            (a1, max(z0, v.get("ground", z0))),
            (a1, z1),
            (a0, z1),
        ]
        kind = v["stones"] | {"seed": v["stones"]["seed"] + i}
        for what, faces in stones.laid(side.line, ring, [], kind, tones).items():
            film.setdefault(what, []).extend(faces)
    e = 0.06
    low = (s0 - e, s1 + e, u0 - e, u1 + e)
    high = [low[i] + d for i, d in enumerate(v["cap"][1:])]
    body[v.get("top", "cap_stone")] = [
        *frustum(low, low, z1, z1 + 0.05),
        *frustum(low, high, z1 + 0.05, z1 + 0.05 + v["cap"][0]),
    ]
    return body, film


def parts(plan):
    out = {}
    for maker, key in ((wall, "walls"), (pier, "piers")):
        for v in plan.get(key, []):
            body, film = maker(v, plan["tones"])
            end = v.get("part", "")
            _add(out, "_masonry" + end, body)
            _add(out, "_film" + end, film)
    return [(label, list(made.items()), []) for label, made in out.items() if made]
