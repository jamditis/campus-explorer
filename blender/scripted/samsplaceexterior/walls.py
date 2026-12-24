"""The walls of Sam's Place: the lower storey with its windows and doors, which carries the floor of
the arcade; the round arches on three sides; the dining hall behind them with a round-headed window
behind each arch; bands, rails, lamps and names. Pure; s runs north and u west."""

from facade import blocks, courses, masonry, pickets, sashes, serifs
from facade.outline import Outline
from facade.relief import Patch
from machugaheights import portal

from . import panes


def parts(plan):
    ring = [tuple(p) for p in plan["ring"]]
    return [
        ("_lower_storey", _lower(plan, ring), []),
        ("_hall", _hall(plan), []),
        ("_arcade", *_arcade(plan, ring)),
        ("_arcade_rails", [("rail", _rails(plan, ring))], []),
        ("_bands", _bands(plan, ring), []),
        ("_names_and_lamps", _signs(plan, ring), []),
    ]


def _lower(plan, ring):
    n, body = plan["lower"], Outline(ring, (plan["foot"], plan["floor"]), plan["sides"])
    todo = body.patches.setdefault("west", [])

    def a(*places):
        return body.a("west", *places)

    for span, z in n["surrounds"]:
        todo.append(Patch(*a(*span), *z, -n["proud"], "wall"))
    for at, kind in n["windows"]:
        lights = sashes.lights(kind, *a(at), n["sash"]["kinds"])
        todo += sashes.patches(lights, n["z"], n["sash"], 0.0, near=True, trim=False)
    for span, z, leaves in n["doors"]:
        a0, a1 = a(*span)
        todo.append(Patch(a0, a1, *z, n["back"] + 0.03, "void"))
        wide, e = (a1 - a0) / leaves, n["gap"]
        for k in range(leaves):
            x = a0 + k * wide
            todo.append(Patch(x + e, x + wide - e, z[0] + e, z[1] - e, n["back"], "door"))
    for span, z in n["louvres"]:
        (a0, a1), (z0, z1), e = a(*span), z, 0.05
        todo.append(Patch(a0, a1, z0, z1, -0.05, "bronze"))
        todo.append(Patch(a0 + e, a1 - e, z0 + e, z1 - e, -0.02, "louvre"))
    return list(body.faces("wall", "floor", 0).items())


def _hall(plan):
    n = plan["hall"]
    body = Outline([tuple(p) for p in n["ring"]], (plan["floor"], n["top"]), n["sides"])
    for at in n["windows"]:
        (m,) = body.a("arcade", at)
        door = plan["entrance"] if at == plan["entrance"]["at"] else None
        body.panels.setdefault("arcade", []).append(panes.window(m, n["window"], door))
    d = plan["dock_door"]
    a0, a1 = sorted(body.a("dock", *d["at"]))
    body.patches["dock"] = [Patch(a0, a1, *d["z"], d["back"], "duct")]
    c = plan["ceiling"]
    over = blocks.shell([tuple(p) for p in c["ring"]], *c["z"])
    return [*body.faces("wall", "void", 0).items(), ("wall", [*over["wall"], *over["dark"]])]


def _openings(plan, line, side):
    """The arches of a side from left to right, as spans along its wall."""
    w = plan["arches"][side]
    return sorted((line.reach(_place(side, at, plan))[0]) for at in w["at"]), w["half"]


def _place(side, at, plan):
    ring = plan["ring"]
    k = plan["sides"][side]
    return (at, ring[k][1]) if side == "west" else (ring[k][0], at)


def _arcade(plan, ring):
    skin, rounds = [], []
    for side, w in plan["arches"].items():
        line = blocks.side(ring, plan["sides"][side])[0]
        at, r = _openings(plan, line, side)
        holes = [masonry.arch(m - r, m + r, w["crown"]) for m in at]
        a, z = w["a"], (plan["floor"], plan["hall"]["top"])
        skin += masonry.wall(line, a, z, plan["thick"], holes, 5.0, rounds=rounds)
    for b in plan["blocks"]:
        skin += blocks.box(b["s"], b["u"], (plan["floor"], plan["hall"]["top"]))
    return [("wall", skin), ("round wall", rounds)], []


def _piers(plan, line, side):
    """What is left of a wall between its arches: [(a0, a1), ...]."""
    at, r = _openings(plan, line, side)
    a0, a1 = plan["arches"][side]["a"]
    cuts = [a0, *(v for m in at for v in (m - r, m + r)), a1]
    return list(zip(cuts[::2], cuts[1::2], strict=True))


def _bands(plan, ring):
    n, thick, out = plan["impost"], plan["thick"], []
    e = n["out"]
    for side in plan["arches"]:
        line = blocks.side(ring, plan["sides"][side])[0]
        spans = _piers(plan, line, side)
        for k, (a0, a1) in enumerate(spans):
            ends = n["ends"][side]
            first = a0 + (ends[0] if k == 0 else -e)
            last = a1 + (ends[1] if k == len(spans) - 1 else e)
            out += masonry.block(line, (first, last), (-e, thick + e), n["z"])
    out += courses.course(ring, n["sides"], [(-0.03, n["z"][0]), (e, n["z"][0]), (e, n["z"][1]),
                                             (-0.03, n["z"][1])])  # fmt: skip
    b = plan["band"]
    low = courses.course(ring, b["sides"], [tuple(p) for p in b["profile"]])
    return [("wall", out), ("band", low)]


def _rails(plan, ring):
    out, n = [], plan["rail"]
    for side, w in plan["arches"].items():
        line = blocks.side(ring, plan["sides"][side])[0]
        at, r = _openings(plan, line, side)
        free = {line.reach(_place(side, v, plan))[0] for v in w["open"]}
        for m in at:
            if any(abs(m - v) < 0.1 for v in free):
                continue
            ends = [(*line.at(m + x, n["in"]), plan["floor"]) for x in (-r - 0.01, r + 0.01)]
            out += pickets.rail(ends, n)
    return out


def _signs(plan, ring):
    out = []
    for n in plan["signs"]:
        line = blocks.side(ring, plan["sides"][n["side"]])[0]
        a = sorted(line.reach(_place(n["side"], v, plan))[0] for v in n["at"])
        out.append(("letter", serifs.word(line, n["text"], a, n["z"], n["off"])))
    for n in plan["lamps"]:
        line = blocks.side(ring, plan["sides"][n["side"]])[0]
        a = [line.reach(_place(n["side"], v, plan))[0] for v in n["at"]]
        out += portal.lamps(line, {**n, "a": a})
    return out
