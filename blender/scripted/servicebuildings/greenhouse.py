"""The small greenhouse south of Lot 28: a gabled glasshouse of bars and panes on a low base, and
the four white fans that stand before its north wall. Pure; faces are rings of (s, u, z) that look
out."""

from facade import blocks, plates
from facade.lowroof import pipe, rounded


def house(plan):
    """The skin of panes with the pale band under the ridge, on the base."""
    n = plan["house"]
    (s0, s1), (u0, u1), (foot, base, eave, crest) = n["s"], n["u"], n["z"]
    mid, t = (u0 + u1) / 2, n["shade"]
    edge = mid - t * (mid - u0)
    fold = crest - t * (crest - eave)
    section = [(u0, base), (u1, base), (u1, eave), (mid, crest), (edge, fold), (u0, eave)]
    west, east = ([(s, u, z) for u, z in section] for s in (s0, s1))
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    out = {"glass": [west[::-1], east], "shade": [], "base": []}
    out["base"] = blocks.shell(ring, foot, base)["wall"]
    for i in range(1, 6):
        j = (i + 1) % 6
        what = "shade" if i == 3 else "glass"
        out[what].append([west[i], west[j], east[j], east[i]])
    sill = n["bar"] / 2 + 0.065
    out["base"] += blocks.loop(
        ring, [(-0.05, base - 0.06), (sill, base - 0.06), (sill, base), (-0.05, base)]
    )
    return out


def bars(plan):
    """The bars that hold the panes: up both walls and slopes, level at the sill, the eaves and the
    ridge, and upright in the gables."""
    n = plan["house"]
    (s0, s1), (u0, u1), (_, base, eave, crest) = n["s"], n["u"], n["z"]
    mid, w, out = (u0 + u1) / 2, n["bar"], []
    half, proud = w / 2, 0.015
    count = round((s1 - s0) / n["pitch"])
    for i in range(count + 1):
        s = s0 - 0.05 + half + i * (s1 - s0 + 0.1 - w) / count
        for u, way in ((u0, -1), (u1, 1)):
            q = sorted((u + way * proud, u - way * 0.03))
            out += blocks.box((s - half, s + half), q, (base - 0.02, eave - 0.04))
            out += plates.bar(((s, u, eave + proud), (s, mid, crest + proud)), w, 0.05)
    long = s0 - 0.07, s1 + 0.07
    out += blocks.box(long, (mid - 0.06, mid + 0.06), (crest - 0.05, crest + 0.05))
    for u, way in ((u0, -1), (u1, 1)):
        q = sorted((u + way * 0.05, u - way * 0.05))
        out += blocks.box(long, q, (eave - 0.06, eave + 0.04))
    slope = (crest - eave) / (mid - u0)
    for s, way in ((s0, -1), (s1, 1)):
        q = sorted((s + way * proud, s - way * 0.03))
        for i in range(1, n["gable"]):
            u = u0 + i * (u1 - u0) / n["gable"]
            top = eave + slope * (min(u - u0, u1 - u)) - 0.02
            out += blocks.box(q, (u - half, u + half), (base - 0.02, top))
        across = sorted((s + way * 0.032, s - way * 0.03))
        out += blocks.box(across, (u0 + half, u1 - half), (eave - 0.08, eave + 0.01))
    return {"bar": out}


def fans(plan):
    """White boxes with a dark round opening and a duct that leads into the house."""
    n, out = plan["fans"], {"white": [], "dark": []}
    wide, deep = n["wide"] / 2, n["deep"] / 2
    for f in n["at"]:
        s, u = f["s"], n["u"]
        out["white"] += blocks.box(
            (s - wide, s + wide), (u - deep, u + deep), (n["foot"], n["top"])
        )
        disc, ends = pipe(
            [(s, u + deep - 0.02, n["eye"]), (s, u + deep + 0.03, n["eye"])], 0.36, 14
        )
        out["dark"] += [*disc, *ends]
        path = [(s, u, n["top"] - 0.05), (s, u, f["duct"])]
        if "along" in f:
            path += [(s, f["bend"], f["duct"]), (f["along"], f["bend"], f["duct"])]
            path += [(f["along"], plan["house"]["u"][1] - 0.02, f["duct"])]
        else:
            path += [(s, plan["house"]["u"][1] - 0.02, f["duct"])]
        skin, ends = pipe(rounded(path, 0.12), 0.17, 10)
        out["white"] += [*skin, *ends]
    return out


def parts(plan):
    """[(name suffix, [(material key, faces), ...], rods), ...]"""
    made = [("_glass", house(plan)), ("_bars_UNVERIFIED", bars(plan)), ("_fans", fans(plan))]
    return [(label, list(faces.items()), []) for label, faces in made]
