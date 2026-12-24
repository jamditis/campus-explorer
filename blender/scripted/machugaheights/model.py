"""The outside of Machuga Heights as meshes: four residence halls, the tower between them,
what links them and what stands on their roofs. The four halls share one module."""

from facade import mesh
from facade.lines import frame

from . import annex, lean, rooftop, terrace, tower, wing
from .materials import MATERIALS

HALLS = ("gordon", "barton", "mills", "gibson")
LINKS = ("entrance", "eastlink")
PARTS = (
    {name: wing for name in HALLS}
    | {name: annex for name in LINKS}
    | {
        "tower": tower,
        "gibson_yard": annex,
        "barton_yard": annex,
        "courtyard": annex,
        "courtyard_roof": rooftop,
        "dock": lean,
        "dock_roof": rooftop,
        "court_wall": annex,
        "terrace": terrace,
    }
)
PARTS |= {f"{name}_roof": rooftop for name in (*HALLS, *LINKS)}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Machuga_Heights_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "machugaheights", join=True)
