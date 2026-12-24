"""What the Great Notch Yard House is made of: {key: (kind, name, colour, roughness, metal)}. The
colours are read from the drone photograph of 2016 and the aerial photographs of 2020 and 2023."""

MATERIALS = {
    "brick": ("brick", "yard_house_brick", "#b98352", 0.9, 0),
    "band": ("brick", "yard_house_pale_band", "#d8ccb0", 0.9, 0),
    "red": ("metal", "yard_house_roof", "#87393d", 0.5, 0.15),
    "trim": ("metal", "yard_house_edge", "#5c2529", 0.5, 0.15),
    "soffit": ("metal", "yard_house_soffit", "#d5cdbb", 0.7, 0),
    "frame": ("metal", "yard_house_frame", "#3a332f", 0.5, 0.2),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "door": ("metal", "yard_house_door", "#5c4a40", 0.5, 0.1),
    "cabinet": ("metal", "yard_house_cabinet", "#93a596", 0.6, 0.1),
    "vent": ("metal", "yard_house_vent", "#e6e4de", 0.5, 0.1),
    "concrete": ("concrete", "yard_house_foot", "#b9b2a3", 0.92, 0),
}
