"""The five storeys as one closed body over their outline, with every window, door, panel and louvre
opening in its skin, and what runs round them: base, string course, cornice, the skirting over the
terrace. Pure: a part is (label, [(material key, faces), ...], rods)."""

from facade import blocks, masonry
from facade.outline import Outline, course
from facade.relief import Patch

from . import arches, entrance, lamps, pipes, windows
from .design import DESIGN


def outline(plan):
    names = {name: k for k, name in enumerate(plan["fronts"])}
    return Outline(plan["ring"], plan["z"], names)


def spans(body, group, wide):
    """The openings of a group along its front, from left to right."""
    half = group.get("wide", wide) / 2
    return sorted(body.a(group["front"], v - half, v + half) for v in group["at"])


def add(body, front, patches):
    body.patches.setdefault(front, []).extend(patches)


def rows(plan, body):
    """The windows of the four storeys. Where a group has `panel` its third row has no sill: its
    surrounds run on down to the second row, round a sunk panel. The panels' bevels are returned."""
    g, z, out = DESIGN["window"], plan["rows"], []
    for group in plan["groups"]:
        front, panel = group["front"], group.get("panel", False)
        at = spans(body, group, g["wide"])
        for row in group["rows"]:
            under = plan["under"] if row == 3 and panel else None
            # in the first row and the `bare` ones a course is the sill
            sills = row != 1 and row not in group.get("bare", ()) and not under
            add(body, front, windows.group(at, z[str(row)], g, group.get("across", 2),
                                           joined=group.get("joined", False), sills=sills,
                                           near=row == 1, under=under))  # fmt: skip
        if panel:
            out += windows.bevels(body.line(front), at, plan["under"], g)
    for v in plan["small"]:
        at = spans(body, {"front": v["front"], "at": [v["at"]]}, g["wide"])
        add(body, v["front"], windows.group(at, z["5"], g, rows=2))
    return out


def attic(plan, body):
    """The openings between the piers, open up to the soffit: red louvres between a cream head and a
    red foot with a red board over them, or a sunk blank panel."""
    n = plan["attic"]
    (z0, z1, top), d = n["z"], n["deep"]
    for v in n["louvres"]:
        (a0, a1), mid = body.a(v["front"], *ends(v)), v["at"]
        half = n["mullion"] / 2
        add(body, v["front"], [
            Patch(a0, a1, z0, z1, d, "louvre"),
            Patch(a0, a1, z1, top, d - 0.05, "soffit"),
            Patch(a0, a1, z1 - n["head"], z1, d - 0.15, "pale"),
            Patch(a0, a1, z0, z0 + n["foot"], d - 0.13, "frame"),
            Patch(*body.a(v["front"], mid - half, mid + half), z0 + n["foot"], z1 - n["head"],
                  d - 0.09, "frame"),
        ])  # fmt: skip
    for v in n["blanks"]:
        add(body, v["front"], [Patch(*body.a(v["front"], *ends(v)), z0, top, n["blank"], "wall")])


def ends(v):
    return v["at"] - v["wide"] / 2, v["at"] + v["wide"] / 2


def blades(plan, body):
    """The slats of the louvres: closed bars with a sloping front, over each other."""
    n, out = plan["attic"], []
    pitch, deep = n["blade"]
    z0, z1 = n["z"][0] + n["foot"], n["z"][1] - n["head"]
    count = int((z1 - z0) / pitch)
    for v in n["louvres"]:
        line, (a0, a1) = body.line(v["front"]), body.a(v["front"], *ends(v))
        mid, half = (a0 + a1) / 2, n["mullion"] / 2
        for a, b in ((a0, mid - half), (mid + half, a1)):
            for k in range(count):
                z = z0 + (k + 0.5) * (z1 - z0) / count
                section = [(n["deep"] + 0.01, z + 0.05), (n["deep"] - deep, z - 0.05),
                           (n["deep"] + 0.01, z - 0.05)]  # fmt: skip
                near, far = ([(*line.at(x, d), h) for d, h in section] for x in (a, b))
                out += [near[::-1], far]
                out += [[near[i - 1], near[i], far[i], far[i - 1]] for i in range(3)]
    return out


def doors(plan, body):
    g = plan["door"]
    for v in plan["doors"]:
        a0, a1 = body.a(v["front"], v["at"] - v["wide"] / 2, v["at"] + v["wide"] / 2)
        add(body, v["front"], leaf((a0, a1), v, g))


