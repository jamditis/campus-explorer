"""A floodlight: a flat black head on a short bent arm with its foot on a wall. Pure."""

from facade import blocks


def flood(wall, u, z, foot):
    """The lamp before a wall in the plane `wall` that looks north: its head stands at (`u`, `z`),
    its arm starts at `foot` (u, z) on the wall. Returns ([(material, faces)], rods)."""
    out = wall + 0.33
    head = blocks.box((out - 0.07, out + 0.07), (u - 0.17, u + 0.17), (z - 0.17, z + 0.17))
    base = blocks.box(
        (wall - 0.02, wall + 0.05),
        (foot[0] - 0.06, foot[0] + 0.06),
        (foot[1] - 0.08, foot[1] + 0.08),
    )
    way = [(wall + 0.04, *foot), (out, *foot), (out, u, z - 0.12)]
    return [("iron", [*head, *base])], [
        ("iron", 0.03, a, b) for a, b in zip(way, way[1:], strict=False)
    ]
