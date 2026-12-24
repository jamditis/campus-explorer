"""What Finley Hall is made of: {key: (kind, name, colour, roughness, metal)}. The colours are
medians of the photographs taken by day, evened out for their light. The long brick is set against
the white stucco beside it and freed of the warm tint the viewer lays over brick."""

MATERIALS = {
    # the walls
    "brick": ("brick", "finley_long_brick", "#bbaa86", 0.9, 0),
    "tile": ("brick", "finley_red_brick", "#aa6a4a", 0.9, 0),
    "rose": ("brick", "finley_rose_brick", "#ad8468", 0.9, 0),
    "concrete": ("concrete", "finley_concrete", "#b3a084", 0.9, 0),
    "terrazzo": ("concrete", "finley_washed_concrete", "#b9b5ac", 0.9, 0),
    "pale": ("plaster", "finley_painted_panel", "#cfbfa9", 0.9, 0),
    "block": ("plaster", "finley_block", "#b8a891", 0.92, 0),
    "white_panel": ("plaster", "finley_white_panel", "#ddd6c6", 0.85, 0),
    # the windows and doors
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "frame": ("metal", "finley_frame", "#a59e94", 0.5, 0.2),
    "spandrel": ("metal", "finley_spandrel", "#524f5c", 0.6, 0),
    "stained": ("metal", "finley_stained_panel", "#84716a", 0.8, 0),
    "white": ("metal", "finley_white", "#d6d5cf", 0.55, 0),
    "board": ("metal", "finley_board", "#4d372c", 0.8, 0),
    "red": ("metal", "finley_red", "#7c2f2a", 0.6, 0),
    "shutter": ("metal", "finley_shutter", "#b3a690", 0.6, 0),
    "blue_door": ("metal", "finley_blue_door", "#8b9aa6", 0.55, 0),
    "alloy": ("metal", "finley_alloy_door", "#c3c4c0", 0.45, 0.2),
    "dark": ("metal", "finley_dark", "#1e1e1f", 0.8, 0),
    # the roofs
    "edge": ("metal", "finley_roof_edge", "#77767c", 0.5, 0.2),
    "pale_edge": ("metal", "finley_pale_edge", "#c9c4b8", 0.55, 0.1),
    "roof": ("rubber", "finley_roof", "#333438", 0.95, 0),
    "white_roof": ("rubber", "finley_bridge_roof", "#dcdcd6", 0.9, 0),
    "galvanised": ("metal", "finley_galvanised", "#c4c9cb", 0.45, 0.4),
    # what hangs on the walls
    "lamp_glass": ("glass", "lamp_lens", "#e9e3d2", 0.3, 0),
    "bronze": ("metal", "finley_sculpture_bronze", "#3f342c", 0.55, 0.5),
    "verdigris": ("metal", "finley_sculpture_green", "#6f7a66", 0.6, 0.3),
    "pale_metal": ("metal", "finley_sculpture_pale", "#a9aaa6", 0.5, 0.4),
}
