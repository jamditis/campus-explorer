"""Plain halls under flat roofs, told by lists in a plan file: blocks behind parapets, rows of
openings of a few kinds, joints between panels, bands along a wall. All become the boxes of
carved.py, so that a hall closes into one shell however its blocks meet. Pure.

`walls` names the wall faces, {name: [face, heading]}, as carved.Side takes them; every other place
is given in the frame's own s, u and z. Later blocks take the place of earlier ones, so a plan
lists the low ones first.
"""

from .carved import Side, shell

SKIN = 0.1  # m: how thick the roof's membrane lies in the deck


def sides(plan):
    return {name: Side(*v) for name, v in plan["walls"].items()}


def spread(span, low, high):
    return span[0] - low, span[1] + high


def block(v):
    """A mass from `z[0]` to its rim `z[1]`. With a `roof` the walls stand `rim` thick round it,
    [south, east, north, west], 0 where a higher block closes that side; `cope` is what lies on
    them: (material, height, how far it stands out, for all four sides or each). Without a
    material it is a hole."""
    s, u, (foot, top) = v["s"], v["u"], v["z"]
    out = [(s, u, (foot, top), v["what"])]
    if "roof" not in v:
        return out
    south, east, north, west = v["rim"]
    if "cope" in v:
        what, high, proud = v["cope"]
        proud = proud if isinstance(proud, list) else [proud] * 4
        lip = [o * (w > 0) for o, w in zip(proud, v["rim"], strict=True)]
        wide = spread(s, lip[3], lip[1]), spread(u, lip[0], lip[2])
        out.append((*wide, (top - high, top), what))
    inner = spread(s, -west, -east), spread(u, -south, -north)
    out.append((*inner, (v["roof"] - SKIN, v["roof"]), v["deck"]))
    return [*out, (*inner, (v["roof"], top), None)]


def opening(side, at, z, k):
    """A window or a door of the kind `k`: a reveal `deep`, a frame `wide` round its panes, uprights
    between its `lights`, or at `bars` (parts of its breadth), rails at `rails` (heights; of the
    material `railed` when they differ from the frame), a sill
    (height, how far it stands out, how much broader it is on each side)."""
    (a0, a1), (z0, z1), deep, wide = sorted(at), z, k["deep"], k["wide"]
    bar, out = k.get("bar", wide) / 2, []
    if "sill" in k:
        high, proud, broad, *what = k["sill"]
        ends = spread((a0, a1), broad, broad)
        out.append(side.box(ends, (-proud, deep), (z0 - high, z0), *(what or ["sill"])))
    out.append(side.box((a0, a1), (0, deep), z, None))
    out.append(side.box((a0, a1), (deep, deep + 0.09), z, k["what"]))
    lights = k.get("lights", 1)
    parts = k.get("bars") or [i / lights for i in range(1, lights)]
    mids = [a0 + (a1 - a0) * p for p in parts]
    ups = [a0 + wide, *(m + e for m in mids for e in (-bar, bar)), a1 - wide]
    rails = [h for h in k.get("rails", []) if z0 + wide < h < z1 - wide]
    rows = [z0 + k.get("foot", wide), *(h + e for h in rails for e in (-bar, bar)), z1 - wide]
    for a in zip(ups[::2], ups[1::2], strict=True):
        for h in zip(rows[::2], rows[1::2], strict=True):
            out.append(side.box(a, (deep, deep + 0.05), h, None))
            out.append(side.box(a, (deep + 0.05, deep + 0.09), h, k.get("pane", "glass")))
    if "railed" in k:
        ends = (a0 + wide, a1 - wide)
        out += [side.box(ends, (deep, deep + 0.09), (h - bar, h + bar), k["railed"]) for h in rails]
    return out


def openings(plan):
    walls, out = sides(plan), []
    for v in plan["openings"]:
        for at in v["at"]:
            out += opening(
                walls[v["wall"]], at, v["z"], plan["kinds"][v["kind"]] | v.get("own", {})
            )
    return out


def joints(plan):
    """Grooves in a wall of panels: `down` at places along it, `across` at heights."""
    walls, (wide, deep), out = sides(plan), plan["joint"], []
    for v in plan["joints"]:
        side = walls[v["wall"]]
        for a in v.get("down", []):
            out.append(side.box((a - wide / 2, a + wide / 2), (0, deep), v["z"], None))
        for z in v.get("across", []):
            out.append(side.box(v["at"], (0, deep), (z - wide / 2, z + wide / 2), None))
    return out


def bands(plan):
    walls = sides(plan)
    return [walls[v["wall"]].box(v["at"], v["d"], v["z"], v["what"]) for v in plan["bands"]]


def boxes(plan):
    made = [b for v in plan["blocks"] for b in block(v)]
    return [*made, *bands(plan), *joints(plan), *openings(plan)]


def within(box, zone):
    """The part of a box that lies in a zone, or None."""
    cut = [(max(a[0], b[0]), min(a[1], b[1])) for a, b in zip(box, zone, strict=False)]
    return None if any(b - a < 1e-6 for a, b in cut) else (*cut, box[3])


def parts(plan):
    """[(label, [(material key, faces), ...], [])]: the hall, and what lies in each of its
    `zones`, {label: {"s", "u", "z"}}, as a shell of its own: what no photograph shows."""
    made = boxes(plan)
    zones = {k: (v["s"], v["u"], v["z"]) for k, v in plan.get("zones", {}).items()}
    out = [("", shell([*made, *((*z, None) for z in zones.values())]))]
    for label, zone in zones.items():
        out.append((label, shell([b for b in (within(b, zone) for b in made) if b])))
    return [(label, list(faces.items()), []) for label, faces in out]