def leaf(a, v, g):
    """A door in its frame: the panes are where the `columns` of each field, measured from the
    door's middle, cross its `rows`. `bars` stand before the leaves: (material key, from the middle,
    height, depth)."""
    (a0, a1), (z0, z1), mid = a, v["z"], (a[0] + a[1]) / 2
    back = g["back"] + g["step"]
    out = [
        Patch(a0, a1, z0, z1, g["back"], "frame"),
        Patch(a0 + g["edge"], a1 - g["edge"], z0, z1 - g["edge"], back, "door"),
    ]
    for field in v.get("panes", []):
        for c0, c1 in field["columns"]:
            out += [Patch(mid + c0, mid + c1, *h, back + g["deep"], "glass") for h in field["rows"]]
    for key, (b0, b1), z, deep in v.get("bars", []):
        out.append(Patch(mid + b0, mid + b1, *z, deep, key))
    return out


def arched(plan, body):
    """The round-headed windows of the ground floor: their bars."""
    n, bars = DESIGN["arch"], []
    for v in plan["arches"]:
        (mid, _), front = body.a(v["front"], v["at"], v["at"]), v["front"]
        body.inlay(front, *arches.opening(n, mid))
        bars += arches.glazing(n, body.line(front), mid)
    return bars


def service(plan, body):
    """The recess of the service entrance with its two-leaved door."""
    n, (z0, z1) = plan["service"], plan["service"]["z"]
    d, door, front = n["deep"], n["door"], n["front"]
    g = {**plan["door"], "back": d + door["back"]}
    joint = [-door["joint"], door["joint"]], [z0, door["head"] - g["edge"]]
    v = {"z": (z0, door["head"]), "bars": [("soffit", *joint, g["back"] + g["step"] + 0.02)]}
    add(body, front, [Patch(*body.a(front, *n["at"]), z0, z1, d, "wall")])
    add(body, front, leaf(body.a(front, *door["at"]), v, g))


def service_floor(plan, body):
    n = plan["service"]
    a, line = body.a(n["front"], *n["at"]), body.line(n["front"])
    deep = n["deep"] + n["door"]["back"] + 0.1
    return masonry.block(
        line, (a[0] - 0.05, a[1] + 0.05), (0.02, deep), (n["z"][0] - 0.4, n["floor"])
    )


def ground(plan, body):
    """The outline near the ground: with the bays that stand on it."""
    ring = []
    for k, p in enumerate(body.ring):
        ring.append(p)
        for bay in plan["bays"]:
            if body.names[bay["front"]] == k:
                line, (a, b) = body.line(bay["front"]), body.a(bay["front"], *bay["at"])
                ring += [line.at(a), line.at(a, -bay["out"]), line.at(b, -bay["out"]), line.at(b)]
    return ring


def gaps(body, ring, none):
    """What a course round `ring` leaves out, for outline.course: whole fronts of the body, or a
    front's stretch `to`."""
    out = []
    for k in range(len(ring)):
        line, long = blocks.side(ring, k)
        for v in none:
            front, whole = blocks.side(body.ring, body.names[v["front"]])
            span = body.a(v["front"], *v["to"]) if "to" in v else (0.0, whole)
            (a, d), (b, e) = (line.reach(front.at(x)) for x in span)
            a, b = max(a, 0.0), min(b, long)
            if abs(d) + abs(e) < 1e-6 and a < b:
                out.append((k, a, b))
    return out


def trims(plan, body):
    """The courses that run round the body: {material key: faces}."""
    low, none, out = ground(plan, body), plan["base"]["none"], {}
    for key, ring, profile, stops in (
        ("stone", body.ring, plan["cornice"]["profile"], plan["cornice"]["none"]),
        ("pale", low, DESIGN["string"], plan["string"]["none"]),
        ("base", low, DESIGN["base"], none),
        ("stone", low, DESIGN["cap"], none),
        ("pale", low, DESIGN["rim"], none),
        *((key, body.ring, v, plan["skirting"]["none"]) for key, v in plan["skirting"]["profiles"]),
    ):
        out.setdefault(key, []).extend(course(ring, profile, gaps(body, ring, stops)))
    return out


def raised(plan, body):
    """The blind raised panels of the ground floor."""
    n = plan["raised"]
    for v in n["at"]:
        a = body.a(v["front"], v["at"] - n["wide"] / 2, v["at"] + n["wide"] / 2)
        add(body, v["front"], [Patch(*a, *n["z"], -n["out"], "wall")])


def parts(plan):
    body = outline(plan)
    bevels = rows(plan, body)
    attic(plan, body)
    raised(plan, body)
    doors(plan, body)
    service(plan, body)
    entrance.open_in(body, plan["entrance"])
    bars = arched(plan, body)
    faces = body.faces(top="wall")
    return [
        ("", list(faces.items()), []),
        ("_panel_edges", [("wall", bevels)], []),
        ("_courses", list(trims(plan, body).items()), []),
        ("_louvres", [("louvre", blades(plan, body))], []),
        ("_arched_windows", [("frame", bars)], []),
        ("_service_floor_UNVERIFIED", [("floor", service_floor(plan, body))], []),
        *entrance.parts(body, plan["entrance"]),
        *pipes.parts(plan, body),
        *lamps.parts(plan, body),
    ]
