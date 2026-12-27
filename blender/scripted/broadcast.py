"""What stands on the desks of a radio or podcast studio: microphones on booms, a mixer, the
desk of a radio host with guests before it. Boxes for fitout.py. Pure Python (no bpy).

Shapes and colours from the university's photograph of its radio studio (Broadcast and Media
Operations, rental spaces page; reference only, not in this repository); sizes by eye.
"""

TOP, EDGE, TAN = "#8d8f93", "#222428", "#b9a67c"
ARM, BLACK, SCREEN = "#a8782f", "#1d1e21", "#1a2333"
DARK = ("faders", "plastic", BLACK)


def microphone(f, z=0.73):
    """A microphone on a boom for someone who sits at the edge `f` stands on and looks along it."""
    arm = ("arms", "metal", ARM)
    return [
        f.box(0.17, 0.20, 0.36, 0.39, z, 1.17, *arm),
        f.box(0.17, 0.20, 0.03, 0.39, 1.17, 1.195, *arm),
        f.box(-0.02, 0.20, 0.02, 0.045, 1.17, 1.195, *arm),
        f.box(-0.03, 0.03, 0.0, 0.065, 1.02, 1.19, "mics", "plastic", BLACK),
    ]


def mixer(f, w=0.9, z=0.73):
    """A sloped board of faders, its low edge to the sitter."""
    out = [f.box(-w / 2, w / 2, 0.0, 0.42, z, z + 0.05, "console", "plastic", TAN)]
    out.append(f.box(-w / 2, w / 2, 0.26, 0.42, z + 0.05, z + 0.08, "console", "plastic", TAN))
    n = round(w / 0.09)
    for i in range(n):
        s = (i - (n - 1) / 2) * w / n
        out.append(f.box(s - 0.012, s + 0.012, 0.04, 0.2, z + 0.05, z + 0.056, *DARK))
    return out


def _screen(f, z=0.73, w=0.5):
    return [
        f.box(-w / 2, w / 2, 0.0, 0.03, z + 0.09, z + 0.38, "screens", "paint", SCREEN),
        f.box(-0.1, 0.1, -0.04, 0.08, z, z + 0.02, *DARK),
        f.box(-0.02, 0.02, 0.03, 0.05, z, z + 0.2, *DARK),
    ]


def radio_desk(f, e, chair):
    """The host sits before the mixer in the corner of an L; `guests` sit across the desk and look
    back. `width`, `depth`: the desk; `side`: how far the L's other arm, on the host's left, runs
    back past the host. `chair`: makes a chair for a frame."""
    w, deep, side = e.get("width", 2.6), e.get("depth", 0.85), e.get("side", 1.3)
    top, foot = ("studio_top", "plastic", TOP), ("studio_edge", "plastic", EDGE)
    left = -w / 2
    out = [
        f.box(left, w / 2, 0.0, deep, 0.69, 0.73, *top),
        f.box(left + 0.05, w / 2 - 0.05, deep - 0.2, deep - 0.16, 0.0, 0.69, *foot),
        f.box(w / 2 - 0.1, w / 2 - 0.06, 0.08, deep - 0.2, 0.0, 0.69, *foot),
        f.box(left, left + 0.6, -side, 0.0, 0.69, 0.73, *top),
        f.box(left + 0.05, left + 0.55, -side + 0.05, -side + 0.5, 0.0, 0.69, *foot),
        f.box(left + 0.12, left + 0.48, -0.75, -0.15, 0.73, 0.80, *DARK),
    ]
    out += mixer(f.moved(0.0, 0.1))
    out += _screen(f.moved(-0.78, 0.5, 20.0)) + _screen(f.moved(0.78, 0.5, -20.0))
    out += microphone(f.moved(0.0, 0.0)) + chair(f.moved(0.0, -0.3))
    n = e.get("guests", 3)
    room = w - 0.7  # the L's corner stays free
    for i in range(n):
        g = f.moved(w / 2 - room * (i + 0.5) / n, deep, 180.0)
        out += microphone(g) + chair(g.moved(0.0, -0.24))
    return out
