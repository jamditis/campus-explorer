"""What Dinallo Heights is made of: {key: (kind, name, colour, roughness, metal)}. The tones are
read in the photographs as the middle of a patch in even light, against the white stucco that the
campus halls share."""

MATERIALS = {
    # the walls
    "wall": ("plaster", "kasser_wall", "#e6dfd1", 0.91, 0),
    "warm": ("plaster", "dinallo_warm_stucco", "#e6dac8", 0.91, 0),
    "tan": ("plaster", "dinallo_tan_stucco", "#c6b59d", 0.91, 0),
    "stone": ("plaster", "dinallo_cast_stone", "#aea08f", 0.91, 0),
    "joint": ("plaster", "dinallo_joint", "#b5ac9d", 0.95, 0),
    "tan_joint": ("plaster", "dinallo_tan_joint", "#81776a", 0.95, 0),
    # the windows and doors
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "bronze": ("metal", "dinallo_window_frame", "#1e1b1a", 0.5, 0.3),
    "door": ("metal", "dinallo_door", "#2c2826", 0.5, 0.3),
    "steel": ("metal", "dinallo_door_pull", "#1c1b1b", 0.4, 0.5),
    "service": ("metal", "dinallo_service_door", "#d9d3c6", 0.6, 0),
    # the letters and lamps
    "letter": ("metal", "russ_letter", "#2b2a2b", 0.5, 0.2),
    "lamp": ("metal", "dinallo_lamp", "#242324", 0.5, 0.3),
    "lamp_glass": ("glass", "lamp_lens", "#efeae0", 0.3, 0),
    "bell": ("metal", "dinallo_fire_bell", "#a3262a", 0.5, 0.1),
    # the roofs
    "eave": ("concrete", "dinallo_eave", "#dcd5c7", 0.88, 0),
    "stain": ("concrete", "dinallo_eave_stain", "#857a6c", 0.92, 0),
    "coping": ("metal", "dinallo_white_coping", "#e8e7e2", 0.5, 0.1),
    "roof": ("rubber", "dinallo_white_membrane", "#d8d7d1", 0.9, 0),
    "pad": ("rubber", "dinallo_walkway_pad", "#3f3b3c", 0.95, 0),
    "gravel": ("gravel", "dinallo_gravel_roof", "#a39b8d", 0.95, 0),
    "red": ("metal", "dinallo_red_metal", "#983139", 0.5, 0.15),
    "seam": ("metal", "dinallo_soffit_seam", "#5c1c22", 0.6, 0.1),
    "beam": ("metal", "dinallo_red_beam", "#ad4a33", 0.6, 0.1),
    "rail": ("metal", "dinallo_red_rail", "#85352c", 0.5, 0.2),
    "board": ("wood", "dinallo_belvedere_boards", "#cfc7b8", 0.8, 0),
    "gap": ("wood", "dinallo_belvedere_gaps", "#8d8577", 0.9, 0),
    "unit": ("metal", "dinallo_roof_unit", "#c6c4b8", 0.6, 0.1),
    "duct": ("metal", "dinallo_duct", "#c3c4c0", 0.45, 0.4),
    "fan": ("metal", "dinallo_fan_dark", "#4b4d4e", 0.6, 0.2),
    # the drive's stair and wall
    "step": ("concrete", "dinallo_step", "#b9b2a4", 0.9, 0),
    "iron": ("metal", "russ_black", "#1f1f20", 0.5, 0.3),
}
