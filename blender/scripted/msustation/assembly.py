"""A part of the station put together from its plan entry: glazed `halls` and `rooms`, their
`roofs`, floor `slabs`, plain `boxes`, `pipes`, and doors that stay closed. Pure; faces are rings
of (s, u, z) that look out.
"""

import json
from pathlib import Path

from facade import blocks, lowroof, metalroof, typed, unseen
from facade.relief import merged

from . import gallery

MAKE = json.loads((Path(__file__).parent / "make.json").read_text())["make"]


def held(p, axis, value, sign):
    """A point brought back to the side of `value` where `sign` points."""
    p = list(p)
    p[axis] = sign * max(sign * p[axis], sign * value)
    return tuple(p)


def hipped(plan, n):
    """A hipped roof over the outline `rect` of its gutters, from the level `eave` up to `ridge`,
    with its gutter and fascia along `runs` (all round without them) and the ceiling under it.
    `clip` ends it flush at a value of s or u, and `lines` drops the roof's caps past it; `board`
    is how far the fascia hangs under the eave where that differs from the other roofs."""
    r, h = n["roof"], n["hip"]
    s0, s1, u0, u1 = plan["rect"]
    e = plan["eave"]
    half = min(s1 - s0, u1 - u0) / 2 - 0.03
    q = (plan["ridge"] - e) / half
    inner = (s0 + 0.03, s1 - 0.03, u0 + 0.03, u1 - 0.03)
    planes = metalroof.hip(inner, e, q)
    lines = metalroof.hips(planes)
    if "clip" in plan:
        axis, value, sign = plan["clip"]
        planes = [p for p in (metalroof.clipped(p, axis, value, sign) for p in planes) if p]
        lines = [
            [held(p, axis, value + 0.02 * sign, sign) for p in line]
            for line in metalroof.hips(planes)
        ]
    made = metalroof.sheet(planes, h, e - r["sheet"])
    out = {"red": [*made["red"], *metalroof.caps(planes, h, lines)], "ceiling": made["soffit"]}
    wide, tall = r["gutter"]
    t = r["sheet"]
    gutter = [(-wide, -tall), (-0.03, -tall), (0.0, 0.04 - tall), (0.0, 0.012), (-0.026, 0.012),
              (-0.026, -t - 0.012), (-wide, -t - 0.012)]  # fmt: skip
    low = -plan.get("board", r["board"])
    board = [(-wide - 0.03, low), (-wide, low), (-wide, 0.03 - tall), (-wide - 0.03, 0.03 - tall)]
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    out["gutter"] = []
    for profile in (gutter, board):
        placed = [(o, e + z) for o, z in profile]
        for run in plan.get("runs", []):
            out["gutter"] += blocks.strip([tuple(p) for p in run], placed)
        if "runs" not in plan:
            out["gutter"] += blocks.loop(ring, placed)
    c, z = wide + 0.034, e - r["ceiling"]
    for a, b, lo, hi in plan.get("ceilings", [[s0 + c, s1 - c, u0 + c, u1 - c]]):
        out["ceiling"] += blocks.box((a, b), (lo, hi), (z, z + 0.04))
    if "snow" in plan:
        n, up = {"back": 0.42, "bars": [0.07, 0.14], "bar": 0.03, "step": 0.92, "top": 0.16}, q
        for p, w in plan["snow"]:
            out["red"] += metalroof.rail((*p, e), (*w, e), up, n)
    return out


