"""What the tower's and the halls' tiled roofs share: the slopes on their board with round tiles
along the eaves, the hips and the ridge, over the eave of facade/cuteave.py. Pure."""

from facade import blocks, lowroof
from russhall import slopes


def laid(tops, thick):
    """The slopes and the board under them."""
    under, edges = slopes.slab(tops, thick)
    return [("tile", tops), ("shade", [*under, *edges])]


def eave_tiles(eaves, fall, t):
    """The round ends of the lowest tiles. An eave is (p, q, hips): from left to right as seen from
    outside, both with their height, and whether a hip begins at each end."""
    ends = []
    for p, q, hips in eaves:
        line, long = blocks.side([p[:2], q[:2]], 0)
        ends += slopes.tile_ends(line, 0, long, p[2], fall, t, hips=hips)
    return slopes.clay(ends)


def caps(lines, t):
    """Round tiles along hips, ridges and verges: `lines` are (low end, high end)."""
    c, out = t["cap"], []
    for p, q in lines:
        out += lowroof.ridge([p, q], c["length"], c["radius"], c["high"], rise=0.0)
    return slopes.clay(out, "tile")


def merged(*pieces):
    """Pieces with the faces of one material gathered: [(key, faces)]."""
    out = {}
    for group in pieces:
        for key, faces in group.items() if isinstance(group, dict) else group:
            out.setdefault(key, []).extend(faces)
    return [(key, faces) for key, faces in out.items() if faces]
