"""What Freeman Hall is made of: {key: (kind, name, colour, roughness, metal)}. The colours are
medians of the photographs of 2026 (in the shade and in the sun) and October 2024, taken against the
door's aluminium in the same light; for brick the viewer's own warm tint is taken out."""

MATERIALS = {
    # the walls
    "brick": ("brick", "freeman_tan_brick", "#bcaa82", 0.9, 0),
    "frame": ("metal", "freeman_frame", "#c0c2bf", 0.5, 0.1),
    "white_frame": ("metal", "freeman_white_frame", "#e3e4e0", 0.5, 0),
    "panel": ("metal", "freeman_red_panel", "#8a1d14", 0.5, 0),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "blind": ("plaster", "freeman_blind", "#bdb59b", 0.6, 0),
    "band": ("plaster", "freeman_pale_pane", "#85888a", 0.5, 0),
    "red_door": ("metal", "freeman_red_door", "#6f2028", 0.55, 0),
    "white_door": ("metal", "freeman_white_door", "#dfe1de", 0.5, 0),
    "silver": ("metal", "freeman_silver_door", "#c0c4c6", 0.45, 0.2),
    "dark": ("metal", "freeman_dark", "#25272a", 0.6, 0),
    "sill": ("concrete", "freeman_sill", "#b5ab99", 0.9, 0),
    "grey_box": ("metal", "freeman_grey_box", "#aeb6bd", 0.5, 0),
    "alarm": ("metal", "freeman_alarm", "#a01f1c", 0.5, 0),
    "brown": ("metal", "freeman_brown_lamp", "#5a4838", 0.6, 0),
    "tan_pipe": ("metal", "freeman_tan_pipe", "#cfc7ae", 0.6, 0),
    "lamp_glass": ("glass", "lamp_lens", "#e9e3d2", 0.3, 0),
    # the roofs
    "fascia": ("metal", "freeman_fascia", "#8b9294", 0.5, 0.2),
    "fascia_light": ("metal", "freeman_fascia_light", "#b3babc", 0.5, 0.2),
    "white_edge": ("metal", "freeman_white_edge", "#dcdddb", 0.5, 0),
    "soffit": ("plaster", "freeman_soffit", "#c5bda8", 0.9, 0),
    "roof": ("rubber", "freeman_roof", "#4a474c", 0.95, 0),
    "pads": ("rubber", "freeman_walk_pads", "#38363a", 0.95, 0),
    "white_roof": ("rubber", "freeman_white_roof", "#d6d6d2", 0.9, 0),
    "painted": ("brick", "freeman_painted_brick", "#d3c4a6", 0.8, 0),
    "antenna": ("metal", "freeman_antenna", "#9fb3b4", 0.5, 0),
    "cream": ("metal", "freeman_penthouse", "#d3c4a6", 0.7, 0),
    "steel": ("metal", "freeman_galvanised", "#9da3a6", 0.45, 0.4),
    "rust": ("metal", "freeman_rusty_beam", "#7a4f32", 0.8, 0.1),
    "white": ("metal", "freeman_white_cabinet", "#dedfdc", 0.5, 0),
    "duct": ("metal", "freeman_duct", "#c0c2c0", 0.5, 0.1),
    "skylight": ("plaster", "freeman_skylight", "#c3cacc", 0.4, 0),
}
