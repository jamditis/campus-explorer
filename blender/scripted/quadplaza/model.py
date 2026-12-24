"""Flights of steps between two levels of the ground (court_steps.py): the Student Center Quad's
broad steps, and the flights of the campus core's walks."""

import court_steps
import ground
import kit


def build(plan, name):
    """Risers and treads as one mesh, in the concrete of the walks unless the plan gives a stone's
    `colour`."""
    upper, lower = court_steps.Field(plan["upper"]), court_steps.Field(plan["lower"])
    verts, quads, ends = court_steps.faces(plan, upper, lower)
    b = kit.Builder(name)
    # the ground's own concrete: the export would merge an equal material of its own with it and
    # keep this one's name, and the walk pass knows paving by its material's name
    concrete = kit.mat("concrete", "base", ground.COLOUR["concrete"], ground.ROUGH["concrete"])
    if hexc := plan.get("colour"):
        concrete = kit.mat("concrete", f"steps_{hexc[1:]}", kit.srgb(hexc), rough=0.85)
    b.faces(verts, quads, concrete)
    b.faces(verts, ends, concrete)
    # the faces are wound outward already; Blender's guess turns an open flight inside out
    return [b.finish(weld=0.0, recalc=False)]
