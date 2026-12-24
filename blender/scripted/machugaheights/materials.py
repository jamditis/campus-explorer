"""What Machuga Heights is made of: {key: (kind, name, colour, roughness, metal)}. The tan of the
ground storey, the roofs and what stands on them are medians of the photographs, taken over the
cream stucco in the same light."""

MATERIALS = {
    # the walls
    "wall": ("plaster", "kasser_wall", "#e6dfd1", 0.91, 0),
    "tan": ("plaster", "machuga_tan_stucco", "#cfbfa6", 0.91, 0),
    "joint": ("plaster", "machuga_stucco_joint", "#b9b2a5", 0.95, 0),
    "void": ("plastic", "machuga_dark_recess", "#2a2826", 0.95, 0),
    # the windows and doors
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "bronze": ("metal", "machuga_window_frame", "#383634", 0.5, 0.3),
    "grille": ("metal", "machuga_window_grille", "#8b8e8d", 0.6, 0),
    "door": ("metal", "machuga_white_door", "#e4e2db", 0.55, 0),
    # the letters and lamps
    "letter": ("metal", "machuga_letter", "#33302e", 0.5, 0.3),
    "lamp": ("metal", "machuga_lamp", "#262423", 0.5, 0.3),
    "lamp_glass": ("glass", "lamp_lens", "#e9e3d2", 0.3, 0),
    # the roofs
    "soffit": ("concrete", "machuga_eave_panel", "#d5cec0", 0.85, 0),
    "coping": ("metal", "machuga_white_coping", "#e8e7e2", 0.5, 0.1),
    "roof": ("rubber", "machuga_white_membrane", "#e0dfda", 0.9, 0),
    "gravel": ("gravel", "machuga_gravel_roof", "#736752", 0.95, 0),
    "red": ("metal", "machuga_red_roof", "#8a3b38", 0.55, 0.2),
    "red_soffit": ("wood", "machuga_red_boards", "#6d2f2d", 0.7, 0),
    "rail": ("metal", "machuga_red_rail", "#7a2f2b", 0.5, 0.2),
    "board": ("wood", "machuga_belvedere_boards", "#b9b3a6", 0.8, 0),
    "unit": ("metal", "machuga_roof_unit", "#e4e4da", 0.5, 0.1),
    "house": ("metal", "machuga_roof_house", "#d3d1c6", 0.6, 0.1),
    "duct": ("metal", "machuga_duct", "#9ca1a7", 0.45, 0.4),
    "canopy": ("metal", "machuga_green_canopy", "#5f9f92", 0.5, 0.1),
    "fan": ("metal", "machuga_fan_dark", "#4b4d4e", 0.6, 0.2),
    "pad": ("rubber", "machuga_walkway_pad", "#3f4043", 0.95, 0),
    "tile": ("rooftile", "machuga_clay", "#b0653b", 0.75, 0),
    "shade": ("plastic", "machuga_tile_hollow", "#6b3a26", 0.95, 0),
    "step": ("concrete", "machuga_step", "#b9b2a4", 0.9, 0),
}
