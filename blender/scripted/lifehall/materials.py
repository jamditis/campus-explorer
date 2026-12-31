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
    "post": ("metal", "life_brown_post", "#857a70", 0.6, 0.1),
    "bronze": ("metal", "life_strip_mullion", "#756f64", 0.5, 0.2),
    "steel": ("metal", "life_pull", "#b7b9bb", 0.35, 0.3),
    "brick": ("brick", "life_tan_brick", "#d5cfb3", 0.9, 0),
    "cast": ("concrete", "life_cast_base", "#bab293", 0.9, 0),
    "maroon": ("metal", "life_wing_door", "#6d4040", 0.5, 0.1),
    "red": ("metal", "life_art_red", "#b0322a", 0.5, 0.1),
    "blue": ("metal", "life_art_blue", "#2c77c4", 0.5, 0.1),
    "rust": ("metal", "life_art_wire", "#6d463c", 0.7, 0.2),
    "canopy": ("metal", "memorial_white_metal", "#d8dadb", 0.6, 0),
    "silver": ("metal", "memorial_aluminium", "#b4b2ab", 0.5, 0.3),
    "panel": ("metal", "memorial_spandrel", "#7b7c80", 0.6, 0),
    "tan": ("concrete", "life_tan_roof", "#cbc5b4", 0.95, 0),
    "patch": ("concrete", "life_roof_seam", "#a39e8f", 0.95, 0),
    "fascia": ("metal", "memorial_fascia", "#66696e", 0.6, 0.2),
    "white": ("plaster", "life_white_band", "#dcd9cf", 0.85, 0),
}
