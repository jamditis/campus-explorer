"""The entrance in the middle of the west front: two bays drawn together over an open recess."""

from coleexterior.wingwall import layers
from facade import masonry

from . import storefront
from .lettering import plates
from .walls import group, line, slab


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...] in the hall's own frame (s, u, z)."""
    wall, (x0, x1), r = line("west"), plan["s"], plan["recess"]
    g0, g1, low, high = *plan["group"], plan["second"]["sill"][0], plan["third"]["head"]
    pieces = group(plan)
    pieces += layers((x0, x1), (plan["brick"][0], plan["top"]), [(g0, g1, low, high)], 0.0, "brick")
    door = (*r["s"], r["floor"], r["head"])
    pieces += layers((x0, x1), (plan["foot"], plan["band"][1]), [door], 0.0, "brown")
    pieces += storefront.pieces(r)
    floor = masonry.block(wall, r["s"], (0.02, r["deep"] + 0.02), (r["floor"] - 0.05, r["cover"]))
    skins = slab(wall, pieces, thick=r["deep"] + 0.2)
    letters = plates(wall, plan["letters"])
    return [("", [*skins, ("step", floor)], []), ("_letters", [("brown_letter", letters)], [])]
