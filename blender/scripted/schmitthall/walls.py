"""The walls of Schmitt Hall: one closed body with the bays of its two fronts, stone bases round
the piers, cast stone sills and dark red boards under the wide windows. Pure: a part is (label,
[(material key, faces), ...], rods); a face is a ring of (s, u, z) that looks out."""

from facade import blocks, masonry, patchwork
from facade.patchwork import Piece, box

from . import bays

SHY = 0.02  # m: a stone base ends this short of a door's jamb
SHUT = 0.004  # m: the level joint ends this short of the notch for the inferred bays
NOTCH = 4  # sides that the notch adds to the outline


def sides(plan):
    return [blocks.side(plan["ring"], k) for k in range(len(plan["ring"]))]


def fields(plan, front):
    """The bays of a front as (the bay's numbers, its middle on the wall, its two ends there)."""
    line, long = sides(plan)[front["side"]]
    s0, way = line.at(0)[0], line.at(1)[0] - line.at(0)[0]
    middles = sorted((way * (s - s0), name) for name, s in front["bays"])
    reach = [(m - plan["bays"][n]["arch"]["half"], m + plan["bays"][n]["arch"]["half"])
             for m, n in middles]  # fmt: skip
    between = [(p[1] + q[0]) / 2 for p, q in zip(reach, reach[1:], strict=False)]
    ends = [0.0, *between, long]
    return [
        (plan["bays"][name], m, (a, b))
        for (m, name), a, b in zip(middles, ends[:-1], ends[1:], strict=True)
    ]


def jamb(b):
    """How far from a bay's middle its lowest part ends, where it stands back."""
    return b["arch"]["half"] + b.get("inset", 0.0)


def inferred(plan):
    """Where the bays that no photograph shows lie: their front, and their two ends along it."""
    f = plan["inferred"]
    front = next(x for x in plan["fronts"] if x["side"] == f["side"])
    return front, sorted(sides(plan)[f["side"]][0].reach((s, 0.0))[0] for s in f["s"])


def notched(plan):
    """The body's outline with a notch where the block of the inferred bays stands in it."""
    front, ends = inferred(plan)
    k, line = front["side"], sides(plan)[front["side"]][0]
    (a, b), d, ring = ends, plan["inferred"]["deep"], [tuple(p) for p in plan["ring"]]
    return [*ring[: k + 1], line.at(a), line.at(a, d), line.at(b, d), line.at(b), *ring[k + 1 :]]


def pieces(plan, front, a, b):
    """The pieces of the bays of a front that lie between two places along it."""
    v, long, out = plan["heights"], sides(plan)[front["side"]][1], []
    for bay, m, (a0, a1) in fields(plan, front):
        if a - 0.01 < m < b + 0.01:
            # the level joint stops short of the front's ends, and just short of the notch
            ends = (
                (0.03 if a0 == 0 else SHUT * (a0 == a)),
                (0.03 if a1 == long else SHUT * (a1 == b)),
            )
            make = bays.set_back if "inset" in bay else bays.bay
            out += bays.moved(make(v, bay, (a0 - m, a1 - m), ends), m)
    return out


def skins(plan):
    """The sides of the notched body that are more than a flat wall: {side: {what: faces}}."""
    v, out = plan["heights"], {}
    hidden, (a, b) = inferred(plan)
    for front in plan["fronts"]:
        line, long = sides(plan)[front["side"]]
        k = front["side"]
        if front is hidden:
            out[k] = patchwork.skin(line, pieces(plan, front, 0, a))
            out[k + NOTCH] = patchwork.skin(line, pieces(plan, front, b, long))
        else:
            out[k + NOTCH * (k > hidden["side"])] = patchwork.skin(
                line, pieces(plan, front, 0, long)
            )
    for flat in plan["plain"]:
        line, long = sides(plan)[flat["side"]]
        k = flat["side"] + NOTCH * (flat["side"] > hidden["side"])
        out[k] = patchwork.skin(line, jointed(v, long, flat["levels"], flat.get("door")))
    return stitched(out, notched(plan))


