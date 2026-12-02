"""Red Hawk Diner exterior fitted to the surveyed main body and two projections."""

import math

import bpy
import kit


def _bounds(ring):
    xs, ys = zip(*ring, strict=True)
    return min(xs), max(xs), min(ys), max(ys)


def _ring(bounds, inset=0):
    x0, x1, y0, y1 = bounds
    return [(x0 + inset, y0 + inset), (x1 - inset, y0 + inset),
            (x1 - inset, y1 - inset), (x0 + inset, y1 - inset)]  # fmt: skip


def _band(builder, a, b, z0, z1, depth, material, outward=0.0):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    nx, ny = dy / length, -dx / length
    offset = outward - depth / 2
    builder.box(((a[0] + b[0]) / 2 + nx * offset, (a[1] + b[1]) / 2 + ny * offset,
                 (z0 + z1) / 2), (length, depth, z1 - z0), material,
                angle=math.degrees(math.atan2(dy, dx)))  # fmt: skip


def _windows(builder, a, b, sill, head, bays, chrome, glass):
    dx, dy = (b[0] - a[0]) / bays, (b[1] - a[1]) / bays
    length = math.hypot(dx, dy)
    for i in range(bays):
        start = (a[0] + i * dx, a[1] + i * dy)
        end = (start[0] + dx, start[1] + dy)
        margin = 0.12 / length
        lo = (start[0] + dx * margin, start[1] + dy * margin)
        hi = (end[0] - dx * margin, end[1] - dy * margin)
        _band(builder, start, lo, sill, head, 0.15, chrome, 0.02)
        _band(builder, hi, end, sill, head, 0.15, chrome, 0.02)
        _band(builder, lo, hi, sill, head, 0.03, glass, -0.075)


def _fascia(builder, bounds, low, high, deck, enamel, chrome, roof):
    # The visible outer eave curves in toward the surveyed flat white deck.
    radii = [math.pi * i / 16 for i in range(9)]
    profiles = [_ring(bounds, (1 - math.cos(t)) * 0.66) for t in radii]
    heights = [low + (high - low) * math.sin(t) for t in radii]
    for side in range(4):
        corners = (side, (side + 1) % 4)
        verts = [(*ring[k], h) for ring, h in zip(profiles, heights, strict=True) for k in corners]
        faces = [(i, i + 1, i + 3, i + 2) for i in range(0, len(verts) - 2, 2)]
        builder.faces(verts, faces, enamel, smooth=True)
    top = profiles[-1]
    for a, b in zip(top, [*top[1:], top[0]], strict=True):
        _band(builder, a, b, high - 0.05, high, 0.045, chrome, 0.015)
        _band(builder, a, b, deck, high - 0.05, 0.045, enamel)
    builder.prism(top, deck - 0.1, deck, roof)


def _lettering(x, y, z, ink, name):
    font = bpy.data.curves.new(name, "FONT")
    font.body = "RED HAWK\nDINER"
    font.align_x = "CENTER"
    font.align_y = "CENTER"
    font.size = 0.17
    font.extrude = 0.005
    font.resolution_u = 4
    source = bpy.data.objects.new(name, font)
    kit.collection().objects.link(source)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(source.evaluated_get(depsgraph))
    bpy.data.objects.remove(source, do_unlink=True)
    bpy.data.curves.remove(font)
    mesh.materials.append(ink)
    obj = bpy.data.objects.new(name, mesh)
    kit.collection().objects.link(obj)
    obj.location = x, y, z
    obj.rotation_euler.x = math.pi / 2
    return obj


def _entry_access(builder, bounds, threshold, plinth, steel):
    x0, x1, front, back = bounds
    center = (x0 + x1) / 2
    for i in range(3):
        depth = 0.31 * (3 - i)
        z = threshold - (2 - i) * 0.15
        builder.box((center, front - depth / 2, z - 0.40), (2.18, depth, 0.8), plinth)

    # The west ramp rises behind the planter to the landing at the front door.
    bottom, landing, near, far = x0 - 9.2, x0 - 1.3, back - 1.42, back - 0.12
    foot = 140.54
    ramp = [(bottom, near, foot), (landing, near, threshold),
            (landing, far, threshold), (bottom, far, foot)]  # fmt: skip
    verts = ramp + [(x, y, z - 0.16) for x, y, z in ramp]
    builder.faces(verts, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1),
                          (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], plinth)  # fmt: skip
    for xa, xb, ya, yb in ((landing, x0, front - 0.62, far),
                           (x0, center - 1.09, front - 0.62, front)):  # fmt: skip
        builder.box(((xa + xb) / 2, (ya + yb) / 2, threshold - 0.18),
                    (xb - xa, yb - ya, 0.36), plinth)  # fmt: skip

    rail = [(bottom, near, foot), (landing, near, threshold),
            (landing, front - 0.59, threshold),
            (center - 1.09, front - 0.59, threshold)]  # fmt: skip
    for a, b in zip(rail[:-1], rail[1:], strict=True):
        builder.tube((a[0], a[1], a[2] + 0.92), (b[0], b[1], b[2] + 0.92), 0.025, steel)
        spans = math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / 1.4)
        for i in range(spans):
            x, y, z = (start + (end - start) * i / spans for start, end in zip(a, b, strict=True))
            builder.tube((x, y, z), (x, y, z + 0.92), 0.022, steel, sides=6)
    x, y, z = rail[-1]
    builder.tube((x, y, z), (x, y, z + 0.92), 0.022, steel, sides=6)


