"""What the Red Bulls field house is made of: {key: (kind, name, colour, roughness, metal)}."""

# colours: medians of the drone photographs of April 2023 and October 2024 in the light of the white
# grandstand beside the house
MATERIALS = {
    "wall": ("plaster", "kasser_wall", "#e6dfd1", 0.91, 0),
    "block": ("concrete", "red_bulls_base_block", "#c4ae94", 0.93, 0),
    "edge": ("metal", "red_bulls_edge", "#74332d", 0.55, 0.1),
    "deck": ("rubber", "red_bulls_white_roof", "#e2e0da", 0.9, 0),
    "screen": ("metal", "red_bulls_white_screen", "#e8e6e1", 0.5, 0.05),
    "unit": ("metal", "red_bulls_unit", "#c4c6c2", 0.6, 0.1),
    "dark": ("metal", "red_bulls_dark", "#2f3132", 0.6, 0.15),
    "tile": ("rooftile", "red_bulls_hood", "#7b3035", 0.75, 0),
    "post": ("metal", "red_bulls_post", "#4a2a28", 0.55, 0.1),
    "door": ("metal", "red_bulls_door", "#4a2a28", 0.55, 0.1),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "lens": ("glass", "lamp_lens", "#f3efe2", 0.3, 0),
}
