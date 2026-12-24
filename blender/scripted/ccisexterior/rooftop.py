"""The machines on the sunk roof of the Center for Computing and Information Science: beige units
with ribbed tops and the ducts between them, made as those on Schmitt Hall, and the walkway mats.
Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out."""

from facade import blocks
from schmitthall.rooftop import SEAM, machines


def ribs(plan):
    """The ribs across the tops of the long units."""
    v, out = plan["ribs"], []
    for key, kind, s, u, top in plan["boxes"]:
        if (key, kind) == ("unit", "unit") and top > v["over"]:
            casings = round((s[1] - s[0]) / SEAM)
            step = (s[1] - s[0]) / casings / v["each"]
            for k in range(casings * v["each"]):
                a = s[0] + (k + 0.4) * step
                out += blocks.box(
                    (a, a + v["wide"]),
                    (u[0] - v["in"], u[1] + v["in"]),
                    (top - 0.03, top + v["tall"]),
                )
    return out


def mats(plan):
    """The grey mats that people walk on, flat on the roof."""
    z, v = plan["floor"], plan["mats"]
    return [f for s, u in v["at"] for f in blocks.box(s, u, (z - 0.02, z + v["top"]))]


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    made = machines(plan)
    made["unit"] += ribs(plan)
    made["mat"] = mats(plan)
    return [("", list(made.items()), [])]
