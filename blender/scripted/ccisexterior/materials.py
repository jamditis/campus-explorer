"""What the Center for Computing and Information Science is made of: {key: (kind, name, colour,
roughness, metal)}. The colours are medians of the photographs taken by day, evened out for their
light."""

MATERIALS = {
    # the walls
    "wall": ("plaster", "kasser_wall", "#e6dfd1", 0.91, 0),
    "stone": ("brick", "ccis_base_square_block", "#c3b091", 0.92, 0),
    "foot": ("concrete", "ccis_foot", "#bfb4a5", 0.92, 0),
    "cap": ("concrete", "ccis_cast_stone", "#e0d6c2", 0.88, 0),
    # the windows and doors
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "frame": ("metal", "ccis_frame", "#7b2628", 0.5, 0.1),
    "red": ("metal", "ccis_red", "#822829", 0.5, 0.1),
    "black": ("metal", "ccis_black", "#1d1c1d", 0.6, 0.1),
    # what is fixed to the walls
    "steel": ("metal", "ccis_steel", "#b9bab8", 0.35, 0.6),
    "white": ("metal", "ccis_white", "#e4e3de", 0.5, 0),
    "alarm": ("metal", "ccis_alarm_red", "#9c2226", 0.5, 0),
    "lamp": ("glass", "lamp_lens", "#e9e3d2", 0.3, 0),
    # the roof
    "tile": ("rooftile", "kasser_clay", "#b5583c", 0.75, 0),
    "soffit": ("metal", "ccis_soffit", "#742526", 0.6, 0),
    "well": ("metal", "ccis_well_wall", "#a5544f", 0.6, 0),
    "roof": ("rubber", "ccis_roof", "#d6d6d0", 0.95, 0),
    "mat": ("rubber", "ccis_mat", "#97968a", 0.95, 0),
    "unit": ("metal", "ccis_unit", "#bdb8a6", 0.6, 0.1),
    "galvanised": ("metal", "ccis_galvanised", "#c4c9cb", 0.45, 0.4),
}
