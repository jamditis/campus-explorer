"""What the parts of the Student Center share. Pure; faces are rings of (s, u, z) that look out, s
runs along the south front to the east and u into the building."""

from facade.mass import Mass

SOUTH, EAST, NORTH, WEST = "east", "north", "west", "south"  # the names Mass has for the sides
SIDES = (SOUTH, EAST, NORTH, WEST)


def places(ends, middle, pitch, clear):
    """The places between two ends, `clear` of both, on a grid `pitch` apart round `middle`."""
    a, b = min(ends) + clear, max(ends) - clear
    k = -int((middle - a) // pitch)
    out = []
    while middle + k * pitch <= b:
        out.append(middle + k * pitch)
        k += 1
    return out


def ribs(m, side, ends, z, g, middle, what="groove"):
    """Upright grooves across a wall of the block `m`, on a grid round `middle`."""
    half = g["wide"] / 2
    for x in places(ends, middle, g["pitch"], g["pitch"] / 4):
        m.patch(side, (x - half, x + half), z, g["deep"], what)


def mirrored(pieces, plane):
    """The same faces beyond a mirror that stands across u at `plane`."""
    return [
        (key, [[(s, 2 * plane - u, z) for s, u, z in reversed(ring)] for ring in faces])
        for key, faces in pieces
    ]


def turned(pieces, plane):
    """The same faces beyond a mirror that stands across s at `plane`."""
    return [
        (key, [[(2 * plane - s, u, z) for s, u, z in reversed(ring)] for ring in faces])
        for key, faces in pieces
    ]


def gathered(*lists):
    """Lists of (key, faces) as one with each key once."""
    out = {}
    for pieces in lists:
        for key, faces in pieces:
            out.setdefault(key, []).extend(faces)
    return list(out.items())


def panelled(s, u, z, g, middle, sides=SIDES, wall="white", top="roof", inset=0.4, roof=None,
             hidden=()):  # fmt: skip
    """A band of precast panels round a block: a level joint at `g["level"]` and upright joints on a
    grid round `middle` (s, u), but for those between the ends of a pair in `hidden`. `inset`
    and `roof` as in blocks.shell."""
    m, half = Mass(s, u, z), g["wide"] / 2
    for side in sides:
        ends, centre = (s, middle[0]) if side in (SOUTH, NORTH) else (u, middle[1])
        for h in g["level"]:
            m.patch(
                side, (ends[0] + 0.02, ends[1] - 0.02), (h - half, h + half), g["deep"], "joint"
            )
        for x in places(ends, centre, g["pitch"], 0.2):
            if any(a < x < b for a, b in hidden):
                continue
            m.patch(side, (x - half, x + half), (z[0] + 0.02, z[1] - 0.02), g["deep"], "joint")
    return list(m.faces(wall, top, inset, roof).items())


def glazed(m, side, ends, z, posts, rails, g, fill="glass"):
    """Panes in a wall of dark metal: the block's wall is the frame and every pane lies behind it.
    `posts` are places, or (place, width) for a broader one; `rails` the same for heights."""

    def cuts(lo, hi, bars):
        out = [lo]
        for v in sorted(b if isinstance(b, list | tuple) else (b, g["bar"]) for b in bars):
            if lo + v[1] < v[0] < hi - v[1]:
                out += [v[0] - v[1] / 2, v[0] + v[1] / 2]
        return [*zip(out[::2], out[1::2], strict=False), (out[-1], hi)]

    for a in cuts(min(ends), max(ends), posts):
        for h in cuts(*z, rails):
            m.patch(side, a, h, g["deep"], fill)


def bars(line, height, g, posts=True):
    """A railing over a path (s, u, z) on the floor: rods for a rail on top, one close to the floor
    and uprights between them. `g` has the pitch and the heights."""
    rods = []
    for p, q in zip(line, line[1:], strict=False):
        long = sum((b - a) ** 2 for a, b in zip(p[:2], q[:2], strict=True)) ** 0.5
        for h, r in ((height, g["rail"]), (g["low"], g["rail"] * 0.75)):
            rods.append(("iron", r, (*p[:2], p[2] + h), (*q[:2], q[2] + h)))
        n = max(1, round(long / g["pitch"])) if posts else 1
        for i in range(n + 1):
            s, u, z = (a + (b - a) * i / n for a, b in zip(p, q, strict=True))
            end = i in (0, n)
            foot = z if end else z + g["low"]
            rods.append(("iron", g["post"] if end else g["thin"], (s, u, foot), (s, u, z + height)))
    return rods
