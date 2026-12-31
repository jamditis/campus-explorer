"""What the three places below Overlook Terrace are made of: {key: (kind, name, colour, roughness,
metal)}. Colours are read off the owner's photographs of 27 December 2026, taken under a grey sky
and through a car window, and made lighter by eye: UNVERIFIED."""

MATERIALS = {
    # Li's Hot Pot & BBQ
    "red_wall": ("plaster", "hotpot_red_wall", "#92282a", 0.85, 0),
    "yellow": ("metal", "hotpot_yellow_roof", "#dcb03a", 0.5, 0.1),
    "stone": ("concrete", "hotpot_stone_base", "#8f877a", 0.95, 0),
    "dark_deck": ("rubber", "roadside_dark_roof", "#3f4345", 0.95, 0),
    "tan": ("metal", "hotpot_tan_screen", "#b9a682", 0.8, 0),
    # McDonald's
    "brick": ("brick", "burger_brown_brick", "#7f4d3c", 0.9, 0),
    "pale_stone": ("brick", "burger_pale_stone", "#cbc6bc", 0.9, 0),
    "gold": ("metal", "burger_gold_beam", "#e2a324", 0.5, 0.1),
    "arch": ("plastic", "burger_golden_arch", "#f5bb1f", 0.45, 0),
    "stripe": ("plastic", "burger_awning_stripe", "#f2b22c", 0.6, 0),
    "cream": ("plastic", "burger_awning_cream", "#f3ebd2", 0.6, 0),
    "sign_red": ("plastic", "burger_sign_red", "#b01f2a", 0.5, 0),
    "sign_white": ("plastic", "burger_lit_letters", "#efeeea", 0.5, 0),  # lit at night, UNVERIFIED
    "pale_deck": ("rubber", "roadside_pale_roof", "#a9aca3", 0.95, 0),
    # the Exxon station and its shop
    "grey_wall": ("plaster", "station_grey_siding", "#4b4f54", 0.85, 0),
    "red_roof": ("metal", "station_red_roof", "#b8443d", 0.5, 0.1),
    "canopy_deck": ("rubber", "station_canopy_roof", "#8a5145", 0.95, 0),
    "letter_red": ("plastic", "station_red_letters", "#d0202e", 0.45, 0),
    "tiger": ("plastic", "station_orange_disc", "#d9772b", 0.5, 0),
    # what the lamps under its roof light at night, and its lit boards (viewer/lamp-math.js `LIT`):
    # the names with `station_lit`; colours read off three photographs taken at night
    # over the pumps; the viewer lights it by day too (viewer/lamp-math.js `groundLit`)
    "station_ceiling": ("metal", "station_lit_ceiling", "#e4e5e3", 0.5, 0.05),
    "station_white": ("metal", "station_lit_white", "#e4e5e3", 0.5, 0.05),
    "station_red": ("plastic", "station_lit_red", "#d5202f", 0.45, 0),
    "station_blue": ("plastic", "station_lit_blue", "#2348b8", 0.45, 0),
    "station_pale_blue": ("plastic", "station_lit_pale_blue", "#a9bfe0", 0.45, 0),
    "station_orange": ("plastic", "station_lit_board_orange", "#e07a28", 0.5, 0),
    "station_green": ("plastic", "station_lit_board_green", "#2f8f4e", 0.5, 0),
    "station_bright": ("plastic", "station_lit_board_white", "#f0f0ee", 0.5, 0),
    "station_lamp": ("plastic", "lamp_canopy_lens", "#f4f3ee", 0.3, 0),
    # all of them
    "white": ("metal", "roadside_white_metal", "#e6e5e0", 0.5, 0.05),
    "pale": ("metal", "roadside_pale_metal", "#bfc2c0", 0.5, 0.15),
    "dark": ("metal", "roadside_dark_metal", "#2d3033", 0.6, 0.15),
    "concrete": ("concrete", "roadside_concrete", "#b7b2a6", 0.95, 0),
    "unit": ("metal", "service_roof_unit", "#cbccc4", 0.6, 0.1),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
}
