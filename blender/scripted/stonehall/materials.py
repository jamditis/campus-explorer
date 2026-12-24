"""What Stone Hall is made of: {key: (kind, name, colour, roughness, metal)}. The colours are read
in the photographs of 2016 and 2020, the terrace's in the aerial photograph of 2020, as the middle
tone of a patch in even light."""

MATERIALS = {
    "brick": ("brick", "stone_hall_white_brick", "#d9d7d1", 0.92, 0),
    "panel": ("plaster", "stone_hall_white_panel", "#dddbd5", 0.9, 0),
    "white": ("plaster", "stone_hall_white_paint", "#dfddd7", 0.9, 0),
    "joint": ("concrete", "stone_hall_joint", "#77746e", 0.95, 0),
    "membrane": ("concrete", "stone_hall_white_roof", "#d8d6d0", 0.88, 0),
    "gravel": ("concrete", "stone_hall_grey_roof", "#6d675e", 0.98, 0),
    "stoop": ("concrete", "stone_hall_stoop", "#a89f8f", 0.95, 0),
    "deck": ("wood", "stone_hall_terrace", "#86705a", 0.85, 0),
    "fascia": ("metal", "stone_hall_fascia", "#6e2024", 0.5, 0.1),
    "frame": ("metal", "stone_hall_frame", "#632024", 0.5, 0.1),
    "door": ("metal", "stone_hall_door", "#6b1f24", 0.5, 0.1),
    "dark_door": ("metal", "stone_hall_dark_door", "#4a4442", 0.55, 0.1),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "slot": ("metal", "stone_hall_vent_slot", "#1c1b1b", 0.9, 0),
    "vent": ("metal", "stone_hall_white_vent", "#d6d4cd", 0.6, 0.05),
    "box": ("metal", "stone_hall_meter_box", "#a7a9a8", 0.6, 0.1),
    "alarm": ("metal", "stone_hall_fire_alarm", "#9a2126", 0.5, 0.05),
    "pull": ("metal", "stone_hall_door_pull", "#c2beb4", 0.35, 0.5),
    "duct": ("metal", "stone_hall_duct", "#7f878d", 0.6, 0.2),
    "steel": ("metal", "stone_hall_roof_fan", "#a9abab", 0.45, 0.4),
    "globe": ("glass", "lamp_globe", "#efece2", 0.4, 0),
    "letter": ("metal", "russ_letter", "#2b2a2b", 0.5, 0.2),
    "iron": ("metal", "russ_black", "#1f1f20", 0.5, 0.3),
}
