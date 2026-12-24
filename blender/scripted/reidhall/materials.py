"""What Reid Hall is made of: {key: (kind, name, colour, roughness, metal)}. The colours are
medians of the photographs on faces in the sun, evened out against Richardson Hall beside it."""

MATERIALS = {
    "brick": ("brick", "reid_brick", "#a96c49", 0.9, 0),
    "panel": ("metal", "reid_white_panel", "#d9dbdc", 0.55, 0.05),
    "coping": ("metal", "reid_coping", "#b7b9ba", 0.5, 0.2),
    "edge": ("metal", "reid_white_edge", "#e4e4e0", 0.55, 0),
    "sill": ("concrete", "reid_pale_sill", "#d3d0c8", 0.85, 0),
    "soffit": ("concrete", "reid_soffit", "#cfccc3", 0.9, 0),
    "frame": ("metal", "reid_window_frame", "#cfd3d3", 0.5, 0.2),
    "louvre": ("metal", "reid_louvre", "#a3a7a8", 0.5, 0.2),
    "screen": ("metal", "reid_grey_screen", "#8d9396", 0.6, 0.1),
    "dark": ("metal", "reid_dark", "#26282a", 0.9, 0),
    "door": ("metal", "reid_door", "#3b3a39", 0.6, 0.1),
    "white_door": ("metal", "reid_roof_door", "#e2e1db", 0.6, 0),
    "stone": ("concrete", "reid_year_stone", "#a9b0b5", 0.85, 0),
    "letter": ("metal", "reid_letters", "#3c4246", 0.7, 0),
    "red": ("metal", "reid_fire_red", "#a02820", 0.5, 0),
    "stack": ("metal", "reid_exhaust_stack", "#cfcfce", 0.5, 0.05),
    "vent": ("metal", "reid_brown_vent", "#54382f", 0.7, 0),
    "pane": ("glass", "reid_greenhouse_wall", "#938d7b", 0.4, 0),
    "roof_pane": ("glass", "reid_greenhouse_roof", "#b3aea0", 0.5, 0),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "deck": ("rubber", "reid_grey_roof", "#8a8984", 0.95, 0),
    "white": ("rubber", "reid_white_roof", "#dfdeda", 0.92, 0),
}
