"""The outer walls of the station's parking deck: cream precast concrete with separate long
openings, a shallow arch cut into the wall over each, joints along sills and heads and groups of
small red tiles beside them.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. Places are the plan's own s on the walls that look south or north, u on the others.
"""

from facade import panelled, patchwork
from facade.carved import Side


def _row(plan, f, row, walled=False):
    """The places of the long row's openings in one row; with those that are walled up if asked."""
    closed = [] if walled else [k for k, r in f.get("closed", []) if r == row]
    out = [ends for k, ends in enumerate(f["openings"]) if k not in closed]
    small = f.get("small")
    return out + ([small["at"]] if small and row in small["rows"] else [])


def openings(plan, f):
    """What is open in a front: [(ends, foot, head), ...] in the plan's places."""
    out, ways = [], f.get("ways")
    for row, head in enumerate(plan["heads"]):
        for ends in _row(plan, f, row):
            way = ways and row == ways["row"] and f["openings"].index(ends) in ways["columns"]
            out.append((ends, ways["sill"] if way else head - plan["high"], head))
    out += [(ends, *z) for *ends, z in f.get("low", [])]
    gates = f.get("gates")
    if gates:
        out += [(ends, gates["sill"], gates["head"]) for ends in gates["at"]]
    return out


def _piers(f, spans):
    """What lies between and beside openings along a front."""
    stops = [f["from"], *(c for ends in sorted(spans) for c in ends), f["to"]]
    return [(p, q) for p, q in zip(stops[::2], stops[1::2], strict=True)]


def _groups(plan, f):
    """Where a front has a group of tiles in every row: beside each opening, one group on a pier
    that is too narrow for two, and where the plan gives a place of its own."""
    t, places, given = plan["tiles"], [], f.get("groups", [])
    for a0, a1 in f["openings"]:
        places += [a0 - t["beside"], a1 + t["beside"]]
    out = []
    for p in sorted(places):
        if out and p - out[-1] < 0.8:
            out[-1] = (out[-1] + p) / 2
        else:
            out.append(p)
    out = [p for p in out if all(abs(p - g) > 0.8 for g in given)] + given
    half = t["apart"] / 2 + t["size"]
    return sorted(p for p in out if f["from"] + half < p < f["to"] - half)


def _tiles(plan, side, places):
    """The four tiles of each group in every row, as inlays."""
    t, out = plan["tiles"], []
    h, e = t["size"] / 2, t["apart"] / 2
    for head in plan["heads"]:
        for p in places:
            for x in (p - e, p + e):
                for under in t["under"]:
                    a0, a1 = side.a((x - h, x + h))
                    z = head - under
                    out.append((patchwork.box(a0, a1, z - h, z + h), 0.0, "tile"))
    return out


def _posts(plan, f):
    """The upright joints (place, foot, head): the slabs' own from top to bottom, at the ends of the
    openings on wide piers and in the middle of narrow ones, and round the tiles on wide piers."""
    high, joint, out = (plan["foot"], plan["top"]), plan["tiles"]["joint"], []
    for p, q in _piers(f, f["openings"]):
        if f["from"] < p and q < f["to"] and q - p < 2.0:
            out.append(((p + q) / 2, *high))
        if q - p < 2.0:
            continue
        for c, way in ((p, 1), (q, -1)):
            if f["from"] < c < f["to"]:
                out.append((c + 0.015 * way, *high))
                for head in plan["heads"]:
                    out.append((c + joint * way, head - plan["high"], head))
    if "corner_post" in f:  # it stops behind the tiles
        rows = [z for head in plan["heads"] for z in (head, head - plan["high"])]
        stops = [plan["top"], *rows, plan["foot"]]
        for top, low in zip(stops[::2], stops[1::2], strict=True):
            out.append((f["corner_post"], low, top))
    return out


def _lines(plan, f):
    """The level joints (upper edge, ends): under the parapet's edge and under every row from end to
    end, at the openings' heads and feet on the piers between them."""
    out = [(plan["coping_joint"], (f["from"], f["to"]))]
    for row, head in enumerate(plan["heads"]):
        foot = head - plan["high"]
        out.append((foot - plan["sill_joint"], (f["from"], f["to"])))
        out += [(foot, ends) for ends in _piers(f, _row(plan, f, row))]
        plain = f.get("no_head_line")  # a pier across which the slab has none
        out += [(head, e) for e in _piers(f, _row(plan, f, row, True)) if plain not in e]
    return out


def _arches(plan, f, side):
    """The arch lines, also over what is walled up."""
    a, out = plan["arch"], []
    for k, ends in enumerate(f["openings"]):
        if k in f.get("no_arch", []):
            continue
        p, q = side.a(ends)
        for head in plan["heads"]:
            foot = head + 0.01 if f.get("arch_legs") else None
            spring = head + a["over"]
            line = p + 0.01, q - 0.01  # clear of the upright joints
            ring = panelled.arch_line(line, spring, a["rise"], a["wide"], a["parts"], foot)
            out.append((ring, a["deep"], "joint"))
    return out


def pieces(plan, f):
    """The wall `f` as pieces for patchwork.py, and its Side."""
    side = Side(f["face"], f["heading"])
    z, ends = (plan["foot"], plan["top"]), side.a((f["from"], f["to"]))
    gaps = [panelled.flat(side.a(span), foot, head) for span, foot, head in openings(plan, f)]
    inlays = _arches(plan, f, side)
    for c0, c1, z0, z1, what in f.get("patches", []):  # what is mended or let into the wall
        inlays.append((patchwork.box(*side.a((c0, c1)), z0, z1), 0.0, what))
    groups = _groups(plan, f)
    if "small" in f:
        # the panel beside the tower: groups at its two ends in the rows that are walled up
        rows = [h for k, h in enumerate(plan["heads"]) if k not in f["small"]["rows"]]
        inlays += _tiles(plan | {"heads": rows}, side, f["small"]["groups"])
        groups = [g for g in groups if g < f["small"]["at"][0]]
    inlays += _tiles(plan, side, groups)
    posts = [(side.a((c, c))[0], *high) for c, *high in _posts(plan, f)]
    lines = [(h, *side.a(span)) for h, span in _lines(plan, f)]
    made = panelled.layout(ends, z, gaps, lines, posts, (), inlays, plan["groove"])
    return made, side


def parts(plan):
    out = []
    for f in plan["fronts"]:
        made, side = pieces(plan, f)
        skin = patchwork.skin(side.line, made, plan["thick"], "inner")
        ends = side.a((f["from"], f["to"]))
        cut = [side.sign * c for c in f.get("mitres", [])]
        skin = panelled.mitred(side.line, skin, [(c, 1 if c == ends[1] else -1) for c in cut])
        out.append((f"_{f['name']}", list(skin.items()), []))
    return out
