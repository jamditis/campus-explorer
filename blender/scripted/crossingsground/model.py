"""Things that stand on the ground round Hawk Crossings and Sinatra Hall and that no other builder
makes: letter boxes, cabinets, dumpsters, the chiller, containers, a shed, two old lamps, a small
landing, the trunks of the purple trees, the edges of the steps (`build_cheeks`) and the name
boards (`build_board`). Each of the other things is a `ground_box`: `at` [x, y, z] the middle of
its foot, `angle` the way its u side faces in degrees from east, `size` [along u, across, height]
and a `kind`. The shapes are pure geometry (tests/py/test_crossingsground.py); `build` writes them.
Outer sizes come from the laser scan and the photographs, the detail on them is by eye
(UNVERIFIED)."""

import math

import geom
import letters as capitals
from studentcourt.model import bar

try:
    import kit
except ImportError:  # outside Blender: the tests use the pure part
    kit = None

COLOURS = ("colour", "band", "posts", "words")
DARK, STEEL, PALE = "#2b2d2e", "#8d9295", "#c4c0b4"


def letters(w, d, h):
    """A cluster of letter boxes on two feet, its doors toward +u: five rows of four doors and one
    row of parcel doors under them."""
    out = [((-w / 2, w / 2, -d / 2, d / 2, 0.42, h), None)]
    out += [((-0.12, 0.12, s * d * 0.3 - 0.08, s * d * 0.3 + 0.08, 0, 0.42), DARK) for s in (-1, 1)]
    rows = [0.46, 0.78] + [0.78 + (h - 0.05 - 0.78) * k / 5 for k in range(1, 6)]
    for i, (a, b) in enumerate(zip(rows, rows[1:], strict=False)):
        n = 2 if i == 0 else 4
        for j in range(n):
            v = -d / 2 + 0.05 + (d - 0.1) * j / n
            face = (w / 2, w / 2 + 0.012, v + 0.012, v + (d - 0.1) / n - 0.012)
            out.append(((*face, a + 0.012, b - 0.012), "#d5cfbc"))
    return out


def cabinet(w, d, h):
    """A box on a low plinth with a lid that stands out and doors along its longer side."""
    out = [((-w / 2 - 0.08, w / 2 + 0.08, -d / 2 - 0.08, d / 2 + 0.08, 0, 0.12), PALE)]
    out += [((-w / 2, w / 2, -d / 2, d / 2, 0.12, h - 0.05), None)]
    out += [((-w / 2 - 0.03, w / 2 + 0.03, -d / 2 - 0.03, d / 2 + 0.03, h - 0.05, h), None)]
    long, short = max(w, d), min(w, d)
    n = max(1, round(long / 0.9))
    for k in range(1, n):
        s = -long / 2 + long * k / n
        for side in (-1, 1):
            low, high = sorted((side * short / 2, side * (short / 2 + 0.006)))
            along = (s - 0.012, s + 0.012)
            seam = (*along, low, high) if w >= d else (low, high, *along)
            out.append(((*seam, 0.2, h - 0.12), DARK))
    return out


def container(w, d, h):
    """A steel container: ribs on its walls, posts at its corners and doors at its +u end."""
    out = [((-w / 2 + 0.04, w / 2 - 0.04, -d / 2 + 0.04, d / 2 - 0.04, 0, h - 0.03), None)]
    for u in (-w / 2, w / 2 - 0.12):
        for v in (-d / 2, d / 2 - 0.12):
            out.append(((u, u + 0.12, v, v + 0.12, 0, h), None))
    n = round(w / 0.28)
    for k in range(1, n):
        u = -w / 2 + w * k / n
        for v in (-d / 2 + 0.01, d / 2 - 0.04):
            out.append(((u - 0.07, u + 0.07, v, v + 0.03, 0.15, h - 0.12), None))
    for v in (-d * 0.3, -d * 0.12, d * 0.12, d * 0.3):
        out.append(((w / 2 - 0.04, w / 2 - 0.005, v - 0.02, v + 0.02, 0.1, h - 0.1), STEEL))
    return out


def dumpster(w, d, h):
    """An open steel box with a rim and pockets for the fork at both sides."""
    t = 0.06
    out = [((-w / 2, w / 2, -d / 2, d / 2, 0.08, 0.16), None)]
    for v in (-d / 2, d / 2 - t):
        out.append(((-w / 2, w / 2, v, v + t, 0.16, h), None))
    for u in (-w / 2, w / 2 - t):
        out.append(((u, u + t, -d / 2 + t, d / 2 - t, 0.16, h), None))
    for v in (-d / 2 - 0.12, d / 2):
        out.append(((-w * 0.32, w * 0.32, v, v + 0.12, h * 0.45, h * 0.45 + 0.14), None))
    out.append(((-w / 2 + t, w / 2 - t, -d / 2 + t, d / 2 - t, 0.16, h * 0.55), DARK))
    return out


