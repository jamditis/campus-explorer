"""The body of Cole Hall: the long tiled roofs with their eaves, and the walls of the main bar and
of the wings toward the garden and the courts.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

from . import cover, eaves, innerwalls, roofvent


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    return [
        *cover.parts(plan["cover"]),
        *eaves.parts(plan),
        *innerwalls.parts(plan),
        *roofvent.parts(plan),
    ]
