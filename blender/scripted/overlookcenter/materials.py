"""What the Overlook Corporate Center is made of: {key: (kind, name, colour, roughness, metal)}. The
colours are medians of the photographs, evened out for their light."""

MATERIALS = {
    "wall": ("concrete", "overlook_band", "#c9b296", 0.9, 0),
    "paving": ("concrete", "overlook_terrace", "#b9b3a6", 0.92, 0),
    "joint": ("concrete", "overlook_joint", "#6d6253", 0.95, 0),
    "frame": ("metal", "overlook_bronze", "#211d1f", 0.5, 0.2),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "lobby": ("glass", "overlook_lobby", "#33424a", 0.12, 0),
    "blind": ("glass", "overlook_blind", "#8ea49e", 0.2, 0),
    "mirror": ("glass", "overlook_mirror", "#1a2446", 0.1, 0.25),
    "line": ("metal", "overlook_gasket", "#11131f", 0.7, 0),
    "green": ("metal", "overlook_standing_seam", "#276252", 0.5, 0.15),
    "fascia": ("metal", "overlook_fascia", "#1f5143", 0.5, 0.15),
    "soffit": ("plaster", "overlook_soffit", "#cbb389", 0.85, 0),
    "deck": ("rubber", "overlook_ballast", "#6e594d", 0.95, 0),
    "white": ("rubber", "overlook_membrane", "#e4e2da", 0.85, 0),
    "louvre": ("metal", "overlook_louvre", "#e2dfd4", 0.6, 0.1),
    "dark": ("metal", "overlook_shadow", "#2a2a2b", 0.9, 0),
    "steel": ("metal", "overlook_steel", "#8d8f90", 0.55, 0.3),
    "skylight": ("glass", "overlook_skylight", "#4a5a60", 0.15, 0),
}
