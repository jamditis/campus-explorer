"""Walls of clapboards or shingles, course by course, with corner boards, windows and doors in
casings. Pure: what is made is {material key: faces}."""

from facade import fitted
from facade.beams import beam, box
from facade.lapped import kept, lapped, upright
from facade.masonry import prism

from .planes import add, side

TUCK = 0.02  # m: how far a wall reaches into the roof on it
CORNERS = {"ne": (0, 0), "nw": (1, 0), "sw": (1, 1), "se": (0, 1)}
OF = {"north": ("u", 0), "south": ("u", 1), "east": ("s", 0), "west": ("s", 1)}


def outline(body, look, roofs, k):
    """A wall's elevation as a convex ring of (a, z), under the roofs that lie on it and over those
    it stands on. Its foot lies a little lower for each further body `k` of a house and on the east
    and west sides, so that no two lie in one plane."""
    n, (key, end) = body.get(look, {}), OF[look]
    end_wall = key == "s"
    face = side(look, body[key][end])
    a0, a1 = face.a(n.get("span", body["s" if key == "u" else "u"]))
    low, high = (
        n.get("from", body["base"] - 0.04 * k - 0.014 * end_wall),
        body.get("top", body["base"] + 20),
    )
    ring = [(a0, low), (a1, low), (a1, high), (a0, high)]
    for name in n.get("under", body["under"]):
        for shed in roofs[name]:
            ring = kept(ring, _over(face, shed, TUCK))
    for name in n.get("over", ()):
        for shed in roofs[name]:
            ring = kept(ring, _above(face, shed))
    return face, ring


def _unit(w, g):
    """The sizes of a window's or a door's parts: the house's own, unless this one has others."""
    return g["window"] | w.get("unit", {})


def _hole(spans, z, unit):
    """The opening for a casing, whose boards reach just over its edge."""
    a0, a1, z0, z1 = fitted.casing(spans, z, unit)
    return a0 + 0.004, a1 - 0.004, z0 + 0.004, z1 - 0.004


def _over(face, shed, more):
    """How far a roof's underside lies over a point (a, z) of a wall."""
    return lambda a, z: shed.under(*face.line.at(a)) + more - z


def _above(face, shed):
    """How far a point (a, z) of a wall lies over a roof's underside."""
    over = _over(face, shed, 0.0)
    return lambda a, z: -over(a, z)


def openings(face, n):
    """Every window and door of a wall in its own places: (the spans, the heights, itself)."""
    out = []
    for w in n.get("windows", ()):
        for middle in w["at"]:
            half = w["wide"] / 2
            spans = [(middle - half, middle + half)]
            if "sides" in w:  # a wide light between two narrow ones, all in one casing
                part, post = w["sides"]
                spans = [(spans[0][0], spans[0][0] + part), (spans[0][0] + part + post,
                         spans[0][1] - part - post), (spans[0][1] - part, spans[0][1])]  # fmt: skip
            elif "pair" in w:
                post = w["pair"] / 2
                spans = [(spans[0][0], middle - post), (middle + post, spans[0][1])]
            out.append((sorted(face.a(s) for s in spans), w["z"], w))
    for d in n.get("doors", ()):
        out.append(([face.a(d["at"])], d["z"], d))
    return out


def wall(body, look, roofs, g, k):
    """One wall of a house's `k`-th body with all that stands in it: (what its photograph shows,
    what is inferred)."""
    n, made, guessed = body.get(look, {}), {}, {}
    seen, start = n.get("seen", False), body["base"] + 0.03 * k - 0.014 * (OF[look][0] == "s")
    face, ring = outline(body, look, roofs, k)
    at = upright(face.line)
    found = openings(face, n)
    holes = [_hole(spans, z, _unit(w, g)) for spans, z, w in found]
    faces = lapped(at, ring, g["step"], g["lap"], g["thick"], holes, start)
    add(made if seen else guessed, "wall", [r for v in faces.values() for r in v])
    for spans, z, w in found:
        store = made if w.get("seen", seen) else guessed
        for key, rings in _fitted(at, spans, z, w, g, start).items():
            add(store, key, rings)
    if "flare" in n:  # the course over the ground floor's head kicks out and throws the water off
        a0, a1, z = min(a for a, _ in ring), max(a for a, _ in ring), n["flare"]
        kick = [(-0.06, z), (0.03, z), (0.03, z + g["step"]), (-0.004, z + g["step"])]
        add(made if seen else guessed, "wall", beam(at, kick, a0 + 0.03, a1 - 0.03))
    return made, guessed


