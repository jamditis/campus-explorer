"""What the service buildings are made of: {key: (kind, name, colour, roughness, metal)}."""

# colours: walls, piers and red band from two drone photographs of July 2017 (Cogeneration); roofs
# and what stands on them from the aerials of 2020 and 2023
MATERIALS = {
    "wall": ("plaster", "kasser_wall", "#e6dfd1", 0.91, 0),
    "coping": ("metal", "service_pale_coping", "#c9cac4", 0.55, 0.1),
    "police_deck": ("rubber", "service_police_roof", "#43484b", 0.94, 0),
    "maintenance_deck": ("rubber", "service_maintenance_roof", "#4e514e", 0.94, 0),
    "field_deck": ("rubber", "service_field_house_roof", "#85887a", 0.94, 0),
    "lean_deck": ("rubber", "service_lean_to_roof", "#5b6064", 0.94, 0),
    "plant_deck": ("rubber", "service_plant_roof", "#83715a", 0.94, 0),
    "annex_deck": ("rubber", "service_annex_roof", "#565046", 0.94, 0),
    "seam": ("rubber", "service_roof_seam", "#c4c6c1", 0.9, 0),
    "white": ("metal", "service_white_metal", "#e4e3dd", 0.55, 0.05),
    "unit": ("metal", "service_roof_unit", "#cbccc4", 0.6, 0.1),
    "dark": ("metal", "service_dark", "#35383a", 0.65, 0.1),
    "awning": ("plastic", "service_dark_awning", "#5a6063", 0.8, 0),
    "red": ("metal", "service_red_band", "#aa352a", 0.6, 0.05),
    "slot": ("metal", "service_dark_slot", "#39434b", 0.5, 0.15),
    "frame": ("metal", "service_door_frame", "#6d6f6e", 0.55, 0.1),
    "door": ("metal", "service_steel_door", "#85898a", 0.55, 0.1),
    "glass": ("glass", "greenhouse_pane", "#a9b4ae", 0.3, 0),
    "shade": ("plastic", "greenhouse_pale_shade", "#c9d1cb", 0.7, 0),
    "bar": ("metal", "greenhouse_bar", "#c3c7c4", 0.45, 0.2),
    "base": ("concrete", "greenhouse_base", "#b3aea3", 0.92, 0),
}
