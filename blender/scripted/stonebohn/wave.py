"""The wavy benches in Stone Hall's court: sheets of cast concrete with two humps to lean on, each
2 m square, one alone or two joined in a row. Pure: vertices and faces only (tested).

Outline and place are read off the 2020 ortho, the height of the humps off the LiDAR of 2017, the
swing of the sheet off a photograph of May 2020. Its exact waves are a likeness (UNVERIFIED)."""

import math

THICK = 0.085  # metres, the edge of the sheet in the photograph
# across, along, height, spread: a back to lean on at the far edge, a broad hump on the line two
# sheets share, a low lift of the near edge and a corner that curls up
HUMPS = (
    (0.2, 0.14, 0.56, 0.16),
    (1.0, 0.48, 0.52, 0.18),
    (0.6, 0.97, 0.15, 0.15),
    (0.0, 0.95, 0.12, 0.1),
)
LOW = 0.02  # the lowest point of the underside over the ground


def height(a, b):
    """Top of one sheet over its foot at (a, b), both 0 to 1 across it."""
    z = 0.13 + 0.05 * math.cos(2 * math.pi * (a - 0.26))
    for x, y, h, s in HUMPS:
        z += h * math.exp(-((a - x) ** 2 + (b - y) ** 2) / (2 * s * s))
    return max(z, THICK + LOW)


CELLS = 18  # across one sheet


def rim(plan):
    """How many of the faces, the last ones, are the edge of the sheet."""
    return 2 * CELLS * (plan.get("row", 1) + 1)


def sheet(plan, cells=CELLS):
    """(vertices, faces) of a bench: `at` its middle, `angle` its long side, `foot` the ground,
    `width` of one sheet and `row` of them side by side. Every second sheet is the first turned
    round, so two sheets have one height along the line they share."""
    n, w, turn = plan.get("row", 1), plan["width"], math.radians(plan["angle"])
    cos, sin = math.cos(turn), math.sin(turn)
    nu, nv, verts = n * cells, cells, []

    def level(i, j):
        k = min(i // cells, n - 1)
        a = i / cells - k
        return height(a if k % 2 == 0 else 1 - a, j / cells)

    for drop in (0.0, THICK):
        for i in range(nu + 1):
            for j in range(nv + 1):
                u, v = (i / cells - n / 2) * w, (j / cells - 0.5) * w
                verts.append(
                    (
                        plan["at"][0] + u * cos - v * sin,
                        plan["at"][1] + u * sin + v * cos,
                        plan["foot"] + level(i, j) - drop,
                    )
                )
    row, half = nv + 1, (nu + 1) * (nv + 1)
    top = [
        (i * row + j, (i + 1) * row + j, (i + 1) * row + j + 1, i * row + j + 1)
        for i in range(nu)
        for j in range(nv)
    ]
    faces = top + [tuple(half + k for k in f[::-1]) for f in top]
    rim = [i * row for i in range(nu)] + [nu * row + j for j in range(nv)]
    rim += [i * row + nv for i in range(nu, 0, -1)] + list(range(nv, 0, -1))
    for p, q in zip(rim, rim[1:] + rim[:1], strict=True):
        faces.append((p, half + p, half + q, q))
    return verts, faces
