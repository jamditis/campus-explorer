"""What Sinatra Hall is made of: {key: (kind, name, colour, roughness, metal)}. The colours are
medians of the photographs, evened out for their light; the grey is the base's share of the cream
wall beside it, four fifths in the photographs of 2016 and 2023."""

MATERIALS = {
    "wall": ("plaster", "kasser_wall", "#e6dfd1", 0.91, 0),
    "trim": ("plaster", "sinatra_trim", "#ebe6db", 0.9, 0),
    "grey": ("plaster", "sinatra_grey", "#b6b1a9", 0.92, 0),
    "footing": ("concrete", "sinatra_footing", "#8f7a66", 0.95, 0),
    "white": ("plaster", "sinatra_white", "#eeece5", 0.8, 0),
    "bronze": ("metal", "sinatra_bronze", "#2b2727", 0.6, 0.1),
    "column": ("metal", "sinatra_column", "#3f3937", 0.75, 0),
    "door": ("metal", "sinatra_door", "#565a64", 0.55, 0.1),
    "slat": ("metal", "sinatra_louvre", "#6b5b51", 0.6, 0.1),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "soffit": ("metal", "sinatra_soffit", "#262326", 0.7, 0),
    "red": ("metal", "sinatra_standing_seam", "#8e3b3e", 0.5, 0.1),
    "clamp": ("metal", "sinatra_standing_seam", "#8e3b3e", 0.5, 0.1),
    "roof": ("rubber", "sinatra_membrane", "#46454a", 0.92, 0),
    "rust": ("metal", "sinatra_boot", "#6e4a33", 0.85, 0),
    "steel": ("metal", "sinatra_steel", "#b4b7b9", 0.45, 0.4),
    "vent": ("metal", "sinatra_vent", "#dcdad6", 0.6, 0),
    "letter": ("metal", "sinatra_letter", "#17171a", 0.8, 0),
    "opal": ("glass", "lamp_lens", "#f0dcb0", 0.3, 0),
    "alarm": ("plastic", "sinatra_alarm", "#852a33", 0.5, 0),
}
