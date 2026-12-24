"""What lies and stands on a flat roof: the metal on its rim, raised seams, vents with a cap, and
air handlers on their curbs. Pure; faces are rings of (s, u, z) that look out."""

from . import blocks, plates
from .outline import Outline


def coping(ring, wide, out, z, path=None):
    """The metal on a rim, `wide` inward and `out` beyond the wall between two heights `z`: round
    the whole outline, or along `path`, points to the right as seen from outside."""
    profile = [(-wide, z[0]), (out, z[0]), (out, z[1]), (-wide, z[1])]
    return blocks.loop(ring, profile) if path is None else blocks.strip(path, profile)


def seam(p, q, wide, deck, high):
    """A raised strip on the roof from p to q."""
    return plates.bar(((*p, deck + high), (*q, deck + high)), wide, high + 0.03)


def vent(at, deck, top, radius, sides=10):
    """An exhaust with a wide round cap."""
    neck, brim = 0.62 * radius, min(0.3, 0.45 * (top - deck))
    profile = [(neck, deck - 0.03), (neck, top - brim), (radius, top - brim), (radius, top - 0.08)]
    skin, ends = blocks.turned(at, [*profile, (0.55 * radius, top)], sides)
    return [*skin, *ends]


def unit(s, u, z, curb=0.2):
    """An air handler between two values of s and u, from the deck to its top: {"unit", "dark"}. It
    stands on a dark curb, has a dark coil in its two long sides and a round fan on top."""
    (s0, s1), (u0, u1), (deck, top) = s, u, z
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    along = s1 - s0 >= u1 - u0
    body = Outline(ring, (deck + curb, top), {"a": 0 if along else 1, "b": 2 if along else 3})
    (p0, p1), high = (s if along else u), top - deck - curb
    if high > 0.5:
        for side in "ab":
            rows = (deck + curb + 0.25 * high, top - 0.15 * high)
            body.patch(side, (p0 + 0.12, p1 - 0.12), rows, 0.03, "dark")
    out = body.faces("unit", "unit")
    dark = out.setdefault("dark", [])
    dark += blocks.box(
        (s0 + 0.08, s1 - 0.08), (u0 + 0.08, u1 - 0.08), (deck - 0.03, deck + curb + 0.02)
    )
    r = 0.32 * min(s1 - s0, u1 - u0)
    if r > 0.2:
        at = (s0 + s1) / 2, (u0 + u1) / 2
        skin, ends = blocks.turned(at, [(r, top - 0.03), (r, top + 0.05)], 12)
        dark += [*skin, *ends]
    return out