def lift_door(door):
    """A closed lift door of two leaves in a steel surround, on a wall that looks to the side
    `faces` at the place `at` (a value of s for north and south, of u for east and west). With
    `glazed` the leaves are dark glass in steel, with a rail that high over the sill."""
    (a0, a1), (z0, z1), at = door["wide"], door["z"], door["at"]
    along, sign = door["faces"] in ("east", "west"), 1 if door["faces"] in ("north", "west") else -1
    middle, out = (a0 + a1) / 2, {}

    def put(what, a, d, z):
        d = tuple(sorted(at + sign * v for v in d))
        out.setdefault(what, []).extend(blocks.box(*((a, d) if along else (d, a)), z))

    put("steel", (a0 - 0.09, a0), (0.0, 0.05), (z0, z1 + 0.09))
    put("steel", (a1, a1 + 0.09), (0.0, 0.05), (z0, z1 + 0.09))
    put("steel", (a0, a1), (0.0, 0.05), (z1, z1 + 0.09))
    for a, b in ((a0, middle - 0.003), (middle + 0.003, a1)):
        if "glazed" not in door:
            put("lift", (a, b), (0.0, 0.02), (z0, z1))
            continue
        rail = z0 + door["glazed"]
        put("dark", (a + 0.02, b - 0.02), (0.0, 0.015), (z0 + 0.02, z1 - 0.02))
        put("steel", (a, a + 0.05), (0.004, 0.03), (z0, z1))
        put("steel", (b - 0.05, b), (0.004, 0.03), (z0, z1))
        put("steel", (a + 0.05, b - 0.05), (0.004, 0.03), (rail - 0.05, rail + 0.05))
    put("black", (a1 + 0.2, a1 + 0.32), (0.0, 0.015), (z0 + 0.95, z0 + 1.25))
    return out


def whole(plan):
    """The plan entry with what it takes over from the entry `like` it."""
    if "like" not in plan:
        return plan
    entries = json.loads((Path(__file__).parent / "stairs.json").read_text())["buildings"]
    return next(e for e in entries if e["name"] == plan["like"]) | plan


def slope(what, profile, u):
    """A body with a level or falling top: its `profile` of (s, z) between two values of u."""
    rows = [[(s, v, z) for s, z in profile] for v in u]
    return {what: gallery.turned_out(lowroof.tube(rows))}


def parts(plan):
    """[(label, [(material, faces)], bars)] of one plan entry."""
    n, bars, made = MAKE, [], []
    for hall in plan.get("halls", []):
        faces, rails = gallery.hall(hall, n)
        made.append(faces)
        bars += rails
    made += [gallery.room(room, n["wall"]) for room in plan.get("rooms", [])]
    made += [hipped(roof, n) for roof in plan.get("roofs", [])]
    for rect, z, *what in plan.get("slabs", []):
        made.append(gallery.slab(rect, z, *what))
    for what, s, u, z in plan.get("boxes", []):
        made.append({what: blocks.box(s, u, z)})
    made += [slope(*body) for body in plan.get("profiles", [])]
    for what, radius, *points in plan.get("pipes", []):
        bars += [(what, radius, p, q) for p, q in zip(points, points[1:], strict=False)]
    made += [lift_door(door) for door in plan.get("lift_doors", [])]
    faces = merged(*made)
    if "turn" in plan:
        faces, bars = gallery.around(plan["turn"], faces), gallery.around(plan["turn"], bars)
    return [("", [(what, rings) for what, rings in faces.items() if rings], bars)]


def finished(plan, parts):
    """The `parts` of a plan entry under the names of their objects, with its `words` as one more.
    What is inferred, by the entry's own name or by its list `unseen`, says so at the name's end."""
    words, whole, mark = {}, list(parts), "_UNVERIFIED"
    for w in plan.get("words", []):
        faces = typed.word(w["text"], w["at"], w["toward"], w["high"], w["long"])
        if "turn" in plan:
            faces = gallery.around(plan["turn"], {0: faces})[0]
        words.setdefault(w["what"], []).extend(faces)
    if words:
        whole.append(("_words", list(words.items()), []))
    base, guessed = plan["name"].removesuffix(mark), plan["name"].endswith(mark)
    return [
        (base + label.removesuffix(mark) + mark if guessed else base + label, pieces, bars)
        for label, pieces, bars in unseen.apart(whole, plan.get("unseen", []))
    ]
