"""The main entrance: a deep round arch with a jointed stone surround, and at its back the red-brown
screen with two leaves between sidelights, transom lights, four panels with the building's name and
a fanlight. Pure; heights are z, places on the screen are measured from the arch's middle."""

import math
from itertools import pairwise

from facade import blocks, masonry, surround, words
from facade.panes import prism
from facade.patchwork import Piece, arc, box

from . import letters
from .design import DESIGN


def middle(body, n):
    return body.a(n["front"], n["at"])[0]


def arch(body, n):
    return {**n["arch"], "at": middle(body, n)}


def open_in(body, n):
    """The opening as an inlay of the front: surround, reveal and the dark of the glass behind."""
    a = arch(body, n)
    at, foot, low, inner = a["at"], a["foot"], n["low"], n["orders"][-1][1]
    pieces = []
    for p in surround.steps(a, n["orders"], n["out"]):
        what = "pale" if p.what == "stone" else p.what
        pieces.append(Piece(p.ring, p.d, what, "joint" if p.d == inner else "pale"))
    for x0, x1 in ((at - a["outer"], at - a["hole"]), (at + a["hole"], at + a["outer"])):
        pieces.append(Piece(box(x0, x1, low, foot), 0.0, "pale"))
    pieces.append(Piece(surround.hoop(a, a["hole"], low), n["deep"], "glass"))
    outline = surround.hoop(a, a["outer"], low)
    body.inlay(n["front"], pieces, outline)


def lining(body, n):
    """The stones of the reveal, with open joints between them where the surround has its own."""
    a, line, faces = arch(body, n), body.line(n["front"]), []
    v, half = n["lining"], a["joints"]["wide"] / 2
    r, out, d = v["r"], a["hole"] + 0.02, v["d"]
    levels = [a["foot"], *a["joints"]["z"], a["spring"]]
    for z0, z1 in pairwise(levels):
        z0, z1 = z0 + half, z1 - half
        for x0, x1 in ((a["at"] - out, a["at"] - r), (a["at"] + r, a["at"] + out)):
            faces += masonry.block(line, (x0, x1), d, (z0, z1))
    centre, lean = (a["at"], a["spring"]), math.degrees(half / r)
    for t0, t1 in pairwise([0.0, *a["joints"]["turn"], 180.0]):
        t0, t1 = t0 + lean, t1 - lean
        ring = arc(centre, out, t0, t1, v["pieces"]) + arc(centre, r, t1, t0, v["pieces"])
        faces += prism(line, ring, d)
    return faces


def grid(line, at, ups, levels, d, z):
    """Upright bars from z[0] to z[1], each given by its two sides, and level ones between them."""
    out = [masonry.block(line, (at + a, at + b), d, z) for a, b in ups]
    for (_, a), (b, _) in pairwise(ups):
        out += [masonry.block(line, (at + a, at + b), d, h) for h in levels]
    return out


def flat(blocks_):
    return [f for b in blocks_ for f in b]


def screen(body, n):
    """The screen's bars, panels and leaves before the glass."""
    v, line, at = n["screen"], body.line(n["front"]), middle(body, n)
    d, frame = n["deep"], []
    front = d - v["frame"]
    for part in (v["upper"], v["lower"]):
        ups, rails = part["posts"], part.get("rails", [])
        frame += flat(grid(line, at, ups, rails, (front, d + 0.03), part["z"]))
    # the round head follows the arch
    a, k = arch(body, n), v["ring"]
    rail = [(x, z) for x, z in surround.hoop(a, a["hole"] + 0.01) if z >= a["spring"] - 1e-6]
    inner = [(x, z) for x, z in surround.hoop(a, a["hole"] - k) if z >= a["spring"] - 1e-6]
    for p, q, r, s in zip(rail, rail[1:], inner[1:], inner, strict=False):
        frame += prism(line, [s, p, q, r], (front - 0.02, d + 0.03))
    panels = [
        masonry.block(line, (at + a0, at + a1), (front + 0.015, d + 0.02), v["solid"])
        for a0, a1 in v["fields"]
    ]
    beads = []
    for a0, a1 in v["fields"]:
        mid, half = at + (a0 + a1) / 2, v["bead"] / 2
        for part in v["glazed"]:
            for h in part["bars"]:
                beads.append(masonry.block(line, (at + a0, at + a1), (d - 0.03, d + 0.02),
                                           (h - half, h + half)))  # fmt: skip
            beads.append(
                masonry.block(line, (mid - half, mid + half), (d - 0.045, d + 0.02), part["z"])
            )
    return [("frame", frame), ("door", [*flat(panels), *flat(leaves(line, at, v, d))]),
            ("frame", flat(beads))]  # fmt: skip


