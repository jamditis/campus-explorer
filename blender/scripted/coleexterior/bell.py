"""The brass bell in the belfry of the south gable, and the timber frame it hangs in. Pure: faces
are rings of (s, u, z) that look out."""

from facade import blocks, masonry


def _beam(line, a, p, q, wide):
    """A timber between two values of `a` whose middle runs from p to q, two points of (d, z)."""
    (d0, z0), (d1, z1) = p, q
    n = ((d1 - d0) ** 2 + (z1 - z0) ** 2) ** 0.5
    x, y = wide / 2 * (z1 - z0) / n, wide / 2 * (d0 - d1) / n
    ring = [(d0 - x, z0 - y), (d0 + x, z0 + y), (d1 + x, z1 + y), (d1 - x, z1 - y)]
    left, right = ([(*line.at(v, d), z) for d, z in ring] for v in a)
    sides = [[left[i], left[(i + 1) % 4], right[(i + 1) % 4], right[i]] for i in range(4)]
    return [left[::-1], right, *sides]


def parts(line, b):
    """[(material key, faces), ...] and the rods."""
    deep, (z0, z1), wide = b["deep"], b["beam"], b["timber"]
    beam = masonry.block(
        line, (-b["half"], b["half"]), (deep - wide / 2, deep + wide / 2), (z0, z1)
    )
    yoke = masonry.block(
        line, b["yoke"]["a"], (deep - 0.045, deep + 0.045), (z1 - 0.01, b["yoke"]["z"])
    )
    legs = []
    for s in (-1, 1):
        a = sorted((s * (b["half"] + 0.01), s * (b["half"] - wide)))
        for foot in b["feet"]:
            legs += _beam(line, a, (foot, b["foot"]), (deep, z0 + 0.02), wide)
    at = line.at(b["at"], deep)
    skin, (mouth, crown) = blocks.turned(at, b["profile"], 18)
    drop, ends = blocks.turned(at, b["clapper"], 10)
    rail = b["rail"]
    rods = [
        (
            "iron",
            0.014,
            (*line.at(rail["a"][0], deep), rail["z"]),
            (*line.at(rail["a"][1], deep), rail["z"]),
        ),
        *(
            (
                "iron",
                0.02,
                (*line.at(b["at"] + x, deep), b["profile"][-1][1] - 0.03),
                (*line.at(b["at"] + 1.6 * x, deep), z0 + 0.02),
            )
            for x in (-0.05, 0.05)
        ),
    ]
    return [
        ("timber", [*beam, *yoke, *legs]),
        ("round brass", skin),
        ("brass", [crown]),
        ("iron", [mouth]),
        ("round iron", drop),
        ("iron", ends),
    ], rods
