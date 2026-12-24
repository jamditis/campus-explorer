"""What the outside of Life Hall is made of: {key: (kind, name, colour, roughness, metal)}. It was
built with the College of Communication and Media beside it, of the same stucco, cast stone, tiles
and dark red metal; the rest is read in the photographs beside the white wall in the same light."""

from ccom.materials import MATERIALS as COLLEGE

SHARED = (
    "wall", "stone", "base", "joint", "seam", "glass", "tile", "frame", "soffit", "spout",
    "flashing", "deck", "zinc", "machine", "grille", "lamp", "lens", "alarm",
)  # fmt: skip
MATERIALS = {key: COLLEGE[key] for key in SHARED} | {
    "sill": ("concrete", "life_sill", "#bfb0a1", 0.9, 0),
    "gold": ("metal", "life_gold", "#d9a93a", 0.4, 0.3),
    "steel": ("metal", "life_pull", "#b7b9bb", 0.35, 0.3),
    "brick": ("brick", "life_tan_brick", "#b3a588", 0.9, 0),
    "canopy": ("metal", "memorial_white_metal", "#d8dadb", 0.6, 0),
    "silver": ("metal", "memorial_aluminium", "#b4b2ab", 0.5, 0.3),
    "panel": ("metal", "memorial_spandrel", "#4b4950", 0.6, 0),
    "tan": ("concrete", "life_tan_roof", "#cbc5b4", 0.95, 0),
    "patch": ("concrete", "life_roof_seam", "#a39e8f", 0.95, 0),
    "fascia": ("metal", "memorial_fascia", "#66696e", 0.6, 0.2),
    "white": ("plaster", "life_white_band", "#dcd9cf", 0.85, 0),
}