def _fitted(at, spans, z, w, g, start):
    """What fills one opening: {material key: faces}. The courses' feet lie at `start` and up."""
    kind, unit = w.get("kind", "sash"), _unit(w, g)
    if kind == "door":
        made = fitted.panelled_door(at, spans[0], z, unit, w.get("panels", fitted.SIX_PANELS),
                                    w.get("lights", ()))  # fmt: skip
        add(made, "stone", box(at, _wider(spans, 0.115), (-0.13, 0.05), (z[0] - 0.09, z[0] - 0.02)))
        a = spans[0][1] - 0.06 if w.get("knob") != "left" else spans[0][0] + 0.06
        if "key" in w:  # not the colour of the front door
            made[w["key"]] = made.pop("door")
        half = (0.028, 0.028)
        add(made, "steel", box(at, (a - half[0], a + half[0]), (-0.01, unit["sash"] + 0.01),
                               (z[0] + 0.95 - half[1], z[0] + 0.95 + half[1])))  # fmt: skip
        return made
    if kind == "garage":
        return _garage(at, spans[0], z, w, unit)
    if kind == "fixed":
        made = fitted.fixed_pane(at, spans[0], z, unit, w.get("grid", (1, 1)))
    else:
        made = fitted.sash_window(at, spans, z, unit, w.get("grid", (1, 1)), lower=w.get("lower"))
    wide = unit["casing"][0]
    low = z[0] - 0.058
    if abs((low - start + 0.02) % g["step"] - 0.02) < 0.02:
        low -= 0.03  # the sill's underside keeps clear of a course's foot
    add(made, "trim", box(at, _wider(spans, wide + 0.025), (-0.075, 0.045), (low, z[0] + 0.015)))
    if "shutters" in w:
        leaf, off = w["shutters"], g["lap"] + 0.006
        a0, a1 = _wider(spans, wide + 0.01)
        for a in ((a0 - leaf, a0), (a1, a1 + leaf)):
            add(made, "shutter", fitted.louvred_shutter(at, a, (z[0] - 0.01, z[1] + 0.04), off))
    return made


def _wider(spans, more):
    return spans[0][0] - more, spans[-1][1] + more


def _garage(at, a, z, w, unit):
    """A sectional garage door in a flat casing."""
    wide, proud = unit["casing"]
    post = [(a[0] - wide, a[0] + 0.01), (a[1] - 0.01, a[1] + wide)]
    trim = [r for p in post for r in box(at, p, (-proud, 0.14), (z[0] - 0.015, z[1] - 0.01))]
    trim += box(at, (a[0] - wide, a[1] + wide), (-proud, 0.14), (z[1] - 0.01, z[1] + wide))
    ring = [(a[0], z[0] + 0.01), (a[1], z[0] + 0.01), (a[1], z[1]), (a[0], z[1])]

    def deeper(x, d, h):
        return at(x, d + 0.07, h)

    made = lapped(deeper, ring, (z[1] - z[0] - 0.01) / w["sections"], 0.014, 0.05)
    return {"trim": trim, "leaf": [r for v in made.values() for r in v]}


def corner_boards(body, roofs, g, k):
    """The upright boards that cover the ends of the courses at the outer corners."""
    out, wide, off, deep = [], g["corner"], 0.022, 0.03
    for name in body.get("corners", CORNERS):
        i, j = CORNERS[name]
        s, u = body["s"][i], body["u"][j]
        ds, du = (1, -1)[i], (1, -1)[j]  # the way into the house
        ring = [(-off, -off), (wide, -off), (wide, deep), (deep, deep), (deep, wide), (-off, wide)]
        ring = [(s + ds * x, u + du * y) for x, y in ring]
        tops = [min(r.under(*p) for r in _on(body, roofs)) for p in (ring[0], ring[1], ring[5])]
        top = min(*tops, body.get("top", 1e3))
        out += prism(
            ring if ds * du > 0 else ring[::-1],
            body.get("post", {}).get(name, body["base"]) - 0.04 * k - 0.028,
            top,
        )
    return out


def _on(body, roofs):
    return [shed for name in body["under"] for shed in roofs[name]]


def foundation(body, foot, k):
    """The masonry under the lowest course of a house's `k`-th body, a little behind it, down into
    the ground. `footing` sets a side back, where a wall with a door goes down past it."""
    (s0, s1), (u0, u1), e = body["s"], body["u"], 0.02 + 0.015 * (k % 2)
    n, e, w = (body.get("footing", {}).get(look, e) for look in ("north", "east", "west"))
    ring = [(s0 + e, u0 + n), (s1 - w, u0 + n), (s1 - w, u1 - n), (s0 + e, u1 - n)]
    return prism(ring, foot - 0.02 * k, body["base"] + 0.02 * (k + 1))
