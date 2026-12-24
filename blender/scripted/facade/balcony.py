"""Balcony guards of flat bars whose panels are filled with slats at 45 degrees, leaning to and fro
from panel to panel. Pure; faces are rings of (s, u, z) that look out."""

from . import clip, mass


def guard(line, ends, z, out, n):
    """A guard `out` before the wall `line`, between two places and two heights. `n` has the count
    of `panels`, the `rail` (the bars' height or width), the `pitch` and width (`slat`) of the
    slats, and their thickness (`thick`)."""
    (a0, a1), (z0, z1), r, t = ends, z, n["rail"], n["thick"] / 2
    bars, faces = (-out - t - 0.014, -out + t + 0.014), []

    def flat(ring, d):
        faces.extend(mass.upright(line, ring, d))

    def box(b0, b1, y0, y1):
        flat([(b0, y0), (b1, y0), (b1, y1), (b0, y1)], bars)

    box(a0, a1, z1 - r, z1)
    box(a0, a1, z0, z0 + r)
    step = (a1 - a0 - r) / n["panels"]
    posts = [a0 + r / 2 + k * step for k in range(n["panels"] + 1)]
    for a in posts:
        box(a - r / 2, a + r / 2, z0 + r, z1 - r)
    for k, (p, q) in enumerate(zip(posts, posts[1:], strict=False)):
        field = (p + r / 2 - 0.005, q - r / 2 + 0.005), (z0 + r - 0.005, z1 - r + 0.005)
        for ring in clip.slats(*field, n["pitch"], n["slat"], 1 if k % 2 == 0 else -1):
            flat(ring, (-out - t, -out + t))
    for a in (a0, a1 - r):  # the ends go back to the wall
        for y in (z0, z1 - r):
            flat([(a, y), (a + r, y), (a + r, y + r), (a, y + r)], (bars[1], 0.02))
    return faces