def leaves(line, at, v, d):
    """The two leaves and the sidelights: stiles and rails round their panes."""
    out = []
    for leaf in v["leaves"]:
        out += grid(line, at, leaf["stiles"], leaf["rails"], (d - v["leaf"], d + 0.02), leaf["z"])
    return out


def pulls(body, n):
    v, line, at = n["screen"]["pull"], body.line(n["front"]), middle(body, n)
    d, rods = n["deep"] - v["out"], []
    for a in v["at"]:
        rods.append(
            ("steel", v["r"], (*line.at(at + a, d), v["z"][0]), (*line.at(at + a, d), v["z"][1]))
        )
        for z in v["feet"]:
            rods.append(("steel", 0.6 * v["r"], (*line.at(at + a, d), z),
                         (*line.at(at + a, n["deep"] - 0.05), z)))  # fmt: skip
    return rods


def name(body, n):
    """The building's name in raised capitals on the panels."""
    line, at, out = body.line(n["front"]), middle(body, n), []
    face = n["deep"] - n["screen"]["frame"]
    for text in n["name"]:
        for part, (a0, a1) in text["words"]:
            a, off = (at + a0, at + a1), (-face - 0.03, 0.03 - face)
            out += words.word(letters.SHAPES, line, a, text["z"], off, part, 0.12)
    return out


def jambs(body, n):
    """The base's stones at the foot of the arch: they run round the jambs into the reveal."""
    line, a, out = body.line(n["front"]), arch(body, n), {}
    d, back = -n["face"], n["deep"] - n["screen"]["frame"]
    left = [(a["at"] - a["outer"] - 0.015, d)]
    left += [(a["at"] - a["hole"], d), (a["at"] - a["hole"], back)]
    right = [(2 * a["at"] - x, y) for x, y in reversed(left)]
    for path in (left, right):
        points = [line.at(*p) for p in path]
        for key, what in (("base", "base"), ("cap", "stone"), ("rim", "pale")):
            faces = blocks.strip(points, [(max(o, -0.04), z) for o, z in DESIGN[key]])
            out.setdefault(what, []).extend(faces)
    return out


def lamp(body, n):
    """The round lamp under the crown of the reveal."""
    line, v = body.line(n["front"]), n["lamp"]
    top = n["arch"]["spring"] + n["arch"]["hole"]
    at = line.at(middle(body, n), v["d"])
    r = v["r"]
    skin, lids = blocks.turned(at, [(r, top - 0.06), (r, top + 0.03)], 16)
    dome = [
        (0.35 * r, top - 0.2),
        (0.7 * r, top - 0.17),
        (0.93 * r, top - 0.11),
        (0.97 * r, top - 0.05),
    ]
    glass, ends = blocks.turned(at, dome, 16)
    return [("round iron", skin), ("iron", lids), ("round dome", glass), ("dome", ends)]


def floor(body, n):
    line, a = body.line(n["front"]), arch(body, n)
    a0, a1 = a["at"] - a["hole"] - 0.02, a["at"] + a["hole"] + 0.02
    return masonry.block(line, (a0, a1), (0.02, n["deep"] + 0.05), (n["low"] - 0.3, n["floor"]))


def parts(body, n):
    return [
        ("_entrance_jambs", list(jambs(body, n).items()), []),
        ("_entrance_lining", [("pale", lining(body, n))], []),
        ("_entrance_screen", screen(body, n), pulls(body, n)),
        ("_entrance_name", [("letter", name(body, n))], []),
        ("_entrance_lamp", lamp(body, n), []),
        ("_entrance_floor", [("floor", floor(body, n))], []),
    ]
