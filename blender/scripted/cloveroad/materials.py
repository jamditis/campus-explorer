"""What the university's buildings on Clove Road are made of: {key: (kind, name, colour, roughness,
metal)}. Colours are medians of the photographs of 2016 and of the aerials of 2023, evened out for
their light."""

MATERIALS = {
    "wall": ("metal", "clove_panel", "#e4e0d6", 0.6, 0.05),
    "white": ("metal", "clove_white", "#e9e8e3", 0.5, 0.1),
    "red_roof": ("metal", "clove_red_roof", "#874241", 0.5, 0.15),
    "gray_roof": ("metal", "clove_gray_roof", "#a5a39b", 0.5, 0.2),
    "trim": ("metal", "clove_dark_red", "#63282b", 0.45, 0.15),
    "door": ("metal", "clove_red_door", "#a02431", 0.5, 0.1),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "membrane": ("rubber", "clove_membrane", "#e6e4dd", 0.85, 0),
    "unit": ("metal", "clove_unit", "#c4c5c2", 0.5, 0.3),
    "flue": ("metal", "clove_flue", "#4d443e", 0.7, 0.2),
    "steel": ("metal", "clove_steel", "#c9cbcb", 0.3, 0.8),
    "dark": ("metal", "clove_shadow", "#2b2b2c", 0.9, 0),
    "concrete": ("concrete", "clove_step", "#c3bdae", 0.92, 0),
    "rail": ("metal", "clove_rail", "#1b1b1d", 0.45, 0.4),
    "letters": ("metal", "clove_letters", "#2c2a2c", 0.4, 0.4),
    "lamp": ("glass", "lamp_frosted", "#e8e6df", 0.4, 0),
    "alarm": ("plastic", "clove_alarm", "#b3202a", 0.5, 0),
    "bollard_red": ("paint", "clove_bollard_red", "#a8262d", 0.6, 0),
}
