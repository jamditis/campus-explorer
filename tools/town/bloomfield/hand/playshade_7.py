"""The shade of the playground south of Conger Street, which the plan has as a small building: a
sheet of
light cloth on four posts, a hip with hollow edges, open on all sides. From the 2020 aerial: its
shape and
colour. From the survey: its place, size and height. UNVERIFIED: the posts."""

import forms
import looks
from shapely.geometry import Polygon

ID = "s-15_-553"
LONG, DEEP, EAVES, PEAK = 11.7, 5.8, 2.55, 3.5  # metres
HOLLOW, N = (0.5, 0.25), 8  # how far a long and a short edge curve in; steps of each
CLOTH, POST = looks.paint("#cfd0c4", "plaster"), looks.paint("#8f9698", "metal")


def footprint():
    return Polygon()  # the ground goes on under it


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    (x0, y0), (ux, uy), low = b["at"], b["turn"], b["low"]
    at = lambda x, y: (x0 + ux * x - uy * y, y0 + uy * x + ux * y)  # noqa: E731
    corners = [(0, 0), (LONG, 0), (LONG, DEEP), (0, DEEP)]
    half = DEEP / 2
    ridge = [(half, half), (LONG - half, half)]
    for k, (c, d) in enumerate(zip(corners, corners[1:] + corners[:1], strict=True)):
        long = k % 2 == 0
        inward = [(0, 1), (-1, 0), (0, -1), (1, 0)][k]
        peaks = {0: ridge, 1: ridge[1:] * 2, 2: ridge[::-1], 3: ridge[:1] * 2}[k]
        rim, top = [], []
        for j in range(N + 1):
            t = j / N
            sag = HOLLOW[k % 2] * 4 * t * (1 - t)
            x, y = (c[i] + (d[i] - c[i]) * t + inward[i] * sag for i in (0, 1))
            rim.append((*at(x, y), low + EAVES + 0.12 * 4 * t * (1 - t)))
            top.append((*at(*(peaks[0][i] + (peaks[1][i] - peaks[0][i]) * t for i in (0, 1))),
                        low + PEAK))  # fmt: skip
        for j in range(N):
            face = [rim[j], rim[j + 1], top[j + 1]] + ([top[j]] if long else [])
            m.poly(face, CLOTH)
            m.poly(face[::-1], CLOTH)
    with m.inferred():
        for x, y in corners:
            q = at(min(max(x, 0.1), LONG - 0.1), min(max(y, 0.1), DEEP - 0.1))
            forms.column(m, q, 0.07, p.z(*q) - 0.2, low + EAVES + 0.03, POST, 8)
