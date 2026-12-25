"""What the press box, its stairs, the mast beside it and the field house are made of: {key: (kind,
name, colour, roughness, metal)}, with a sixth value under 1 for what one sees through."""

# red and grey held against each other in a photograph in sunlight (February 2023) and one under a
# white sky (October 2025); steel, glass, planks and lamps are the campus's own
MATERIALS = {
    "red": ("metal", "pressbox_tower_red", "#ac382a", 0.6, 0.0),
    "grey": ("metal", "pressbox_panel", "#a2aaac", 0.6, 0.0),
    "door": ("metal", "pressbox_door", "#bd5a4c", 0.6, 0.0),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "steel": ("metal", "galvanised_steel", "#9aa1a4", 0.55, 0.8),
    "wire": ("metal", "chainlink_deck_zinc", "#a4a9ab", 0.5, 0.4, 0.38),
    "white": ("metal", "tv_mast_panel_antenna", "#d5d6d2", 0.6, 0.0),
    "housing": ("metal", "flood_housing", "#3a3c3f", 0.5, 0.5),
    "lens": ("glass", "flood_lens", "#e4e8ea", 0.1, 0),
    "slate": ("plaster", "fieldhouse_slate", "#525865", 0.85, 0.0),
    "maroon": ("metal", "fieldhouse_trim", "#5c2329", 0.6, 0.0),
    "roof": ("plaster", "fieldhouse_shingle", "#8b8781", 0.95, 0.0),
}
