"""Small things at four houses of New Street and Spruce Street that a look cannot say: the low
windows of a cellar in the foundation (s427_505), a round clipped bush left of high steps
(s321_520), a white garden arch in the yard east of a house (s361_518), a brown gate over a drive
(s384_514). The houses are the kit's own, from their looks (looks/2_3.json). Seen in the street,
October 2026 (New Street in views of 2026). UNVERIFIED: the sizes, the exact places, how many
cellar windows."""

import math

import garden
import looks
from greenkit import GLASS

WHITE, BROWN = looks.paint("#eeeeea"), looks.paint("#6e5240")


def build(m, p):
    here = {b["id"]: b for b in p.d["buildings"]}

    def frame(key):
        """The way of the house's x, and a point of its frame in the plan."""
        (ox, oy), (ux, uy) = here[key]["at"], here[key]["turn"]
        return (ux, uy), lambda x, y: (ox + x * ux - y * uy, oy + x * uy + y * ux)

    with m.inferred():
        if "s427_505" in here:
            u, at = frame("s427_505")
            low = here["s427_505"]["low"]
            for x in (2.2, 7.6, 9.3, 14.0):
                m.box(at(x, 9.55), u, (0.42, 0.03), low + 0.2, low + 0.64, WHITE, bottom=True)
                m.box(at(x, 9.55), u, (0.35, 0.045), low + 0.27, low + 0.57, GLASS, bottom=True)
        if "s321_520" in here:
            _, at = frame("s321_520")
            q = at(-0.35, 8.3)
            garden.bush(m, q, p.z(*q) - 0.05, 0.9, 1.4)
        if "s361_518" in here:
            (ux, uy), at = frame("s361_518")
            v, z = (-uy, ux), p.z(*at(10.5, 10.4))
            for side in (-0.65, 0.65):
                for x in (10.25, 10.75):
                    m.box(at(x, 10.4 + side), v, (0.04, 0.04), z - 0.2, z + 1.8, WHITE)
                for k in range(5):
                    m.box(at(10.5, 10.4 + side), (ux, uy), (0.25, 0.02), z + 0.3 + 0.32 * k,
                          z + 0.34 + 0.32 * k, WHITE, bottom=True)  # fmt: skip
            for k in range(12):  # the round top, in short boards
                a = math.pi * (k + 0.5) / 12
                m.box(at(10.5, 10.4 + 0.65 * math.cos(a)), v, (0.1, 0.29),
                      z + 1.74 + 0.65 * math.sin(a), z + 1.86 + 0.65 * math.sin(a), WHITE,
                      bottom=True)  # fmt: skip
        if "s384_514" in here:
            (ux, uy), at = frame("s384_514")
            v = (-uy, ux)
            for y in (0.25, -1.05, -2.35):
                q = at(4.0, y)
                m.box(q, v, (0.06, 0.06), p.z(*q) - 0.2, p.z(*q) + 1.6, BROWN)
            for k in range(16):
                q = at(4.0, 0.12 - 0.155 * k)
                m.box(q, v, (0.07, 0.015), p.z(*q) + 0.08, p.z(*q) + 1.5, BROWN, bottom=True)
