"""What the Ice Arena is made of: {key: (kind, name, colour, roughness, metal)}."""

# colours: medians of the photograph of the front (2025) and of the plant (2026), held against the
# white stucco or the white sheet beside them in the same light
MATERIALS = {
    "white": ("plaster", "kasser_wall", "#e6dfd1", 0.91, 0),
    "joint": ("plaster", "ice_arena_joint", "#b3aa9c", 0.95, 0),
    "block": ("concrete", "ice_arena_split_face_block", "#aa7c5a", 0.96, 0),
    "mortar": ("concrete", "ice_arena_mortar", "#94694b", 0.96, 0),
    "sheet": ("metal", "ice_arena_white_sheet", "#dfe0dc", 0.55, 0.1),
    "trim": ("metal", "ice_arena_white_trim", "#e6e6e2", 0.5, 0.1),
    "gutter": ("metal", "ice_arena_gutter", "#6d5148", 0.5, 0.2),
    "coping": ("metal", "ice_arena_red_coping", "#7e3533", 0.5, 0.2),
    "tile": ("rooftile", "ice_arena_red_metal_tile", "#8f4248", 0.55, 0),
    "membrane": ("rubber", "ice_arena_black_membrane", "#3f454a", 0.92, 0),
    "shaft": ("plaster", "ice_arena_column", "#e3dccd", 0.93, 0),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "orange": ("metal", "ice_arena_orange_bars", "#c4553b", 0.5, 0.1),
    "maroon": ("metal", "ice_arena_red_doors", "#64161a", 0.45, 0.2),
    "plum": ("metal", "ice_arena_window_frame", "#5f3638", 0.5, 0.2),
    "pull": ("metal", "ice_arena_door_pull", "#c4c5c4", 0.35, 0.6),
    "sign": ("metal", "ice_arena_sign_box", "#dd0a20", 0.45, 0),
    "letter": ("sign", "ice_arena_sign_letters", "#f0eef0", 0.5, 0),
    "black": ("metal", "ice_arena_black", "#262627", 0.6, 0.1),
    "steel": ("metal", "ice_arena_galvanised", "#757d83", 0.5, 0.4),
    "rail": ("metal", "ice_arena_galvanised_rail", "#aab0b3", 0.45, 0.4),
    "deck": ("metal", "ice_arena_deck_grating", "#6e7276", 0.7, 0.3),
    "coil": ("metal", "ice_arena_condenser_coil", "#5b362e", 0.7, 0.1),
    "cabinet": ("metal", "ice_arena_plant_cabinet", "#e3e4e0", 0.5, 0.1),
    "grey": ("metal", "ice_arena_grey_cabinet", "#939a96", 0.5, 0.2),
    "slats": ("metal", "ice_arena_louvre", "#7b807e", 0.6, 0.2),
    "pad": ("concrete", "ice_arena_pad", "#d6d3ca", 0.9, 0),
}
