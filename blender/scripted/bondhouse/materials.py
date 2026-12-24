"""What Bond House is made of: {key: (kind, name, colour, roughness, metal)}."""

# White and its shades from the photographs of 1978; brown, slate and the dark roof are medians of
# the aerials of 2020 and 2023, held against the white cornice in the same light
MATERIALS = {
    "wall": ("plaster", "bond_boards", "#e7e4da", 0.9, 0),
    "trim": ("plaster", "bond_trim", "#f0ede4", 0.8, 0),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "shutter": ("metal", "bond_shutter", "#25302b", 0.7, 0),
    "door": ("metal", "bond_door", "#3a2a20", 0.6, 0),
    "shingle": ("plaster", "bond_shingle", "#6f6259", 0.95, 0),
    "slate": ("concrete", "bond_slate", "#454a50", 0.8, 0),
    "membrane": ("concrete", "bond_flat_roof", "#4b5158", 0.9, 0),
    "tin": ("metal", "bond_porch_roof", "#d3d2cb", 0.6, 0),
    "lead": ("metal", "bond_bay_roof", "#8d9690", 0.7, 0),
    "floor": ("plaster", "bond_porch_floor", "#a5a29a", 0.85, 0),
    "stone": ("stone", "bond_stone", "#8a8378", 0.9, 0),
    "brick": ("plaster", "bond_chimney", "#d9d3c7", 0.9, 0),
    "dark": ("metal", "bond_dark", "#2c2b29", 0.8, 0),
    "iron": ("metal", "bond_iron", "#26282a", 0.55, 0.3),
}
