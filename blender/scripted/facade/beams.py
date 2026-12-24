"""Bars and slabs of any outline in a place's own (a, d, h), as lapped.py has it: `a` to the right
as seen from outside, `d` in, `h` up. Pure; every solid is closed and its faces look out."""


def beam(at, section, a0, a1):
    """A bar along `a` whose cross-section is an anticlockwise ring of (d, h)."""
    near, far = ([(a, d, h) for d, h in section] for a in (a0, a1))
    n = len(section)
    rim = [[far[i], near[i], near[(i + 1) % n], far[(i + 1) % n]] for i in range(n)]
    return [[at(*p) for p in ring] for ring in (*rim, near[::-1], far)]


def slab(at, ring, d0, d1):
    """A plate with the elevation `ring`, anticlockwise points (a, h), between two depths."""
    front, back = ([(a, d, h) for a, h in ring] for d in (d0, d1))
    n = len(ring)
    rim = [[front[i], back[i], back[(i + 1) % n], front[(i + 1) % n]] for i in range(n)]
    return [[at(*p) for p in r] for r in (front, back[::-1], *rim)]


def box(at, a, d, h):
    """A box between two values each of a, d and h."""
    return beam(at, [(d[0], h[0]), (d[1], h[0]), (d[1], h[1]), (d[0], h[1])], *a)
