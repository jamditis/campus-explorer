"""A wall of glass between slender mullions and rails, from the ground to the roof. Pure; faces are
rings of (s, u, z) that look out, `a` runs to the right along the wall.

A grid is told by its bars: `ups` are the mullions as (middle, width) from left to right and
`levels` the rails as (middle, width) from below, both with the bars at the wall's ends. `rows`
names the panes of each row between two rails by their material."""

from . import relief


def panes(ups, levels, rows, deep):
    """The panes as patches that lie `deep` behind the bars."""
    out = []
    for (a, w), (b, v) in zip(ups, ups[1:], strict=False):
        for (h, t), (k, r), what in zip(levels, levels[1:], rows, strict=False):
            out.append(relief.Patch(a + w / 2, b - v / 2, h + t / 2, k - r / 2, deep, what))
    return out


def ups(long, middles, bar, ends):
    """The mullions of a wall `long` metres long: one `ends` wide in each corner and one `bar` wide
    at each of the `middles` that has room for a pane on both sides."""
    room = ends + bar
    inner = [(m, bar) for m in sorted(middles) if room < m < long - room]
    return [(ends / 2, ends), *inner, (long - ends / 2, ends)]


def skin(line, long, z, grid, deep, frame="frame"):
    """The whole wall as one skin: {material key: faces}."""
    patches = panes(*grid, deep)
    return relief.skin(line, (0.0, long), z, patches, face=frame)
