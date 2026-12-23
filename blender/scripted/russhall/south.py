"""The low flat-roofed parts on Russ Hall's south side: a bay in front of each wing, the east one
with blank arches and a pierced parapet, and the ledge along the centre's foot with the cellar's
windows in it.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out. The numbers are in south.json.
"""

from facade import blocks, relief
from facade.masonry import block
from facade.patchwork import Piece, arched
from facade.relief import Patch

from . import sashes

LAP = 0.1  # m: how far each part runs into the wall behind it


def _blank_arch(c, r, foot):
    """A round-headed recess with nothing in it."""
    half = r["wide"] / 2
    whole = arched(c - half, c + half, foot, r["crown"], sashes.PARTS)
    return [Piece(whole, r["deep"], "wall")], whole


def _skin(line, long, z, arches, patches, corners=(True, True)):
    """A wall's skin with round arches among its patches."""
    holes = [sashes.cut(outline) for _, outline in arches]
    made = relief.skin(line, (0.0, long), z, [*patches, *holes], corners)
    for hole, (pieces, outline) in zip(holes, arches, strict=True):
        made = sashes.fill(line, made, hole, pieces, outline)
    return made


def _ring(b):
    (s0, s1), (u0, u1) = b["s"], (b["u"][0], b["u"][1] + LAP)
    return [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]


def _faces(body):
    return [("roofing" if key == "dark" else key, faces) for key, faces in body.items()]


def _south_skin(b, r, wall_top):
    """The front of a low bay: three blank arches on a ledge."""
    line, long = blocks.side(_ring(b), 0)
    arches = [_blank_arch(s - b["s"][0], r, r["foot"]) for s in r["at"]]
    return line, long, _skin(line, long, (b["foot"], wall_top), arches, [])


def west_bay(p):
    """The bay in front of the west wing, whose solid rim stands well over its roof."""
    b, r = p["west_bay"], p["west_bay"]["recesses"]
    line, long, south = _south_skin(b, r, b["rim"])
    wide = b["rim_wide"]
    body = blocks.shell(
        _ring(b), b["foot"], b["rim"], {0: south}, [wide, wide, 0.0, wide], b["roof"]
    )
    return [*_faces(body), *_trim(b, line, long, b["ledge"])]


def _trim(b, line, long, ledge):
    """The ledge under the arches and the cap round the rim."""
    (z0, z1), e = ledge, 0.05
    ring = _ring(b)
    band = [(-0.05, z0), (e, z0 + 0.03), (e, z1 - 0.04), (0.0, z1), (-0.05, z1)]
    u = b["u"][1] + LAP / 2
    path = [(ring[3][0], u), ring[0], ring[1], (ring[2][0], u)]
    top, w = b["rim"], b["rim_wide"]
    cap = [(-w - 0.03, top - 0.02), (0.04, top - 0.02), (0.04, top + 0.05), (-w - 0.03, top + 0.07)]
    return [
        ("wall", blocks.strip([line.at(-e, 0.0), line.at(long + e, 0.0)], band)),
        ("flashing", blocks.strip(path, cap)),
    ]


def east_bay(p):
    """The bay in front of the east wing: its parapet is a row of little posts under a rail."""
    b, r = p["east_bay"], p["east_bay"]["recesses"]
    (z0, z1), wide, ring = b["rim_openings"], b["rim_wide"], _ring(b)
    line, long, south = _south_skin(b, r, z0)
    skins = {0: south}
    west, reach = blocks.side(ring, 3)
    w = b["west_window"]
    a = b["u"][1] + LAP - w["u"]
    patches = sashes.sash((a - w["wide"] / 2, a + w["wide"] / 2), w["z"], p["sash"])
    skins[3] = relief.skin(west, (0.0, reach), (b["foot"], z0), patches, (False, True))
    east, reach = blocks.side(ring, 1)
    d = b["east_door"]
    a, z = d["u"] - b["u"][0], (d["foot"], d["foot"] + 2.1)
    half = d["wide"] / 2
    leaf = [
        Patch(a - half, a + half, *z, 0.08, "frame"),
        Patch(a - half + 0.08, a + half - 0.08, z[0], z[1] - 0.08, 0.12, "panel"),
    ]
    skins[1] = relief.skin(east, (0.0, reach), (b["foot"], z0), leaf, (True, False))
    body = blocks.shell(ring, b["foot"], z0, skins, [wide, wide, 0.0, wide], b["roof"])
    out = [*_faces(body), *_trim(b, line, long, b["ledge"])]
    path = [ring[3], ring[0], ring[1], ring[2]]
    rail = [(-wide, z1), (0.0, z1), (0.0, b["rim"]), (-wide, b["rim"])]
    white = blocks.strip(path, rail)
    for k in (3, 0, 1):
        side, long = blocks.side(ring, k)
        n = max(1, round(long / b["post_pitch"]))
        first, last = {3: (1, n), 0: (0, n + 1), 1: (0, n)}[k]
        for i in range(first, last):
            half = b["post"] / 2
            c = min(max(i * long / n, half + 0.02), long - half - 0.02)
            if k == 0 or 0 < i < n or (k == 3 and i == 0) or (k == 1 and i == n):
                white += block(
                    side, (c - half, c + half), (0.02, wide - 0.02), (z0 - 0.02, z1 + 0.02)
                )
    return [*out, ("wall", white)]


def ledge(p):
    """The ledge along the centre: its top falls away from the wall, and the cellar's windows are in
    its front."""
    b, w = p["basement_ledge"], p["basement_ledge"]["windows"]
    (s0, s1), back = b["s"], p["centre_wall"] + LAP
    ring = [(s0 - LAP, b["front"]), (s1 + LAP, b["front"]), (s1 + LAP, back), (s0 - LAP, back)]
    line, long = blocks.side(ring, 0)
    patches = []
    for c in w["at"]:
        a, half = c - ring[0][0], w["wide"] / 2
        patches += [
            Patch(a - half, a + half, *w["z"], 0.1, "frame"),
            Patch(a - half + 0.05, a - 0.03, w["z"][0] + 0.05, w["z"][1] - 0.05, 0.13, "glass"),
            Patch(a + 0.03, a + half - 0.05, w["z"][0] + 0.05, w["z"][1] - 0.05, 0.13, "glass"),
        ]
    low = b["top"] - b["fall"]
    skin = relief.skin(line, (0.0, long), (b["foot"], low), patches)
    body = blocks.shell(ring, b["foot"], low, {0: skin})
    # the falling top is a wedge of its own that sinks a little into the body under it
    front, rear = ring[0][1], ring[2][1]
    side = [
        (front + 0.016, low - 0.05),
        (rear, low - 0.05),
        (rear, b["top"]),
        (front + 0.016, low + 0.01),
    ]
    near, far = ([(s, u, z) for u, z in side] for s in (ring[0][0] + 0.01, ring[1][0] - 0.01))
    wedge = [far, near[::-1]]
    wedge += [[near[i], near[(i + 1) % 4], far[(i + 1) % 4], far[i]] for i in range(4)]
    return [*_faces(body), ("wall", wedge)]


def parts(p):
    return [
        ("_west_bay_UNVERIFIED", west_bay(p), []),
        ("_east_bay_UNVERIFIED", east_bay(p), []),
        ("_ledge", ledge(p), []),
    ]
