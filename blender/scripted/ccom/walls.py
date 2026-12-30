"""What the College's white walls to the south and the east have in common: a face with its openings
and raised lintels, string course, bands of cast stone, tall windows and downspouts. Pure.

A hole is {"at": middle, "half", "foot", "head"} and, for its window, "mullions" (from the middle)
and "transoms" (heights)."""

from facade.lowroof import square_pipe
from facade.masonry import block
from facade.patchwork import Piece, around, box, skin

from . import glazing


def between(ends, holes):
    """The stretches of `ends` that the `holes` (a0, a1) leave free."""
    cuts = [ends[0], *(v for h in sorted(holes) for v in h), ends[1]]
    return [p for p in zip(cuts[::2], cuts[1::2], strict=True) if p[1] > p[0]]


def sides(o):
    return o["at"] - o["half"], o["at"] + o["half"]


def face(line, a, z, thick, holes, lintel, doors=()):
    """The wall between two values of `a` and of `z`, with a plain raised lintel over each window;
    `doors` are bare openings (a0, a1, z0, z1)."""
    over, high, pieces, taken = lintel["over"], lintel["high"], [], []
    for o in holes:
        a0, a1 = sides(o)
        z0, z1 = o["foot"], o["head"]
        if o.get("bare"):
            taken.append(box(a0, a1, z0, z1))
            continue
        b0, b1, top = a0 - over, a1 + over, z1 + high
        ring = [(b0, z1), (a0, z1), (a1, z1), (b1, z1), (b1, top), (b0, top)]
        pieces.append(Piece(ring, -lintel["out"], "wall"))
        taken.append(
            [(a0, z0), (a1, z0), (a1, z1), (b1, z1), (b1, top), (b0, top), (b0, z1), (a0, z1)]
        )
    taken += [box(*d) for d in doors]
    pieces += [Piece(r, 0.0, "wall") for r in around(box(*a, *z), taken)]
    return list(skin(line, pieces, thick).items())


def sashes(line, holes, n):
    """The windows' frames and panes; `grid` parts each light by thin bars, in columns and rows."""
    out, f = [], n["frame"]
    for o in holes:
        hole = {k: o[k] for k in ("at", "half", "head", "foot")}
        frame, mullions = dict(f, foot=o["foot"]), o.get("mullions", [])
        rows = [z for z in o.get("transoms", ()) if z > o["foot"] + 0.2]
        out += glazing.sash(line, hole, frame, mullions, rows, n["fin"])
        if "grid" not in o:
            continue
        (cols, high), half, thin = o["grid"], n["thin"] / 2, []
        d = f["pane"] - 0.02, f["pane"] - 0.002
        z0, z1 = o["foot"] + f["edge"], o["head"] - f["edge"]
        posts = [o["at"] + m for m in mullions]
        starts = [sides(o)[0] + f["edge"], *(p + f["bar"] / 2 for p in posts)]
        ends = [*(p - f["bar"] / 2 for p in posts), sides(o)[1] - f["edge"]]
        for a0, a1 in zip(starts, ends, strict=True):
            ups = [z0, *(z0 + (z1 - z0) * i / high for i in range(1, high)), z1]
            for z in ups[1:-1]:
                thin += block(line, (a0, a1), d, (z - half, z + half))
            for b in (a0 + (a1 - a0) * i / cols for i in range(1, cols)):
                for low, top in zip(ups, ups[1:], strict=False):
                    thin += block(line, (b - half, b + half), d, (low + half, top - half))
        out.append(("frame", thin))
    return out


def spouts(line, n, plinth):
    """The dark red downspouts: a neck back from the gutter, straight down, a step out over the
    band of cast stone and on to the ground."""
    faces, over = [], plinth["z"]
    near, step = n["off"] + n["wide"] / 2, plinth["out"] + n["off"] + n["wide"] / 2
    out, z = n["gutter"]
    for a, foot in n["at"]:
        ways = [(out, z), (out, z - 0.12), (near, n["bend"]), (near, over[1] + 0.1)]
        ways += [(step, over[1] - 0.02), (step, foot)]
        faces += square_pipe([(*line.at(a, -o), h) for o, h in ways], n["wide"], (0.0, 1.0))
        for h in (145.0, 142.2, 139.6):  # the straps that hold it
            faces += block(line, (a - 0.075, a + 0.075), (-near - 0.02, 0.02), (h, h + 0.04))
    return [("spout", faces)]
