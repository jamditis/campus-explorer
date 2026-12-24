"""The white pergolas of the Feliciano School of Business: square piers under flat caps, beams on
short necks, and slats across them. Pure."""

from facade import blocks
from facade.lines import steps


def slats(s, u, n):
    """The slats of a pergola between two values each of s and u; they run along s."""
    w, top = n["wide"], n["top"]
    count = round((u[1] - u[0] - w) / n["pitch"])
    rows = steps(u[0] + w / 2, u[1] - w / 2, (u[1] - u[0] - w) / count)
    return [f for v in rows for f in blocks.box(s, (v - w / 2, v + w / 2), (top - n["high"], top))]


def beam(s, u, n):
    """A beam across the slats at the place `s`."""
    return blocks.box((s - n["wide"] / 2, s + n["wide"] / 2), u, n["z"])


def pier(s, u, foot, n, beam_z):
    """A square pier from `foot` with its flat cap, and the neck between the cap and the beam."""

    def square(half, z):
        return blocks.box((s - half, s + half), (u - half, u + half), z)

    wide, high = n["cap"]
    out = square(n["wide"] / 2, (foot, n["top"] + 0.02))
    out += square(wide / 2, (n["top"], n["top"] + high))
    return out + square(n["neck"] / 2, (n["top"] + high - 0.02, beam_z + 0.02))