def stitched(skins, ring):
    """The sides with each other's points along the corners they share."""
    corners = {(round(s, 4), round(u, 4)): set() for s, u in ring}

    def key(p):
        return round(p[0], 4), round(p[1], 4)

    rings = [r for made in skins.values() for faces in made.values() for r in faces]
    for r in rings:
        for p in r:
            if key(p) in corners:
                corners[key(p)].add(p[2])

    def full(r):
        out = []
        for p, q in zip(r, [*r[1:], r[0]], strict=True):
            out.append(p)
            if key(p) == key(q) and key(p) in corners:
                lo, hi = sorted((p[2], q[2]))
                more = sorted(z for z in corners[key(p)] if lo + 1e-6 < z < hi - 1e-6)
                out += [(p[0], p[1], z) for z in (more if p[2] < q[2] else more[::-1])]
        return out

    return {
        k: {what: [full(r) for r in faces] for what, faces in made.items()}
        for k, made in skins.items()
    }


def jointed(v, long, levels, door=None, fill=None):
    """A flat wall with level joints and, with `door`, an opening for it in its lowest part, with
    the door in it or the pieces of `fill`."""
    half, out, z = v["joint"] / 2, [], v["foot"]
    if door:
        a, b = (door["at"] + e * door["half"] for e in (-1, 1))
        low, head = z + 0.1, door["z"][1]
        out += [
            Piece(box(0, long, z, low), 0.0, "wall"),
            Piece(box(a, b, low, door["z"][0]), 0.0, "cap"),
        ]
        out += [
            Piece(box(0, a, low, head), 0.0, "wall"),
            Piece(box(b, long, low, head), 0.0, "wall"),
        ]
        out += bays.moved(fill or leaves(door), door["at"])
        z = head
    for h in levels:
        out.append(Piece(box(0, long, z, h - half), 0.0, "wall"))
        out.append(Piece(box(0.03, long - 0.03, h - half, h + half), v["groove"], "wall"))
        for a in (0.0, long - 0.03):
            out.append(Piece(box(a, a + 0.03, h - half, h + half), 0.0, "wall"))
        z = h + half
    return [*out, Piece(box(0, long, z, v["top"]), 0.0, "wall")]


def leaves(d):
    """Flush steel leaves in a frame, `count` side by side."""
    h, bar, back, (z0, z1) = d["half"], d["bar"], d["back"], d["z"]
    n, gap = d["count"], 0.012
    out = [
        Piece(box(-h, -h + bar, z0, z1), back, "black"),
        Piece(box(h - bar, h, z0, z1), back, "black"),
        Piece(box(-h + bar, h - bar, z1 - bar, z1), back, "black"),
    ]
    wide = (2 * (h - bar) - (n - 1) * gap) / n
    for k in range(n):
        a = -h + bar + k * (wide + gap)
        out.append(Piece(box(a, a + wide, z0, z1 - bar), back + 0.04, "door", "black"))
        if k:
            out.append(Piece(box(a - gap, a, z0, z1 - bar), back + 0.09, "black"))
    return out


def stones(points, b):
    """The stone base along a path that has the wall on its left: the blocks and the cap."""
    (z0, z1, z2), o, w = b["z"], b["out"], b["over"]
    block = [(-0.03, z0), (o, z0), (o, z1), (-0.03, z1)]
    t = z2 - z1
    cap = [(-0.03, z1), (o + 0.004, z1), (o + 0.02, z1 + 0.3 * t), (w, z1 + 0.5 * t),
           (w, z2 - 0.02), (w - 0.02, z2), (-0.03, z2 + 0.01)]  # fmt: skip
    return blocks.strip(points, block), blocks.strip(points, cap)


