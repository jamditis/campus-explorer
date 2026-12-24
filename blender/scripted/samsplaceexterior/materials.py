"""What Sam's Place is made of: {key: (kind, name, colour, roughness, metal)}. Its stucco, tiles
and red metal are those of Machuga Heights, which it belongs to."""

from machugaheights.materials import MATERIALS as HEIGHTS

SAME = (
    *("wall", "void", "glass", "bronze", "grille", "letter", "lamp", "lamp_glass"),
    *("soffit", "coping", "red", "rail", "unit", "duct", "fan", "tile", "shade"),
)
MATERIALS = {key: HEIGHTS[key] for key in SAME} | {
    "band": ("concrete", "sams_sill_band", "#b3a994", 0.9, 0),
    "floor": ("concrete", "sams_arcade_floor", "#a89f90", 0.92, 0),
    "gravel": ("gravel", "sams_gravel_roof", "#9b8a6c", 0.95, 0),
    "door": ("metal", "sams_service_door", "#d9d1c2", 0.55, 0),
    "leaf": ("metal", "sams_door_leaf", "#cfc6b2", 0.5, 0.1),
    "louvre": ("metal", "sams_louvre", "#dcdcd8", 0.35, 0.4),
    "pipe": ("metal", "sams_gas_pipe", "#7d8184", 0.5, 0.4),
}