def chiller(w, d, h):
    """An air-cooled chiller: a frame with coils in its long sides; the fans are `fans`."""
    out = [((-w / 2, w / 2, -d / 2, d / 2, 0, 0.22), DARK)]
    out += [((-w / 2 + 0.1, w / 2 - 0.1, -d / 2 + 0.1, d / 2 - 0.1, 0.22, h - 0.3), DARK)]
    out += [((-w / 2, w / 2, -d / 2, d / 2, h - 0.3, h - 0.12), None)]
    n = max(2, round(d / 1.1))
    for k in range(n + 1):
        v = -d / 2 + (d - 0.1) * k / n
        for u in (-w / 2, w / 2 - 0.1):
            out.append(((u, u + 0.1, v, v + 0.1, 0.22, h - 0.3), None))
    return out


def fans(w, d, h):
    """The middles of the chiller's fans [(u, v)] and their radius: two rows along it."""
    n = max(2, round(d / 1.0))
    spots = [(u, -d / 2 + d * (k + 0.5) / n) for u in (-w / 4, w / 4) for k in range(n)]
    return spots, min(w / 4, d / n / 2) * 0.86


def shed(w, d, h):
    """The walls of a shed; its roof is `shed_roof`."""
    return [((-w / 2 + 0.15, w / 2 - 0.15, -d / 2 + 0.15, d / 2 - 0.15, 0, h - 0.45), "#8c7f70")]


def shed_roof(w, d, h):
    """A low gable along u with closed ends. Points and faces, wound outward."""
    e, f = h - 0.5, h - 0.38
    ring = [(-d / 2, e), (d / 2, e), (d / 2, f), (0.0, h), (-d / 2, f)]
    n = len(ring)
    verts = [(u, v, z) for u in (-w / 2, w / 2) for v, z in ring]
    faces = [(i + n, (i + 1) % n + n, (i + 1) % n, i) for i in range(n)]
    return verts, [*[q[::-1] for q in faces], tuple(range(n))[::-1], tuple(range(n, 2 * n))]


def slab(w, d, h):
    return [((-w / 2, w / 2, -d / 2, d / 2, 0, h), None)]


SHAPES = {
    "cabinet": cabinet,
    "chiller": chiller,
    "container": container,
    "dumpster": dumpster,
    "letters": letters,
    "shed": shed,
    "slab": slab,
}
ROUND = ("old_lamp", "post", "trunk")  # drawn with tubes


def boxes(plan):
    """The boxes of a thing as ((u0, u1, v0, v1, z0, z1), colour), z from its foot; no colour means
    the thing's own."""
    return SHAPES[plan["kind"]](*plan["size"]) if plan["kind"] in SHAPES else []


def outline(plan):
    """The ring a thing stands on, anticlockwise."""
    w, d = plan["size"][:2]
    t = math.radians(plan["angle"])
    c, s = math.cos(t), math.sin(t)
    x, y = plan["at"][:2]
    corners = ((-w, -d), (w, -d), (w, d), (-w, d))
    ring = [(x + (u * c - v * s) / 2, y + (u * s + v * c) / 2) for u, v in corners]
    return ring if geom.area(ring) > 0 else ring[::-1]


def cheeks(plan):
    """The thin concrete edges at both sides of a flight in a lawn: they close the ground's cut
    edge above the treads. `sides` holds the two lines [x, y, z] from the top riser to the foot, z
    the lawn's level there. Points and faces of each, wound outward."""
    out = []
    for side in plan["sides"]:
        top = [p[2] for p in side]
        low = min(top) - 0.6
        out.append(bar([p[:2] for p in side], [low] * len(side), top, plan["width"]))
    return out


def build_cheeks(plan, name):
    grey = kit.mat("concrete", "step_edge", kit.srgb(plan.get("colour", "#b4afa5")), 0.85)
    b = kit.Builder(name)
    for part in cheeks(plan):
        b.faces(*part, grey)
    return [b.finish(weld=0.0, recalc=False)]


