"""What Bohn Hall is made of: {key: (kind, name, colour, roughness, metal)}. The colours are read
in the photographs of 2023 and 2026 as the middle tone of a patch in even light."""

MATERIALS = {
    "white": ("plaster", "bohn_white_paint", "#dedcd6", 0.92, 0),
    "brick": ("brick", "bohn_white_brick", "#dbd9d4", 0.92, 0),
    "joint": ("concrete", "bohn_joint", "#a9a69f", 0.95, 0),
    "roof": ("concrete", "bohn_white_roof", "#d5d3cd", 0.88, 0),
    "paving": ("concrete", "bohn_terrace", "#b4afa3", 0.95, 0),
    "soil": ("concrete", "bohn_planter_soil", "#57493b", 1.0, 0),
    "frame": ("metal", "bohn_frame", "#7d2e2a", 0.5, 0.1),
    "black": ("metal", "bohn_dark_frame", "#3a3734", 0.55, 0.15),
    "door": ("metal", "bohn_door", "#262627", 0.5, 0.15),
    "roller": ("metal", "bohn_roller_door", "#d2d0c9", 0.6, 0.05),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "skylight": ("glass", "bohn_skylight", "#8b948f", 0.3, 0),
    "letter": ("metal", "russ_letter", "#2b2a2b", 0.5, 0.2),
    "iron": ("metal", "russ_black", "#1f1f20", 0.5, 0.3),
    "globe": ("glass", "lamp_globe", "#efece2", 0.4, 0),
    "screen": ("metal", "bohn_plant_screen", "#d6d7d4", 0.55, 0.15),
    "steel": ("metal", "bohn_galvanised", "#8d9092", 0.5, 0.4),
    "dish": ("metal", "bohn_dish", "#e4e3de", 0.55, 0),
    "unit": ("metal", "bohn_roof_unit", "#cfcdc6", 0.6, 0.05),
    "green": ("metal", "bohn_windscreen_frame", "#2f5a4c", 0.55, 0.15),
    "net": ("metal", "bohn_windscreen_net", "#3f7263", 0.8, 0, 0.35),
    "red_sign": ("metal", "bohn_sign_red", "#8c2430", 0.5, 0.05),
    "sign": ("metal", "bohn_sign_grey", "#4d5153", 0.5, 0.05),
}
