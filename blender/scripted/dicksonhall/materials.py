"""What Dickson Hall is made of: {key: (kind, name, colour, roughness, metal)}. The colours are
the medians of five cameras (October 2022, April 2023, June 2017, in the sun and in the shade),
each taken over the cream stucco beside it in the same light, so that a low sun does not tint them;
for brick it is what is left once the viewer's own warm tint for brick is taken out."""

MATERIALS = {
    # the walls
    "brick": ("brick", "dickson_brick", "#c38c5e", 0.9, 0),
    "large": ("brick", "dickson_large_square_block", "#bd8356", 0.9, 0),
    "buff": ("brick", "dickson_buff_brick", "#d39b61", 0.9, 0),
    "brown": ("brick", "dickson_brown_square_block", "#8b5234", 0.9, 0),
    "stucco": ("plaster", "dickson_stucco", "#dabf9f", 0.91, 0),
    "low_stucco": ("plaster", "dickson_low_stucco", "#cbac87", 0.91, 0),
    # the windows and doors
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "frame": ("metal", "dickson_frame", "#73866f", 0.55, 0),
    "grid": ("metal", "dickson_window_grid", "#434e48", 0.6, 0),
    "panel": ("metal", "dickson_panel", "#8fa38c", 0.6, 0),
    "sill": ("metal", "dickson_sill", "#b5bfc2", 0.6, 0),
    "door": ("metal", "dickson_steel_door", "#8e9293", 0.5, 0.1),
    "pale_door": ("metal", "dickson_side_door", "#d9d8c8", 0.6, 0),
    "bronze": ("metal", "dickson_bronze", "#6b4a2c", 0.45, 0.6),
    "brown_letter": ("metal", "dickson_letter", "#8a5a34", 0.6, 0.2),
    "step": ("concrete", "dickson_entrance_floor", "#b7ab9a", 0.9, 0),
    "lamp": ("metal", "dickson_lamp", "#e6e6e0", 0.5, 0),
    "lamp_glass": ("glass", "lamp_lens", "#e9e3d2", 0.3, 0),
    # the roofs
    "west_edge": ("metal", "dickson_west_edge", "#3f362e", 0.5, 0.2),
    "east_edge": ("metal", "dickson_east_edge", "#7d6c5a", 0.5, 0.2),
    "west_roof": ("rubber", "dickson_west_roof", "#4b4b52", 0.95, 0),
    "east_roof": ("rubber", "dickson_east_roof", "#3b3d42", 0.95, 0),
    "pad": ("concrete", "dickson_pad", "#bfb298", 0.9, 0),
    "box": ("metal", "dickson_roof_box", "#9ba5a1", 0.5, 0.3),
    "box_roof": ("metal", "dickson_box_roof", "#aab4b8", 0.45, 0.3),
    "vent": ("metal", "dickson_vent", "#d5dad8", 0.45, 0.2),
    "hatch": ("metal", "dickson_roof_hatch", "#8a4a3c", 0.7, 0),
    "curb": ("metal", "dickson_box_curb", "#293036", 0.7, 0.1),
}
