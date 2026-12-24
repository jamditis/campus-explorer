"""Walls with their openings, roofs and what hangs on them, for the sheds on Clove Road. Pure; the
plan's numbers are the building's own s, u and z; a side is `front` (toward -u), `right` (+s),
`back` (+u) or `left` (-s)."""

from facade import blocks, flatroof, gabled, moreletters, pickets, relief
from facade.lowroof import pipe
from facade.mass import Mass
from facade.metalroof import _oriented, cap

SIDES = {"front": "east", "right": "north", "back": "west", "left": "south"}


def even(ends, count):
    """The places between `count` equal parts."""
    a, b = ends
    return [a + (b - a) * i / count for i in range(1, count)]


def window(body, side, at, z, g):
    """A window with even panes, `n` across and up, or with bars at given places."""
    posts = g["posts"] if "posts" in g else even(at, g["n"][0])
    rails = g["rails"] if "rails" in g else even(z, g["n"][1])
    body.window(side, at, z, g, posts, rails)
    for d in g.get("leaves", ()):  # a door leaf in the glazing: `at`, its head `top`, its light
        body.patch(side, d["at"], (z[0], d["top"] + 0.05), g["back"], g["frame"])
        lights = [tuple(h) for h in d["lights"]]
        body.leaf(side, d["at"], (z[0] + 0.01, d["top"]), g | {"stile": d["stile"]}, lights)


def door(body, side, at, z, g):
    """A steel door in a steel frame, of one leaf or of two."""
    body.patch(side, at, z, g["back"], g["frame"])
    (a0, a1), t, count = at, 0.06, g.get("count", 1)
    wide = (a1 - a0 - 2 * t) / count
    for i in range(count):
        low = a0 + t + i * wide
        body.patch(
            side,
            (low + 0.006, low + wide - 0.006),
            (z[0] + 0.01, z[1] - t),
            g["back"] + 0.04,
            g["leaf"],
        )


def rolling(body, side, at, z, g):
    """A sectional door: `rows` panels with a groove between them, deep in its opening; `strip` is
    the z of a white section with four small lights."""
    body.patch(side, at, z, g["back"] - 0.03, g["frame"])
    a0, a1 = at[0] + 0.06, at[1] - 0.06
    body.patch(side, (a0, a1), (z[0] + 0.005, z[1] - 0.06), g["back"] + 0.02, g["leaf"])
    high = (z[1] - 0.06 - z[0]) / g["rows"]
    for i in range(g["rows"]):
        h = z[0] + i * high
        body.patch(side, (a0 + 0.02, a1 - 0.02), (h + 0.02, h + high - 0.02), g["back"], g["leaf"])
    if "strip" in g:
        z0, z1 = g["strip"]
        body.patch(side, (a0 + 0.03, a1 - 0.35), (z0, z1), g["back"] - 0.02, "white")
        for a in even((a0 - 0.45, a1 + 0.15), 5):
            lights = (a - 0.25, a + 0.25), (z0 + 0.25, z1 - 0.25)
            body.patch(side, *lights, g["back"], "glass")


KINDS = {"window": window, "door": door, "rolling": rolling}


def walls(plan, b):
    """One block as a closed shell with its openings."""
    body = Mass(b["s"], b["u"], b["z"])
    for o in b.get("openings", []):
        g = plan["kinds"][o["kind"]]
        for at in o["at"]:
            KINDS[g["what"]](body, SIDES[o["side"]], tuple(at), tuple(o.get("z", g.get("z"))), g)
    inset, roof = (b["rim"], b["deck"]) if "rim" in b else (0.4, None)
    return body.faces(b.get("face", "wall"), b.get("top", "dark"), inset, roof)


def roofs(plan):
    """All roofs with their gutters; and their ribs, where the sheet has `guessed_ribs`."""
    made, ribs = [], []
    for r in plan.get("roofs", []):
        n = plan["sheet"]
        body = gabled.roof([tuple(p) for p in r["line"]], r["base"], r["s"], n, r["rakes"])
        if n.get("guessed_ribs"):
            slopes = len(r["line"]) - 1
            ribs += body["roof"][slopes:]
            body["roof"] = body["roof"][:slopes]
        body[n["what"]] = body.pop("roof")
        body[n["edge"]] = body.pop("trim")
        if len(r["line"]) == 3:  # a sheet over the ridge
            (s0, s1), (u, z) = r["s"], r["line"][1]
            past = [-0.13 if raked else -0.02 for raked in r["rakes"]]
            body[n["what"]] += cap((s0, u, z), (s1, u, z), n["cap"], 0.06, past=past)
        made.append(body)
    out = relief.merged(*made)
    for n in plan.get("strips", []):  # sheet along an eave, `z` over the roof's `line`
        section = [(u, z + n["z"][0]) for u, z in n["line"]]
        section += [(u, z + n["z"][1]) for u, z in n["line"][::-1]]
        sides, ends = gabled.bar(section, n["s"])
        out.setdefault(n["what"], []).extend([*sides, *ends])
    for g in plan.get("gutters", []):
        out.setdefault(plan["sheet"]["edge"], []).extend(
            gabled.gutter(g["u"], g["s"], g["z"], g["wide"], g["way"])
        )
    return out, {plan["sheet"]["what"]: ribs}


