"""A small tiled hood over a door: three slopes that run down from the wall and flatten toward the
eave, on two posts or on brackets. Pure; faces are rings of (s, u, z) that look out."""

from facade import blocks
from facade.lowroof import tube


def rows(line, n):
    """The hood's outline at each height from the wall down: [(a, o, z), ...] round three sides.
    `ends` says how far each height has gone from the crest to the eave along the wall."""
    (a0, a1), (b0, b1) = n["eave"], n["crest"]
    out = []
    for (o, z), t in zip(n["fall"], n["ends"], strict=True):
        left, right = b0 + t * (a0 - b0), b1 + t * (a1 - b1)
        out.append([(left, 0.0, z), (left, o, z), (right, o, z), (right, 0.0, z)])
    return out


def shell(line, n, sunk=0.04):
    """The hood as one closed solid whose back lies `sunk` in the wall."""

    def at(a, o, z):
        return (*line.at(a, sunk if o == 0.0 else -o), z)

    made = rows(line, n)
    low = [(a, o, z - n["edge"]) for a, o, z in made[-1]]
    tile, rest = [], []
    for k, (up, down) in enumerate(zip(made, [*made[1:], low], strict=True)):
        for i in range(3):
            ring = [at(*down[i]), at(*down[i + 1]), at(*up[i + 1]), at(*up[i])]
            flat = [p for j, p in enumerate(ring) if p != ring[j - 1]]
            (tile if k < len(made) - 1 else rest).append(flat)
    rest.append([at(*p) for p in reversed(low)])
    left, right = ([at(*r[i]) for r in (*made, low)] for i in (0, 3))
    rest.append([*left[::-1], *right])
    return {"tile": tile, "post": rest}


def posts(line, n):
    """The posts under the front corners, or brackets on the wall where the hood has none."""
    half, out = 0.05, []
    under = n["fall"][-1][1] - n["edge"] + 0.02
    if "posts" in n:
        for a in n["posts"]["at"]:
            o = n["posts"]["out"]
            corners = [(*line.at(a + x, -o + y), 0) for x, y in _square(half)]
            low, high = ([(s, u, z) for s, u, _ in corners] for z in (n["posts"]["foot"], under))
            out += tube([high, low])
        return {"post": out}
    reach = 0.75 * n["fall"][-1][0]
    ring = [(-0.03, under - 0.5), (0.05, under - 0.5), (reach, under - 0.03)]
    ring += [(reach, under), (-0.03, under)]
    for a in (n["eave"][0] + 0.3, n["eave"][1] - 0.3):
        left, right = ([(*line.at(a + x, -o), z) for o, z in ring] for x in (-0.03, 0.03))
        k = len(ring)
        out += [[left[j], right[j], right[(j + 1) % k], left[(j + 1) % k]] for j in range(k)]
        out += [left, right[::-1]]
    return {"post": out}


def _square(half):
    return (-half, -half), (half, -half), (half, half), (-half, half)


def wall_line(ring, side):
    return blocks.side(ring, side)[0]
