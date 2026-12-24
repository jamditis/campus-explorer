"""What Schmitt Hall is made of: {key: (kind, name, colour, roughness, metal)}. The colours are
medians of the photographs taken by day, evened out for their light."""

MATERIALS = {
    # the walls
    "wall": ("plaster", "schmitt_wall", "#e6dfd1", 0.91, 0),
    "stone": ("brick", "schmitt_base_square_block", "#b8b1a4", 0.92, 0),
    "link_stone": ("brick", "schmitt_link_base_square_block", "#c8af93", 0.92, 0),
    "cap": ("concrete", "schmitt_cast_stone", "#d9cfbc", 0.88, 0),
    # the windows and doors
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "frame": ("metal", "schmitt_frame", "#6b2226", 0.5, 0.1),
    "door": ("metal", "schmitt_grey_door", "#6f6d69", 0.55, 0.1),
    "pull": ("metal", "schmitt_pull", "#b9bab8", 0.35, 0.6),
    "black": ("metal", "schmitt_black", "#1d1c1d", 0.6, 0.1),
    # the roof
    "tile": ("rooftile", "kasser_clay", "#b5583c", 0.75, 0),
    "red": ("metal", "schmitt_red", "#7a282a", 0.5, 0.1),
    "soffit": ("metal", "schmitt_soffit", "#6e2527", 0.6, 0),
    "well": ("metal", "schmitt_well_wall", "#a5544f", 0.6, 0),
    "roof": ("rubber", "schmitt_roof", "#d6d6d0", 0.95, 0),
    "white_roof": ("rubber", "schmitt_link_roof", "#dcdcd6", 0.9, 0),
    "galvanised": ("metal", "schmitt_galvanised", "#c4c9cb", 0.45, 0.4),
    "unit": ("metal", "schmitt_beige_unit", "#cfc7b4", 0.6, 0),
    "green": ("metal", "schmitt_green_box", "#5d6f5e", 0.6, 0),
    "white": ("metal", "schmitt_white", "#e4e3de", 0.5, 0),
    "sign": ("metal", "schmitt_sign_red", "#b3262b", 0.5, 0),
    "tap": ("metal", "schmitt_tap_yellow", "#d8b13a", 0.5, 0.1),
    # the lamps
    "lamp_glass": ("glass", "lamp_lens", "#e9e3d2", 0.3, 0),
    "uplight": ("glass", "lamp_uplight", "#e9e3d2", 0.3, 0),
}
