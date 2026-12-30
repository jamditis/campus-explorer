"""What the old houses round the Town Green share: colours, rows of cased windows, corner boards,
steps and chimneys. Places are in a quad.Frame (e along the front, n into the house)."""

from houseparts import cased, pierced, shutters
from looks import material

WHITE = ("wood", "trim_f0eee6", "#f0eee6")
GLASS = ("glass", "window", "#2b3640")
BLACK = ("wood", "trim_24272b", "#24272b")
SLAT = ("wood", "trim_363a3f", "#363a3f")
FLAT = ("roof", "roof_7b7b78", "#7b7b78")
STEP = material("brick", "#86594a")
BRICK = material("brick", "#6f4638")
STONE = ("stone", "wall_stone_8b7a6e", "#8b7a6e")
IRON = ("metal", "trim_1c1d1f", "#1c1d1f")


def boards(w, foot, top, mat="case"):
    for a, b in ((-0.03, 0.17), (w.len - 0.17, w.len + 0.03)):
        w.flat(a, b, foot, top, mat, 0.03)


def rows(w, cuts, floors, mats="case", shut=False, panes=(3, 4)):
    """Walls between the heights `cuts`, each with its windows (middle, half, foot, head)."""
    for (z0, z1), holes in zip(zip(cuts, cuts[1:], strict=False), floors, strict=True):
        cut = [(s - h, s + h, a, b) for s, h, a, b in holes]
        pierced(w, z0, z1, cut)
        for h in cut:
            cased(w, h, panes, wide=0.1)
            if shut:
                shutters(w, h, 0.42, 0.1)


def steps(f, mid, half, out, deck, ground, count, tread=0.3, mat=STEP):
    """Steps down from a deck at n = -out; returns their foot."""
    foot = -out - count * tread
    low = ground(*f.at(mid, foot))
    for k in range(1, count):
        z = deck - (deck - low) * k / count
        n = -out - k * tread
        f.solid(mid - half, mid + half, n, n + tread + 0.01, low - 0.4, z, mat)
    return foot, low


def chimney(f, e, n, z0, z1, half=(0.45, 0.35), mat=BRICK):
    f.solid(e - half[0], e + half[0], n - half[1], n + half[1], z0, z1 - 0.25, mat)
    f.solid(e - half[0] - 0.08, e + half[0] + 0.08, n - half[1] - 0.08, n + half[1] + 0.08,
            z1 - 0.25, z1, mat, True)  # fmt: skip
