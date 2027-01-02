"""What Blanton Hall is made of: {key: (kind, name, colour, roughness, metal)}. The colours are
medians of the photographs, evened out for their light; the viewer mixes concrete toward grey, so
its values are warmer than the picture."""

MATERIALS = {
    "concrete": ("concrete", "blanton_wall_concrete", "#b5a994", 0.92, 0),
    "band": ("concrete", "blanton_wall_band", "#bfb6a8", 0.92, 0),
    "walk": ("concrete", "blanton_walk_precast", "#b3a794", 0.96, 0),
    "block": ("brick", "blanton_square_block", "#7d644d", 0.92, 0),
    "panel": ("metal", "blanton_charcoal_panel", "#1f1e1f", 0.6, 0.1),
    "pale": ("concrete", "blanton_pale_panel", "#c4a893", 0.9, 0),
    "pink": ("metal", "blanton_brown_panel", "#77625d", 0.65, 0),
    "frame": ("metal", "blanton_bronze_frame", "#937c60", 0.55, 0.15),
    "groove": ("metal", "blanton_bronze_groove", "#4b4036", 0.6, 0.1),
    "screen": ("glass", "window_sash", "#55636e", 0.4, 0),
    "blind": ("plaster", "blanton_drawn_blind", "#a6ab97", 0.6, 0),
    "black": ("metal", "blanton_black_frame", "#1d1e20", 0.55, 0.1),
    "door": ("metal", "blanton_door", "#2b2c2f", 0.6, 0.1),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "soffit": ("concrete", "blanton_soffit", "#a89c89", 0.95, 0),
    "tile": ("plaster", "blanton_ceiling_tile", "#cfc8bc", 0.95, 0),
    "bar": ("metal", "blanton_ceiling_bar", "#ded8cb", 0.6, 0),
    "strip": ("glass", "lamp_lens", "#f0dcb0", 0.3, 0),
    "bronze": ("metal", "blanton_letter_bronze", "#94785f", 0.5, 0.25),
    "iron": ("metal", "blanton_letter_dark", "#1f1e1e", 0.55, 0.2),
    "roof": ("rubber", "blanton_roof_membrane", "#55565a", 0.94, 0),
    "deck": ("rubber", "blanton_white_roof", "#e0dfda", 0.92, 0),
    "white": ("metal", "blanton_eave", "#ddd8cc", 0.6, 0),
    "brown": ("metal", "blanton_clerestory", "#5b4c41", 0.7, 0),
    "rust": ("metal", "blanton_fan_hood", "#5a463c", 0.75, 0.1),
    "dark": ("metal", "blanton_fan_drum", "#33302f", 0.75, 0.1),
    "silver": ("metal", "blanton_duct_wrap", "#b3babf", 0.45, 0.4),
    "steel": ("metal", "blanton_galvanised", "#9a9ea0", 0.5, 0.5),
    "unit": ("metal", "blanton_roof_unit", "#adb1aa", 0.55, 0.1),
    "blue": ("plastic", "blanton_blue_light", "#2456b8", 0.4, 0),
    "red": ("plastic", "blanton_alarm_box", "#a3231f", 0.5, 0),
}
# letters that stand off their wall: they keep their depth, all others are drawn flat
RAISED = ("bronze", "iron")
