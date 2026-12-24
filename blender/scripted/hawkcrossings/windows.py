"""The windows of Hawk Crossings: one unit of casements in a white frame with a sill and the grilles
of the room units under it, set by the pattern of each half section. Pure."""

from facade import masonry
from facade.outline import Outline
from facade.relief import Patch

from . import shape


def units(plan, group, sec, k):
    """The windows of a section: {what, side, panes: [s of each], wide, z, bar, grilles}. A half
    section P counts from its south end, Q is the same seen in a mirror from its north end."""
    n = plan["design"]
    top, out = shape.level(group), []
    for side in ("front", "rear"):
        for j, half in enumerate(sec["halves"]):
            for what, w in n["windows"].items():
                if what not in sec.get("rows", n["windows"]):
                    continue
                start = sec["s"][0] + n["first"] + j * n["half"]
                panes = [start + w["at"] + p for p in w["panes"]]
                if half == "Q":
                    panes = [2 * start + n["half"] - p - n["pane"] for p in reversed(panes)]
                grilles = w["grilles"]
                if half == "Q":
                    grilles = [len(panes) - 1 - g for g in grilles]
                out.append(_unit(n, what, f"{side}{k}", panes, w, top, grilles))
        for own in sec.get("own_windows", []):
            if own.get("front") and side == "rear":  # the low wing stands there
                continue
            w = n["windows"][own["as"]]
            unit = _unit(n, own["as"], f"{side}{k}", own["panes"], w | own, top, own["grilles"])
            out.append(unit)
    return out


def _unit(n, what, side, panes, w, top, grilles):
    return {
        "what": what,
        "side": side,
        "panes": panes,
        "wide": w.get("wide", n["pane"]),
        "z": [top + h for h in w["z"]],
        "bar": top + w["bar"],
        "grilles": grilles,
        "upper": what == "top",
        "full": side.startswith("front"),
    }


def reach(n, unit):
    """The two ends of a unit's white frame."""
    t = n["trim"]["jamb"]
    return unit["panes"][0] - t, unit["panes"][-1] + unit["wide"] + t


def niche(n, unit):
    """The hole that a unit takes out of the wall: its places on the side, its heights and depth."""
    e = n["trim"]["sash"] + 0.03
    places = unit["panes"][0] - e, unit["panes"][-1] + unit["wide"] + e
    return places, (unit["z"][0] - e, unit["z"][1] + e), n["trim"]["niche"]


def made(n, line, unit):
    """{material: faces} of a unit on the wall `line`. Those of the rear, which no photograph
    shows, have the same frame, sashes and grilles but one plane of posts and no bars or slats."""
    t = n["trim"]
    (s0, s1), (z0, z1) = reach(n, unit), unit["z"]
    a0, a1 = sorted(line.reach(line_point(line, s))[0] for s in (s0, s1))
    foot, head = z0 - t["apron"], z1 + t["head"]
    plan_ring = [
        line.at(a0, -t["out"]), line.at(a1, -t["out"]), line.at(a1, t["back"]),
        line.at(a0, t["back"]),
    ]  # fmt: skip
    slab = Outline(plan_ring, (foot, head), {"face": 0})
    slab.patches["face"] = _patches(n, line, unit, a0)
    out = {key: list(faces) for key, faces in slab.faces("trim", "trim").items()}
    cap, sill = t["cap"], t["sill"]
    more = [
        ((a0 - cap[0], a1 + cap[0]), (-t["out"] - cap[1], 0.02), (head - cap[2], head + 0.012)),
        (
            (a0 - sill[0], a1 + sill[0]),
            (-t["out"] - sill[1], t["sash_back"] + 0.01),
            (z0 - sill[3], z0 - sill[2]),
        ),
    ]
    for box in more:
        out["trim"] += masonry.block(line, *box)
    for g in unit["grilles"]:
        for key, faces in _grille(n["grille"], line, unit, g, z0).items():
            out.setdefault(key, []).extend(faces)
    return out


def line_point(line, s):
    """The point of a front or a rear wall at the place `s`."""
    return s, line.start[1]


def _patches(n, line, unit, a0):
    t, wide, half = n["trim"], unit["wide"], n["trim"]["bar"] / 2
    (z0, z1), e = unit["z"], t["sash"]
    at = sorted(min(line.reach(line_point(line, p + x))[0] - a0 for x in (0, wide))
                for p in unit["panes"])  # fmt: skip
    out = [Patch(at[0] - e, at[-1] + wide + e, z0 - e, z1 + e, t["sash_back"], "sash")]
    for a, b in zip(at, at[1:], strict=False) if unit["full"] else ():
        d = t["post"] if b - a - wide > 0.3 else t["mullion"]
        out.append(Patch(a + wide + e, b - e, z0 - e, z1 + e, d, "trim"))
    for a in at:
        m, deep = a + wide / 2, t["pane_back"]
        out.append(Patch(a, a + wide, z0, unit["bar"] - half, deep, "glass"))
        if not unit["full"]:
            out.append(Patch(a, a + wide, unit["bar"] + half, z1, deep, "glass"))
            continue
        for x0, x1 in ((a, m - half), (m + half, a + wide)):
            out.append(Patch(x0, x1, unit["bar"] + half, z1, deep, "glass"))
    return out


def _grille(g, line, unit, k, z0):
    """The grille under a casement: a white box with a dark opening and level slats in it."""
    a = line.reach(line_point(line, unit["panes"][k] + unit["wide"] / 2))[0]
    w, h, out = g["outer"][0] / 2, g["outer"][1], g["out"]
    top = z0 - g["under"]
    ring = [line.at(a - w, -out), line.at(a + w, -out), line.at(a + w, 0.03), line.at(a - w, 0.03)]
    box = Outline(ring, (top - h, top), {"face": 0})
    x, (y0, y1) = g["inner"][0] / 2, (top - h + g["foot"], top - h + g["foot"] + g["inner"][1])
    patches = [Patch(w - x, w + x, y0, y1, g["deep"], "louvre")]
    for i in range(g["slats"] if unit["full"] else 0):
        m = y0 + (i + 1) * (y1 - y0) / (g["slats"] + 1)
        patches.append(Patch(w - x, w + x, m - g["slat"] / 2, m + g["slat"] / 2, 0.012, "slat"))
    box.patches["face"] = patches
    return box.faces("trim", "trim")
