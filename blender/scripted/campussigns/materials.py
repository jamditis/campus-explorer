"""What the signs of the campus are made of: {key: (kind, name, colour, roughness, metal)}. Greys
and the three zone colours are those of the university's sign manual (2021); the older boards, the
blades and the walls are read in photographs."""

MATERIALS = {
    "panel": ("metal", "sign_iron", "#434341", 0.5, 0.2),
    "joint": ("metal", "sign_joint", "#2b2b2a", 0.6, 0.1),
    "base": ("metal", "sign_base", "#1b1b1b", 0.5, 0.2),
    "red": ("paint", "sign_red", "#c8202f", 0.5, 0),
    "green": ("paint", "sign_green", "#a2ad00", 0.5, 0),
    "gold": ("paint", "sign_gold", "#c9992b", 0.5, 0),
    "white": ("sign", "campus_letter_white", "#f4f4f1", 0.6, 0),
    "board": ("metal", "sign_old_board", "#4b555a", 0.55, 0.1),
    "post": ("metal", "sign_old_post", "#3e474b", 0.5, 0.3),
    "band": ("paint", "sign_old_band", "#7d2f36", 0.55, 0),
    "pole": ("metal", "sign_pole", "#3a3c3d", 0.4, 0.5),
    "blade": ("paint", "sign_blade", "#c4202e", 0.45, 0),
    "stucco": ("plaster", "sign_stucco", "#e9e5da", 0.92, 0),
    "cap": ("metal", "sign_cap", "#8c2632", 0.5, 0.2),
    "dark": ("metal", "campus_letter_dark", "#2a2622", 0.5, 0.2),
    "marquee": ("paint", "sign_marquee", "#b2333c", 0.5, 0),
    "screen": ("plastic", "sign_screen", "#eceeec", 0.5, 0),
    "plate": ("sign", "sign_plate_white", "#f1f1ee", 0.5, 0),
    "note": ("sign", "campus_letter_red", "#b9242f", 0.6, 0),
    "orange": ("sign", "sign_plate_orange", "#d9772b", 0.6, 0),
}
