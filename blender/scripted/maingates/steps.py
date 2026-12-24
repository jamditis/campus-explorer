"""The steps of the west pavilion: four treads along its front that turn round its south-east corner
and run out in the rising pavement, and the rail at their west end. Pure."""

from facade import lowroof, masonry


def treads(n):
    """The treads as solids side by side, each from its own height down: every one an L round the
    one above it, or a straight strip where it ends against the pavement."""
    faces, front, west = [], n["front"], n["west"]
    inner = (front + n["edge"][0], n["east"][0] - n["edge"][1])
    for i, east in enumerate(n["east"]):
        u = front - i * n["tread"]
        ring = [(west, u), (east, u)]
        if n["north"][i] is None:
            ring += [(east, inner[0]), (west, inner[0])]
        else:
            ring += [
                (east, n["north"][i]),
                (inner[1], n["north"][i]),
                (inner[1], inner[0]),
                (west, inner[0]),
            ]
        faces += masonry.prism(ring, n["foot"], n["top"] - i * n["riser"])
        inner = (u, east)
    return faces


def rail(n):
    """The bent tube with a loop at either end and its posts: (round, ends)."""
    s, skin, ends = n["s"], [], []
    path = lowroof.rounded([(s, u, z) for u, z in n["path"]], n["bend"])
    for points in (path, *([(s, u, z0), (s, u, z1)] for u, z0, z1 in n["posts"])):
        a, b = lowroof.pipe(points, n["radius"], 8)
        skin, ends = skin + a, ends + b
    return skin, ends


def parts(plan):
    skin, ends = rail(plan["rail"])
    return [
        ("west_pavilion_steps", [("step", treads(plan["steps"]))], []),
        ("west_pavilion_rail", [("round black", skin), ("black", ends)], []),
    ]