def paths(plan):
    """Where the piers' bases run: from one bay's recess round the pier into the next one's, and
    from the last bay of one front round the corner to the first of another."""
    d, piers = plan["heights"]["panel"], []
    ring = [tuple(p) for p in plan["ring"]]
    jambs = {}
    for front in plan["fronts"]:
        line, _ = sides(plan)[front["side"]]
        found = [(m - jamb(b), m + jamb(b)) for b, m, _ in fields(plan, front)]
        jambs[front["side"]] = found
        for (_, a), (b, _) in zip(found, found[1:], strict=False):
            piers.append([line.at(a, d), line.at(a), line.at(b), line.at(b, d)])
    (ps, pu), (qs, qu) = plan["piers"]["rings"]
    north = [(ps[0], ring[0][1]), (ps[0], pu[0]), (ps[1], pu[0]), (ps[1], pu[1]),
             (ring[1][0], pu[1])]  # fmt: skip
    south = [(ring[0][0], qu[1]), (qs[0], qu[1]), (qs[0], qu[0]), (qs[1], qu[0]),
             (qs[1], ring[0][1])]  # fmt: skip

    def turn(one, corners, two):
        a, b = sides(plan)[one][0], sides(plan)[two][0]
        x, y = jambs[one][-1][1], jambs[two][0][0]
        piers.append([a.at(x, d), a.at(x), *corners, b.at(y), b.at(y, d)])

    turn(0, [*north, ring[2], ring[3], ring[4]], 4)
    # the door in the north wall parts that path
    whole = piers.pop()
    k = whole.index(ring[2])
    for flat in plan["plain"]:
        if flat.get("door"):
            wall, at = sides(plan)[flat["side"]][0], flat["door"]
            a, b = (wall.at(at["at"] + e * (at["half"] + SHY)) for e in (-1, 1))
            piers += [[*whole[:k], a], [b, *whole[k:]]]
    line = sides(plan)[4][0]
    a = jambs[4][-1][1]
    piers.append([line.at(a, d), line.at(a), ring[5], (ring[5][0], ring[6][1] - 0.02)])
    turn(6, [ring[7], ring[8], ring[9], *south], 0)
    return piers


def recesses(plan):
    """Where the lower base runs: in every bay from jamb to jamb on the wall that stands back."""
    d = plan["heights"]["panel"]
    for front in plan["fronts"]:
        line, _ = sides(plan)[front["side"]]
        for b, m, _ in fields(plan, front):
            h = jamb(b) - 0.02
            yield line, b, m, [line.at(m - h, d), line.at(m + h, d)]


def west_bays(plan):
    """The bays that no photograph shows, as a block of their own in the body's notch."""
    v, (front, (a, b)) = plan["heights"], inferred(plan)
    line, d = sides(plan)[front["side"]][0], plan["inferred"]["deep"]
    ring = [line.at(a), line.at(b), line.at(b, d), line.at(a, d)]
    face = {0: patchwork.skin(line, pieces(plan, front, a, b))}
    body = blocks.shell(ring, v["foot"], v["top"], stitched(face, ring))
    body["wall"] += body.pop("dark")
    return body


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    v, p = plan["heights"], plan["piers"]
    body = blocks.shell(notched(plan), v["foot"], v["top"], skins(plan))
    body["wall"] += body.pop("dark")
    half = v["joint"] / 2
    for s, u in p["rings"]:
        inner = [(a + e, b - e) for (a, b), e in ((s, v["groove"]), (u, v["groove"]))]
        for q, z in (((s, u), (v["foot"], v["level"] - half)),
                     (inner, (v["level"] - 0.1, v["level"] + 0.1)),
                     ((s, u), (v["level"] + half, p["top"]))):  # fmt: skip
            body["wall"] += blocks.box(*q, z)
    seen, west = ({"stone": [], "cap": [], "frame": []} for _ in range(2))
    front, (a, b) = inferred(plan)
    line = sides(plan)[front["side"]][0]

    def trim(path):
        """Where a base belongs: the bases that stand whole on the inferred bays are inferred."""
        spots = [line.reach(q) for q in path]
        return west if all(a < x < b and abs(d) < 1 for x, d in spots) else seen

    for path in paths(plan):
        for key, faces in zip(("stone", "cap"), stones(path, plan["base"]), strict=True):
            trim(path)[key] += faces
    for here, bay, m, path in recesses(plan):
        to = trim(path)
        for key, faces in zip(("stone", "cap"), stones(path, plan["plinth"]), strict=True):
            to[key] += faces
        h, w = bay["arch"]["half"] + 0.02, plan["board"]
        to["frame"] += masonry.block(here, (m - h, m + h), w["d"], w["z"])
        if bay["sill"]:
            h, w = bay["ribbon"]["half"] + plan["sill"]["over"], plan["sill"]
            to["cap"] += masonry.block(here, (m - h, m + h), w["d"], w["z"])
    return [
        ("", list(body.items()), []),
        ("_trim", list(seen.items()), []),
        ("_west_bays_UNVERIFIED", list(west_bays(plan).items()), []),
        ("_west_bays_trim_UNVERIFIED", list(west.items()), []),
    ]