def hipped(n):
    """A small hipped roof as one closed body on its four walls' tops: {what: faces}."""
    s0, s1, u0, u1 = n["rect"]
    z, top, foot = n["z"], n["top"], n["z"] - n["deep"]
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    peak = [(*p, top) for p in n["ridge"]]
    low, lip = ([(*p, h) for p in ring] for h in (foot, z))
    if len(peak) == 1:
        slopes = [[lip[i], lip[(i + 1) % 4], peak[0]] for i in range(4)]
    else:  # the ridge runs along u from the front hip to the back
        a, b = peak
        slopes = [
            [lip[0], lip[1], a],
            [lip[1], lip[2], b, a],
            [lip[2], lip[3], b],
            [lip[3], lip[0], a, b],
        ]
    edge = [[low[i], low[(i + 1) % 4], lip[(i + 1) % 4], lip[i]] for i in range(4)]
    return {"red_roof": slopes, "trim": edge, "white": [low[::-1]]}


def steps(n):
    """A landing with a flight down from it as one solid. `way` is the direction down ("+s", "-u",
    ...), `along` the values from the wall's end of the landing to its edge, `across` its width."""
    (a, b), z, foot = n["along"], n["z"], n["foot"]
    section, x, h = [(a, foot), (a, z), (b, z)], b, z
    sign = 1 if b > a else -1
    for i in range(n["risers"]):
        h -= n["rise"]
        section.append((x, h))
        if i < n["risers"] - 1:
            x += sign * n["tread"]
            section.append((x, h))
    section[-1] = (x, foot)
    return prism(section, n["across"], n["axis"])


def prism(section, across, axis):
    """The solid of a ring of (along, z) that runs across; `along` counts on `axis`."""

    def at(p, c):
        return (p[0], c, p[1]) if axis == "s" else (c, p[0], p[1])

    low, high = ([at(p, c) for p in section] for c in across)
    n = len(section)
    faces = [[low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]] for i in range(n)]
    return _oriented([*faces, low[::-1], high])


def lettering(plan):
    """{part: the plates of its lines}"""
    out = {}
    for t in plan.get("letters", []):
        b, side = plan["walls"][t.get("block", 0)], SIDES[t["side"]]
        body = Mass(b["s"], b["u"], b["z"])
        a = body.a(side, *t["at"])
        out.setdefault(t.get("label", "_letters"), []).extend(
            moreletters.word(body.line(side), t["text"], a, tuple(t["z"]), (-0.03, 0.02))
        )
    return out


def boxes(plan, key="boxes"):
    out = {}
    for what, s, u, z in plan.get(key, []):
        out.setdefault(what, []).extend(blocks.box(s, u, z))
    return out


def fittings(plan):
    """What hangs on the walls and stands on the roofs, by its material: boxes, pipes, vents and
    machines."""
    out = boxes(plan)
    for what, radius, points in plan.get("pipes", []):
        skin, ends = pipe([tuple(p) for p in points], radius, 6)
        out.setdefault(what, []).extend([*skin, *ends])
    for s, u, deck, top, radius, *what in plan.get("vents", []):
        out.setdefault(what[0] if what else "white", []).extend(
            flatroof.vent((s, u), deck, top, radius)
        )
    for s, u, z in plan.get("units", []):
        for key, faces in flatroof.unit(s, u, z).items():
            out.setdefault(key, []).extend(faces)
    return out


def ribs(plan):
    """The upright ribs of a sheet metal front (toward -u), cut out where the openings are."""
    out = []
    for r in plan.get("ribs", []):
        (s0, s1), (z0, z1) = r["s"], r["z"]
        count = round((s1 - s0) / r["pitch"])
        for i in range(1, count):
            s, foot = s0 + i * (s1 - s0) / count, z0
            for (a, b), head in r["openings"]:
                if a - 0.06 < s < b + 0.06:
                    foot = head + 0.08
            out += blocks.box((s - 0.022, s + 0.022), (r["u"] - 0.022, r["u"] + 0.02), (foot, z1))
    return out


def ground_work(plan):
    """Plinths, landings, flights and ramps."""
    out = []
    for s, u, z in plan.get("slabs", []):
        out += blocks.box(s, u, z)
    for n in plan.get("flights", []):
        out += steps(n)
    for n in plan.get("ramps", []):
        out += prism([tuple(p) for p in n["section"]], n["across"], n["axis"])
    return out


def rails(plan, key="rails"):
    out = []
    for path, own in plan.get(key, []):
        out += pickets.rail([tuple(p) for p in path], plan["rail"] | own)
    return out


def parts(plan):
    """[(label, [(material, faces)], rods)]"""
    made = {}
    for b in plan["walls"]:
        made.setdefault(b["label"], []).append(walls(plan, b))
    if "ribs" in plan:
        made.setdefault("_walls", []).append({"wall": ribs(plan)})
    whole, guessed = roofs(plan)
    made["_roof"], made["_roof_ribs_UNVERIFIED"] = [whole], [guessed]
    for label, n in plan.get("hipped", {}).items():
        made.setdefault(label, []).append(hipped(n))
    for label, plates in lettering(plan).items():
        made[label] = [{"letters": plates}]
    made["_fittings"] = [fittings(plan)]
    if "guessed_boxes" in plan:
        made["_fittings_UNVERIFIED"] = [boxes(plan, "guessed_boxes")]
    made["_landings"] = [{"concrete": ground_work(plan)}]
    if "rails" in plan:
        made["_rails"] = [{"rail": rails(plan)}]
    if "guessed_rails" in plan:
        made["_rails_UNVERIFIED"] = [{"rail": rails(plan, "guessed_rails")}]
    merged = ((label, relief.merged(*several)) for label, several in made.items())
    return [
        (label, [(k, f) for k, f in faces.items() if f], [])
        for label, faces in merged
        if any(faces.values())
    ]
