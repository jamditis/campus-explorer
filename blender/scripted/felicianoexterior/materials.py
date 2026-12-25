"""What the Feliciano School of Business is made of: {key: (kind, name, colour, roughness, metal)}.
The colours are medians of the photographs taken by day, set against the white wall beside them."""

MATERIALS = {
    # the walls
    "wall": ("plaster", "kasser_wall", "#e6dfd1", 0.91, 0),
    "stone": ("concrete", "feliciano_base_stone", "#ccb89f", 0.9, 0),
    "cap": ("concrete", "feliciano_cast_stone", "#d3c1a1", 0.88, 0),
    # windows, doors and what is painted in the same dark red
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "frame": ("metal", "feliciano_frame", "#a55045", 0.5, 0.1),
    "door": ("metal", "feliciano_door", "#9b493f", 0.5, 0.1),
    "red": ("metal", "feliciano_eave", "#823129", 0.5, 0.1),
    "soffit": ("metal", "feliciano_soffit", "#74352f", 0.65, 0),
    "screen": ("metal", "feliciano_roof_screen", "#83302f", 0.55, 0.1),
    "gold": ("metal", "feliciano_letters", "#e6c987", 0.45, 0.3),
    "steel": ("metal", "feliciano_pull", "#b9bab8", 0.35, 0.6),
    "black": ("metal", "feliciano_black", "#1d1c1d", 0.6, 0.1),
    "white": ("metal", "feliciano_white_slats", "#e6e5e0", 0.5, 0),
    # the roofs
    "tile": ("rooftile", "kasser_clay", "#b5583c", 0.75, 0),
    "shade": ("rooftile", "feliciano_tile_shade", "#5e2f22", 0.85, 0),
    "roof": ("rubber", "feliciano_roof", "#d9d9d3", 0.95, 0),
    "paving": ("concrete", "feliciano_terrace", "#b3aa9c", 0.92, 0),
    "unit": ("metal", "feliciano_beige_unit", "#cfc7b4", 0.6, 0),
    "galvanised": ("metal", "feliciano_galvanised", "#c4c9cb", 0.45, 0.4),
    # the lamps
    "lamp_glass": ("glass", "lamp_lens", "#e9e3d2", 0.3, 0),
}
