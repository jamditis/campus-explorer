"""What Richardson Hall is made of: {key: (kind, name, colour, roughness, metal)}."""

MATERIALS = {
    # medians of three drone photographs of 2016 to 2021 over the light towers beside them in the
    # same light, less the viewer's own warm tint for brick
    "brick": ("brick", "richardson_brick", "#9c673f", 0.9, 0),
    "white": ("concrete", "richardson_light_concrete", "#e4ddd1", 0.85, 0),
    "bare": ("concrete", "richardson_bare_concrete", "#aaa598", 0.95, 0),
    "sill": ("brick", "richardson_sill_brick", "#b58a68", 0.9, 0),
    "membrane": ("rubber", "richardson_roof", "#dcdad4", 0.9, 0),
    "bronze": ("metal", "richardson_bronze", "#453c38", 0.5, 0.2),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "maroon": ("metal", "richardson_mullion", "#5d3a34", 0.6, 0),
    "red": ("metal", "richardson_door_red", "#6e2226", 0.55, 0),
    "dark": ("metal", "richardson_dark", "#1c1a18", 0.9, 0),
    "louvre": ("metal", "richardson_louvre", "#4a3f39", 0.6, 0.1),
    "steel": ("metal", "richardson_steel", "#9aa3a6", 0.5, 0.2),
    "leaf": ("metal", "richardson_roof_door_red", "#7b2f28", 0.55, 0),
    "letter": ("metal", "richardson_letters", "#3a3533", 0.5, 0.1),
    "floor": ("concrete", "richardson_floor", "#b9b1a4", 0.9, 0),
    "soil": ("mulch", "richardson_beds", "#5a4636", 1.0, 0),
    # the roof
    "tar": ("rubber", "richardson_link_roof", "#55534f", 0.95, 0),
    "mat": ("rubber", "richardson_walkway_mat", "#c3b58e", 0.95, 0),
    "duct": ("metal", "richardson_duct", "#c2c7ca", 0.35, 0.5),
    "grey": ("metal", "richardson_grey_machine", "#7d8885", 0.6, 0),
    "pale": ("metal", "richardson_pale_machine", "#d3d2cd", 0.6, 0),
    "dome": ("metal", "richardson_skylight_dome", "#b4b9b8", 0.35, 0),
    "galvanised": ("metal", "richardson_galvanised", "#a7acad", 0.45, 0.3),
    "rust": ("metal", "richardson_rust", "#7a4632", 0.85, 0),
    "curb": ("rubber", "richardson_curb", "#c9c6be", 0.9, 0),
    "roller": ("metal", "richardson_roller_door", "#b7a88f", 0.6, 0),
}
