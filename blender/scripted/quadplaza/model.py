"""The Student Center Quad's broad steps: the flight between its two levels (court_steps.py)."""

import court_steps
import ground
import kit


def build(plan, name):
    """Risers and treads as one mesh in the concrete of the plaza's walks."""
    upper, lower = court_steps.Field(plan["upper"]), court_steps.Field(plan["lower"])
    verts, quads, ends = court_steps.faces(plan, upper, lower)
    b = kit.Builder(name)
    # the ground's own concrete: the export would merge an equal material of its own with it and
    # keep this one's name, and the walk pass knows paving by its material's name
    concrete = kit.mat("concrete", "base", ground.COLOUR["concrete"], ground.ROUGH["concrete"])
    b.faces(verts, quads, concrete)
    b.faces(verts, ends, concrete)
    return [b.finish(weld=0.0)]
