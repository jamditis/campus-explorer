"""What the President's House and its garage are made of: {key: (kind, name, colour, roughness,
metal)}."""

# the roofs are medians of the aerials of 2012 to 2025 beside the drive; white gables, chimney and
# boards show in the aerials of 2007, 2012 and 2015
MATERIALS = {
    "wall": ("plaster", "presidents_wall", "#e6e3da", 0.9, 0),
    "trim": ("plaster", "presidents_trim", "#f0eee6", 0.8, 0),
    "shingle": ("plaster", "presidents_shingle", "#7d6459", 0.95, 0),
    "glass": ("glass", "window", "#2b3640", 0.15, 0),
    "stone": ("concrete", "presidents_foot", "#8d887e", 0.9, 0),
    "door": ("metal", "presidents_door", "#4a4540", 0.6, 0),
    "dark": ("metal", "presidents_dark", "#2c2b29", 0.8, 0),
}
