"""Ribbed sheet metal roofs, awnings and mansards told by a list in a plan file: each `roofs` entry
is a flat sloping face, `ring` in (s, u, z), anticlockwise as seen from above. Pure."""

from facade import seams

RIB = 0.04, 0.05  # how wide and how high a standing seam is


def sheet(ring, thick):
    """A closed board under a sloping face, `thick` as measured straight down."""
    under = [(s, u, z - thick) for s, u, z in ring]
    rim = [
        [under[i], under[(i + 1) % len(ring)], ring[(i + 1) % len(ring)], ring[i]]
        for i in range(len(ring))
    ]
    return [list(ring), under[::-1], *rim]


def parts(plan):
    out = {}
    for v in plan["roofs"]:
        ring = [tuple(p) for p in v["ring"]]
        faces = out.setdefault(v.get("part", "_roof"), {}).setdefault(v["what"], [])
        faces += sheet(ring, v.get("thick", 0.1))
        if "pitch" in v:
            faces += seams.ribs(ring, v["pitch"], *RIB)
    return [(label, list(faces.items()), []) for label, faces in out.items()]
