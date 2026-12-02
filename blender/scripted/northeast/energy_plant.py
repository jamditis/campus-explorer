"""Street elevations of the larger District Energy Plant on Yogi Berra Drive."""

import math

import geom
import kit
import massing


def _hood(builder, point, start, end, low, high, red, seam):
    """Standing-seam hood leaning out from the tall parapet over the street."""
    reach = -1.22
    outer = [(start, low, reach), (end, low, reach), (end, high, 0), (start, high, 0)]
    front = [point(*q) for q in outer]
    back = [point(x, z - 0.075, y) for x, z, y in outer]
    builder.faces(front + back, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1),
                                 (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], red)  # fmt: skip
    count = math.ceil((end - start) / 0.41)
    for i in range(1, count):
        s = start + (end - start) * i / count
        a, b = point(s, low + 0.01, reach - 0.018), point(s, high - 0.05, -0.035)
        builder.beam(a, b, 0.022, 0.025, seam)


def _relief(builder, point, start, end, sill, crown, material):
    """Shallow arch moulding on the wall behind the segmented hoods."""
    arch = massing.arch_curve(start, end, crown)
    edge = [(start, sill), *arch, (end, sill)]
    for (sa, za), (sb, zb) in zip(edge[:-1], edge[1:], strict=True):
        builder.beam(point(sa, za, -0.026), point(sb, zb, -0.026), 0.10, 0.075, material)


def _vent(builder, point, center, bottom, dark, steel):
    """Shallow louvred panels seen at grade under the long front elevation."""
    lo, hi = center - 0.80, center + 0.80
    z1 = bottom + 0.80
    corners = [point(lo, bottom, -0.029), point(hi, bottom, -0.029),
               point(hi, z1, -0.029), point(lo, z1, -0.029)]  # fmt: skip
    builder.faces(corners, [(0, 1, 2, 3)], dark)
    for i in range(1, 8):
        z = bottom + i * 0.10
        builder.beam(point(lo, z, -0.065), point(hi, z, -0.065), 0.045, 0.045, steel)


def build(plan, name):
    ring = geom.expand(plan["ring"], True)
    deck, high = plan["deck"], plan["top"]
    builder = kit.Builder(name)
    wall = kit.mat("concrete", "Energy_plant_wall", kit.srgb("#d9d6ce"), rough=0.89)
    relief = kit.mat("concrete", "Energy_plant_wall_relief", kit.srgb("#e2dfd4"), rough=0.83)
    roof = kit.mat("concrete", "Energy_plant_roof", kit.srgb("#e6e6dc"), rough=0.82)
    red = kit.mat("metal", "Energy_plant_eaves", kit.srgb("#a34b41"), rough=0.49, metal=0.12)
    seam = kit.mat("metal", "Energy_plant_eave_seam", kit.srgb("#864039"), rough=0.54, metal=0.12)
    plinth = kit.mat("concrete", "Energy_plant_wall_base", kit.srgb("#ada998"), rough=0.87)
    dark = kit.mat("metal", "Energy_plant_vent_backs", kit.srgb("#494a44"), rough=0.80)
    steel = kit.mat("metal", "Energy_plant_louvres", kit.srgb("#b0ada1"), rough=0.63)

    inside = geom.offset(ring, 0.23, True)
    builder.prism(ring, plan["base"], plan["wall_datum"], plinth, top=False)
    builder.prism(ring, plan["wall_datum"], deck, wall, top=False)
    builder.prism(inside, deck - 0.16, deck, roof)
    for i, (a, b) in enumerate(zip(ring, [*ring[1:], ring[0]], strict=True)):
        ra, rb = inside[i], inside[(i + 1) % len(ring)]
        parapet = [a, b, rb, ra]
        builder.prism(parapet, deck, high - 0.06, wall, top=False)
        builder.prism(parapet, high - 0.06, high, red)
        count = plan["hoods"][i]
        if not count:
            continue
        length = math.dist(a, b)
        dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length

        def point(s, z, depth, a=a, dx=dx, dy=dy):
            return a[0] + s * dx - depth * dy, a[1] + s * dy + depth * dx, z

        margin = 0.48
        step = (length - 2 * margin) / count
        for j in range(count):
            at = margin + j * step
            _hood(builder, point, at + 0.15, at + step - 0.15, plan["hood_eave"], high - 0.07,
                  red, seam)  # fmt: skip
            if i == 0:
                # The two shallow arch outlines divide each tall street-facing field visually.
                for k in (0.27, 0.73):
                    center = at + k * step
                    _relief(builder, point, center - 0.195 * step, center + 0.195 * step,
                            126.42, 135.5, relief)  # fmt: skip
                _vent(builder, point, at + 0.73 * step, 126.53, dark, steel)
        if i == 1:
            # The reverse photograph shows the broad loading door on this end.
            lo, hi = 0.59 * length - 1.65, 0.59 * length + 1.65
            door = [point(lo, 126.25, -0.026), point(hi, 126.25, -0.026),
                    point(hi, 129.55, -0.026), point(lo, 129.55, -0.026)]  # fmt: skip
            builder.faces(door, [(0, 1, 2, 3)], dark)

    model = builder.finish()
    model["tile"] = "energyplant"
    return [model]
