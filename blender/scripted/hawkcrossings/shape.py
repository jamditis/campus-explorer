"""The outline of a row of Hawk Crossings: sections side by side, each a step before the last. Those
with one height make a group: one block of one outline, its top storey on a block of the same shape
that lies back under it. Pure; points are (s, u), s along the row and u into the hill."""

from facade.outline import Outline, course

NEAR = 1e-6


def sections(plan):
    """[(group, section, the section's place in the row)] from south to north."""
    pairs = [(g, sec) for g in plan["groups"] for sec in g["sections"]]
    return [(g, sec, k) for k, (g, sec) in enumerate(pairs)]


def level(group):
    """The height that the storeys of a group are counted down from: the top of its walls, but for
    the low block, whose storeys are those of the block beside it."""
    return group.get("level", group["top"])


def ring(group, back=0.0):
    """The outline of a group whose fronts and rears lie `back` behind those of the top storey."""
    rows = [(sec["s"], sec["u"]) for sec in group["sections"]]
    front = [(s, f + back) for ss, (f, _) in rows for s in ss]
    rear = [(s, b - back) for ss, (_, b) in reversed(rows) for s in reversed(ss)]
    return front + rear


def names(plan, group):
    """{name of a side: its place in the outline}: `front2` and `rear2` of the row's section 2,
    `step2` its south face before its neighbour, `south` and `north` the ends of the group."""
    first = sum(len(g["sections"]) for g in plan["groups"][: plan["groups"].index(group)])
    n = len(group["sections"])
    out = {"south": 4 * n - 1, "north": 2 * n - 1}
    for k in range(n):
        out[f"front{first + k}"] = 2 * k
        out[f"rear{first + k}"] = 4 * n - 2 - 2 * k
        if k:
            out[f"step{first + k}"] = 2 * k - 1
    return out


def body(plan, group, z, back=0.0):
    return Outline(ring(group, back), z, names(plan, group))


def beside(plan, group, z):
    """What the neighbours cover of a group's two ends at the height `z`: [(side, a, b)], `a` along
    the side."""
    groups, out = plan["groups"], []
    i, over = groups.index(group), plan["design"]["overhang"]
    for side, j, at, mine in (("south", i - 1, -1, 0), ("north", i + 1, 0, -1)):
        if not 0 <= j < len(groups) or z > groups[j]["top"] - NEAR:
            continue
        near = groups[j]
        low = z < level(near) - plan["design"]["soffit"] and not near.get("plain")
        f, b = near["sections"][at]["u"]
        f, b = (f + over, b - over) if low else (f, b)
        own = group["sections"][mine]["u"]
        out.append((side, f, b, own))
    return out


def run(plan, group, back, profile, gaps=(), z=None):
    """A moulding round a group, but not where its neighbours cover its ends (at the height `z`,
    or that of the profile) and not over `gaps`, each a side and two places on it."""
    path, sides = ring(group, back), names(plan, group)
    out = Outline(path, (0, 1), sides)
    z = min(h for _, h in profile) if z is None else z
    stops = {}
    for side, f, b, _ in beside(plan, group, z):
        stops.setdefault(side, []).append((f, b))
    for side, p, q in gaps:
        if side in sides:
            stops.setdefault(side, []).append((p, q))
    cuts = []
    for side, places in stops.items():
        k = sides[side]
        (s0, u0), (s1, u1) = path[k], path[(k + 1) % len(path)]
        long, merged = abs(s1 - s0) + abs(u1 - u0), []
        for a, b in sorted(out.a(side, *pair) for pair in places):
            a, b = max(a, 0.0), min(b, long)
            if b - a < 1e-3:
                continue
            if merged and a < merged[-1][1] + 1e-3:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        cuts += [(k, a, b) for a, b in merged]
    return course(path, profile, cuts)