def build(plan, name):
    entry = plan["entry"]
    annex = plan["annex"]
    rx, ry, front, back = _bounds(entry["ring"])
    x0, x1, _, _ = _bounds(plan["ring"])
    _, _, annex_front, _ = _bounds(annex["ring"])
    main = x0, x1, back, annex_front
    rname = name.removesuffix("_UNVERIFIED")
    facade = kit.Builder(name)
    metal = kit.mat("metal", "Diner_chrome", kit.srgb("#b7c1c4"), rough=0.24, metal=0.68)
    enamel = kit.mat("paint", "Diner_red", kit.srgb("#b93737"), rough=0.38)
    roof = kit.mat("paint", "Diner_white_roof", kit.srgb("#dadada"), rough=0.72)
    accent = kit.mat("paint", "Diner_blue", kit.srgb("#25467c"), rough=0.35)
    glass = kit.mat("glass", "Diner_glazing", kit.srgb("#242f34"), rough=0.34, metal=0.12)
    plinth = kit.mat("concrete", "Diner_facade_plinth", kit.srgb("#8f8a81"), rough=0.88)
    annex_wall = kit.mat("paint", "Diner_annex", kit.srgb("#83858a"), rough=0.70)
    steel = kit.mat("metal", "Diner_rail", kit.srgb("#292d2f"), rough=0.62, metal=0.42)

    base, sill, head = plan["base"], 141.72, 143.11
    corners = _ring(main)
    south_west, south_east, north_east, north_west = corners
    for a, b, bays in (
        (south_west, (rx, back), 6), ((ry, back), south_east, 4),
        (south_east, north_east, 4), (north_east, north_west, 0),
        (north_west, south_west, 4),
    ):  # fmt: skip
        _band(facade, a, b, base, base + 0.48, 0.20, plinth)
        _band(facade, a, b, base + 0.48, sill, 0.15, enamel)
        for z in (base + 0.52, base + 0.61, sill - 0.17, sill - 0.08):
            _band(facade, a, b, z, z + 0.072, 0.04, metal, 0.026)
        if bays:
            _windows(facade, a, b, sill, head, bays, metal, glass)
        else:
            _band(facade, a, b, sill, head, 0.15, annex_wall)

    for a, b in zip(corners, [*corners[1:], corners[0]], strict=True):
        _band(facade, a, b, head, 143.56, 0.24, metal, 0.11)
        _band(facade, a, b, head + 0.08, head + 0.13, 0.04, enamel, 0.132)
        _band(facade, a, b, 143.48, 143.53, 0.04, accent, 0.132)
    _fascia(facade, main, 143.56, plan["top"], plan["deck"], enamel, metal, roof)

    annex_eave = annex["top"] - 0.09
    facade.prism(annex["ring"], base, annex_eave, annex_wall, top=False)
    facade.prism(annex["ring"], annex_eave, annex["top"], roof)

    middle = (rx + ry) / 2
    threshold = 140.87
    for a, b, bays in (
        ((rx, front), (middle - 1.0, front), 2),
        ((middle + 1.0, front), (ry, front), 2),
        ((ry, front), (ry, back), 2),
        ((rx, back), (rx, front), 2),
    ):
        _band(facade, a, b, base, threshold, 0.14, plinth)
        _band(facade, a, b, threshold, sill, 0.14, enamel)
        _windows(facade, a, b, sill, head, bays, metal, glass)
    _windows(facade, (middle - 1.0, front), (middle + 1.0, front), threshold, head, 2, metal, glass)
    for x in (middle - 0.18, middle + 0.18):
        facade.tube((x, front + 0.029, 141.65), (x, front + 0.029, 142.0), 0.023, metal)
    canopy_base = entry["top"] - 0.46
    for a, b in (((rx, front), (ry, front)), ((ry, front), (ry, back)), ((rx, back), (rx, front))):
        _band(facade, a, b, head, canopy_base, 0.18, enamel)
    facade.box((middle, (front + back) / 2, entry["top"] - 0.23),
               (ry - rx + 0.32, back - front + 0.28, 0.46), metal)  # fmt: skip
    for z, material in ((entry["top"] - 0.39, enamel), (entry["top"] - 0.10, accent)):
        _band(facade, (rx - 0.16, front - 0.14), (ry + 0.16, front - 0.14),
              z, z + 0.055, 0.045, material, 0.025)  # fmt: skip
    _entry_access(facade, (rx, ry, front, back), threshold, plinth, steel)

    # The round nameboard is attached to the raised rectangle above the glazed entry.
    sign_z = entry["top"] + 0.52
    facade.box((middle, front + 0.085, sign_z), (1.54, 0.19, 1.10), enamel)
    facade.tube((middle, front, sign_z), (middle, front - 0.045, sign_z), 0.49, metal, sides=28)
    facade.tube(
        (middle, front - 0.035, sign_z), (middle, front - 0.06, sign_z), 0.45, roof, sides=28
    )
    sign = _lettering(middle, front - 0.069, sign_z, accent, rname + "_sign_UNVERIFIED")
    # Keep the four curved fascia strips smooth along the bend and sharp at the corners.
    facade_ob = facade.finish(weld=0)
    objects = [facade_ob, sign]
    for ob in objects:
        ob["tile"] = "diner"
    return objects
