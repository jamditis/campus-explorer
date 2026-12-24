"""What Calcia Hall is made of: {key: (kind, name, colour, roughness, metal)}."""

MATERIALS = {
    # the walls
    # medians of four photographs over the white stucco beside them in the same light, less the
    # viewer's own warm tint for brick
    "brick": ("brick", "calcia_brick", "#8e6049", 0.9, 0),
    "orange": ("brick", "calcia_orange_brick", "#b27046", 0.9, 0),  # the north-west part
    "seal": ("plaster", "calcia_sealant", "#d6d0c4", 0.8, 0),
    "sill": ("concrete", "calcia_threshold", "#c3bbad", 0.9, 0),
    "cream": ("metal", "calcia_louvre", "#cdbb97", 0.6, 0),
    "grey": ("metal", "calcia_wall_louvre", "#c3c6bf", 0.55, 0),
    "pale": ("metal", "calcia_pale_panel", "#a3a59c", 0.6, 0),
    "white": ("metal", "calcia_white", "#dfe2e0", 0.55, 0),
    "lamp": ("metal", "calcia_lamp", "#4a4a48", 0.5, 0.2),
    "red": ("metal", "calcia_red", "#7e2f2c", 0.6, 0),
    # the windows and doors
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "frame": ("metal", "calcia_frame", "#1d2024", 0.5, 0.1),
    "shade": ("glass", "calcia_shade", "#7f8f8c", 0.3, 0),
    "board": ("glass", "calcia_board", "#5b4a38", 0.3, 0),
    "door": ("metal", "calcia_steel_door", "#22252a", 0.5, 0.1),
    "alloy": ("metal", "calcia_alloy_door", "#b9bdbd", 0.45, 0.2),
    "dark": ("metal", "calcia_dark", "#1b1a19", 0.9, 0),
    # the gallery and the patio's painted wall
    "pink": ("metal", "calcia_gallery_roof", "#b4655f", 0.6, 0),
    "teal": ("plaster", "calcia_mural_teal", "#3d6f72", 0.8, 0),
    "sky": ("plaster", "calcia_mural_blue", "#2f86b5", 0.8, 0),
    "plum": ("plaster", "calcia_mural_plum", "#4b3338", 0.8, 0),
    # the roofs
    "coping": ("metal", "calcia_coping", "#8c2f2b", 0.5, 0.1),
    "pale_coping": ("metal", "calcia_pale_coping", "#d2cfc8", 0.55, 0),
    "roof": ("rubber", "calcia_roof", "#3a3b40", 0.95, 0),
    "silver": ("metal", "calcia_silver_duct", "#b9bec2", 0.35, 0.6),
    "coil": ("metal", "calcia_coil", "#6d6657", 0.7, 0.1),
    "rust": ("metal", "calcia_rusty_steel", "#6e4532", 0.85, 0.1),
}
