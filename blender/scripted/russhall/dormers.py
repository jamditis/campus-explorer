"""The fifteen dormers of Russ Hall: a box with a brown window and red shingles that grows out of
the slope, a small tiled gable roof over it with its beams, and a knob on the ridge. Pure; the
numbers are in roof.json under `dormers`.
"""

from facade import blocks, lowroof, patchwork
from facade.carved import Side
from facade.masonry import block
from facade.patchwork import Piece, around, box
from facade.plates import bar

from .slopes import clay, slab, tile_ends

BOARD = 0.1  # m: the roof's thickness


def _window(w):
    """The outline of a dormer's window and its pieces: a casing that stands out a little and the
    lights in it."""
    half, (z0, z1), n, bar_ = w["wide"] / 2, w["z"], w["lights"], 0.075
    outer = box(-half, half, z0, z1)
    wide = (2 * half - (n + 1) * bar_) / n
    lefts = [-half + bar_ + k * (wide + bar_) for k in range(n)]
    lights = [box(a, a + wide, z0 + bar_, z1 - bar_) for a in lefts]
    pieces = [Piece(p, -0.035, "frame") for p in around(outer, lights)]
    for a in lefts:
        pane = box(a + 0.045, a + wide - 0.045, z0 + bar_ + 0.045, z1 - bar_ - 0.045)
        light = box(a, a + wide, z0 + bar_, z1 - bar_)
        pieces += [Piece(p, 0.02, "frame") for p in around(light, [pane])]
        pieces.append(Piece(pane, 0.04, "glass"))
    return outer, pieces


def one(d, side, at, slope, edge):
    """A dormer with the numbers `d` on the wall line of its front, round the place `at` along it,
    on a roof that rises by `slope` from the height `edge` at its front."""
    line, c = side.line, side.sign * at
    rise, half, body = d["slope"], d["half"], d["body"] / 2
    ridge, over = d["ridge"], d["overhang"]
    deep = (ridge - edge) / slope  # where the ridge runs into the roof

    def place(a, x, z):
        return (*line.at(c + a, x), z)

    def top(a):
        return ridge - BOARD + 0.03 - rise * abs(a)

    # the box, closed under the roof's board and inside the slope
    gable = [(-body, edge - 0.2), (body, edge - 0.2), (body, top(body)), (0, top(0)),
             (-body, top(body))]  # fmt: skip
    hole, window = _window(d["window"])
    pieces = [Piece(p, 0.0, "shingle") for p in around(gable, [hole])] + window
    moved = [Piece([(c + a, z) for a, z in p.ring], p.d, p.what) for p in pieces]
    made = patchwork.skin(line, moved, deep - 0.3, "shingle")
    out = [(key, faces) for key, faces in made.items()]
    eave = ridge - rise * half
    tops = [
        [place(0, -over, ridge), place(half, -over, eave), place(half, deep, eave),
         place(0, deep, ridge)],
        [place(-half, -over, eave), place(0, -over, ridge), place(0, deep, ridge),
         place(-half, deep, eave)],
    ]  # fmt: skip
    under, edges = slab(tops, BOARD)
    out += [("tile", tops), ("shingle", [*under, *edges])]
    # tile ends at both eaves as far as they stand free, caps on the ridge and along the front
    free = (eave - edge) / slope
    ends, caps, t = [], [], d["tile"]
    for way in (1, -1):
        p, q = line.at(c + way * half, -over), line.at(c + way * half, free)
        run = blocks.side([p, q] if way > 0 else [q, p], 0)[0]
        ends += tile_ends(run, 0.0, free + over, eave, rise, t)
    cap = d["cap"]
    caps += lowroof.ridge([place(0, -over + 0.02, ridge), place(0, deep, ridge)],
                          cap["length"], cap["radius"], cap["high"], parts=3)  # fmt: skip
    for way in (1, -1):
        rake = [place(way * (half - 0.02), -over + 0.05, eave + 0.012),
                place(way * 0.05, -over + 0.05, ridge - 0.02)]  # fmt: skip
        caps += lowroof.ridge(rake, cap["length"], 0.075, 0.055, parts=3)
    out += clay(ends) + clay(caps, "tile")
    k, r = line.at(c, 0.08 - over), d["knob"]
    shape = [(r, ridge - 0.06), (r, ridge + 0.1), (0.7 * r, ridge + 0.17)]
    skin, lids = blocks.turned(k, shape, 10)
    out += [("round tile", skin), ("tile", lids)]
    # the beams that carry the overhang, the sill of copper and the flashings beside the box
    wood = []
    for a, size in ((0, 0.12), (body - 0.08, 0.09), (0.08 - body, 0.09)):
        z = ridge - BOARD - rise * (abs(a) + size / 2) + 0.02
        wood += block(
            line, (c + a - size / 2, c + a + size / 2), (0.07 - over, 0.05), (z - size, z)
        )
    out.append(("shingle", wood))
    foot = d["window"]["z"][0]
    copper = block(
        line, (c - body - 0.05, c + body + 0.05), (-0.07, 0.03), (edge - 0.05, foot - 0.01)
    )
    pale = []
    for way in (1, -1):
        low, high = (place(way * (body + 0.01), x, edge + slope * x + 0.05) for x in (0.0, free))
        copper += bar([low, high], 0.05, 0.1)
        # the narrow grey sheet where the little roof runs into the slope
        e = half - 0.02
        up, down = place(way * 0.05, deep, ridge + 0.005), place(way * e, free, eave + 0.02)
        pale += bar([up, down], 0.12, 0.05)
    return [*out, ("gutter", copper), ("flashing", pale)]


def made(r):
    """All fifteen: {material: faces} as a list."""
    d, w, c, out = r["dormers"], r["wings"], r["centre"], []
    kind = {k: v for k, v in d.items() if not isinstance(v, dict) or k in ("window", "tile", "cap")}
    small = {**kind, **{k: v for k, v in d["north_small"].items() if k not in ("s", "front")}}
    z, (u0, u1) = w["at"], w["west"]["u"]
    rows = [
        (kind, d["north_hips"], "s", 180, w["slope"], lambda f: u1 - f),
        (kind, d["south_hips"], "s", 0, w["slope"], lambda f: f - u0),
        (kind, d["west"], "u", 270, w["slope"], lambda f: f - w["west"]["s"][0]),
        (kind, d["east"], "u", 90, w["slope"], lambda f: w["east"]["s"][1] - f),
        (kind, d["south"], "s", 0, c["slope"], lambda f: f - c["u"][0]),
        (small, d["north_small"], "s", 180, c["slope"], lambda f: c["u"][1] - f),
    ]
    for size, row, along, heading, slope, inside in rows:
        edge = z + slope * inside(row["front"])
        for at in row[along]:
            out += one(size, Side(row["front"], heading), at, slope, edge)
    return out