def board(plan):
    """A name board on two posts: `size` [width, height of the board], its foot `clear` over the
    ground, a `band` across its top, the `lines` of words [text, height of a capital] under it.
    Boxes (u0, u1, v0, v1, z0, z1) by part, u along the board, and the words' pieces [(u, z)]."""
    w, h = plan["size"]
    z0, z1, d = plan["clear"], plan["clear"] + h, 0.035
    parts = {"panel": [(-w / 2, w / 2, -d, d, z0, z1 - plan["band_height"])]}
    parts["band"] = [(-w / 2, w / 2, -d, d, z1 - plan["band_height"], z1)]
    parts["posts"] = [(s * w / 2 - 0.05, s * w / 2 + 0.05, -0.05, 0.05, -0.35, z1) for s in (-1, 1)]
    words, free = [], h - plan["band_height"]
    tall = sum(t for _, t in plan["lines"])
    gap = (free - tall) / (len(plan["lines"]) + 1)
    z = z1 - plan["band_height"]
    for text, height in plan["lines"]:
        z -= gap + height
        words += [[(x, z + y) for x, y in piece] for piece in capitals.pieces(text, height)]
    return parts, words


def build_board(plan, name):
    metal = {k: kit.mat("metal", f"board_{plan[k][1:]}", kit.srgb(plan[k]), 0.6) for k in COLOURS}
    b, place = kit.Builder(name), kit.placer(plan["at"], plan["angle"])
    parts, words = board(plan)
    for part, own in (("panel", "colour"), ("band", "band"), ("posts", "posts")):
        for u0, u1, v0, v1, z0, z1 in parts[part]:
            mid = place((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)
            b.box(mid, (u1 - u0, v1 - v0, z1 - z0), metal[own], angle=plan["angle"])
    for side in (-1, 1):  # readable from both sides
        for piece in words:
            ring = [place(-side * x, side * 0.04, z) for x, z in piece]
            b.faces(ring, [tuple(range(len(ring)))], metal["words"])
    return [b.finish(weld=0.0, recalc=False)]


def build(plan, name):
    colour = plan["colour"]
    stony = plan["kind"] in ("slab", "shed")

    def material(hexed):
        kind = "concrete" if hexed == PALE or (stony and hexed == colour) else "metal"
        return kit.mat(kind, f"ground_thing_{hexed[1:]}", kit.srgb(hexed), 0.75)

    b, place = kit.Builder(name), kit.placer(plan["at"], plan["angle"])
    w, d, h = plan["size"]
    for (u0, u1, v0, v1, z0, z1), own in boxes(plan):
        mid = place((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)
        b.box(mid, (u1 - u0, v1 - v0, z1 - z0), material(own or colour), angle=plan["angle"])
    if plan["kind"] == "chiller":
        spots, r = fans(w, d, h)
        for u, v in spots:
            b.tube(place(u, v, h - 0.13), place(u, v, h), r, material(STEEL), 16)
            b.tube(place(u, v, h), place(u, v, h + 0.01), r * 0.88, material(DARK), 16)
    elif plan["kind"] == "shed":
        verts, faces = shed_roof(w, d, h)
        b.faces([place(*p) for p in verts], faces, material(colour))
    elif plan["kind"] == "trunk":
        wood = kit.mat("wood", f"trunk_{colour[1:]}", kit.srgb(colour), 0.95)
        b.tube(place(0, 0, 0), place(0, 0, h * 0.55), w / 2, wood, 8, w / 2.6)
        for k in range(4):
            t = math.radians(90 * k + 30)
            tip = place(0.4 * math.cos(t), 0.4 * math.sin(t), h)
            b.tube(place(0, 0, h * 0.5), tip, w / 3, wood, 6, w / 7)
    elif plan["kind"] == "post":
        b.tube(place(0, 0, 0), place(0, 0, h - 0.05), w / 2, material(colour), 12)
        b.tube(place(0, 0, h - 0.05), place(0, 0, h), w / 2, material(colour), 12, w / 5)
    elif plan["kind"] == "old_lamp":
        b.tube(place(0, 0, -0.3), place(0, 0, 0.5), w / 2, material(PALE), 8, w * 0.42)
        b.tube(place(0, 0, 0.5), place(0, 0, h - 0.6), 0.06, material(colour), 10)
        b.tube(place(0, 0, h - 0.6), place(0, 0, h - 0.33), 0.15, material(colour), 14, 0.21)
        b.tube(place(0, 0, h - 0.37), place(0, 0, h - 0.33), 0.19, material("#e9e4d3"), 14)
        b.tube(place(0, 0, h - 0.33), place(0, 0, h - 0.29), 0.36, material(colour), 18, 0.42)
        b.tube(place(0, 0, h - 0.29), place(0, 0, h - 0.08), 0.42, material(colour), 18, 0.14)
        b.tube(place(0, 0, h - 0.08), place(0, 0, h), 0.1, material(colour), 12, 0.07)
    return [b.finish(weld=0.0)]
