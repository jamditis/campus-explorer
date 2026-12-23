"""Fixes on objects adopted from the main model for the College of Communication and Media
(blender/scripted/ccom/adopt.json, group key "fix": "ccom_adopt_fixes:apply").

Session 20261014y lowered the east band of the main model's CCOM by pulling vertices down to the
false eave at 143.1; faces of the soffit that reached from the south wall into that band were
stretched into long diagonals (one runs across the whole south facade). They are deleted here by
height: no sound soffit face lies below its eave band.

The main model's red hallway wall has an end pier (an object of its own) that rose past floor 2,
beside the double-height bay it had there; the scripted plan floors that bay (interior.json
SW_CCOM_F2_slab_old_bay_UNVERIFIED), so the pier is cut at the underside of that slab (CAP).

The newsroom was drawn for a west wall 1.9 m in front of the real one (front.json); what of it
reached past the wall as it stands is pressed back to the wall's inner face (`indoors`). The south
corridor's floor and ceiling were drawn for a south wall 0.4 m further out (`indoors_south`).
"""

# the inner faces of the west and the south wall: a point on each and the horizontal direction into
# the building
WALL = ((-16.0915, 10.9041), (0.972617, -0.232415))
SOUTH = ((-26.3066, -14.3328), (0.232415, 0.972617))

# (source object name, world z after the group transform below which faces go, why)
LOW = [
    (
        "School of Communication and Media eave soffit + fascia + rafter",
        146.6,
        "stretched faces from the 20261014y collapse; sound soffit faces lie at 146.9 to 147.5",
    ),
]

# (source object name, world z after the group transform that no vertex may pass, why)
CAP = [
    (
        "NG 1F hallway S wall red W pier",
        141.45,
        "the red hallway wall's end pier (building u 10.0 to 11.1, its own object; the export "
        "joins it into the wall's node by material) rose to 144.90 beside the main model's "
        "double-height east bay; it ran through the plan's floor 2 slab over that bay (old_bay, "
        "141.45 to 141.85) and stood 3 m tall on floor 2 (#295 spot 9); the wall itself stops "
        "at 141.45, the slab's underside. UNVERIFIED: the pier's real top is not measured; it is "
        "taken to stop where the wall it ends does, under the plan's (also UNVERIFIED) slab",
    ),
]


def low_faces(centroids, below):
    """Indices of the face centroids (x, y, z) that lie below `below`."""
    return [i for i, c in enumerate(centroids) if c[2] < below]


def capped(zs, top):
    """Heights `zs` with every one over `top` brought down to it."""
    return [min(z, top) for z in zs]


def pressed(points, wall=WALL):
    """Places (x, y, z) with every one before the wall's inner face moved straight onto it."""
    (x0, y0), (a, b) = wall
    out = []
    for x, y, z in points:
        d = min((x - x0) * a + (y - y0) * b, 0.0)
        out.append((x - d * a, y - d * b, z))
    return out


def indoors(objects, _collection):
    return _press(objects, WALL)


def indoors_south(objects, _collection):
    return _press(objects, SOUTH)


def _press(objects, wall):
    """Press what reaches past the wall back onto its inner face and drop the faces that are left
    without an area or lie in the wall's face."""
    import bmesh
    from mathutils import Vector

    (x0, y0), (a, b) = wall
    for name, ob in objects.items():
        if ob.type != "MESH":
            continue
        _plain(ob)
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        mw, bm = ob.matrix_world, bmesh.new()
        inv = mw.inverted()
        bm.from_mesh(ob.data)
        world = [tuple(mw @ v.co) for v in bm.verts]
        new, moved = pressed(world, wall), set()
        for v, w, n in zip(bm.verts, world, new, strict=True):
            if n != w:
                v.co = inv @ Vector(n)
                moved.add(v)
        flat = []
        for f in bm.faces:
            at = [mw @ v.co for v in f.verts]
            on = all(abs((p.x - x0) * a + (p.y - y0) * b) < 1e-4 for p in at)
            if moved.intersection(f.verts) and (on or f.calc_area() < 1e-8):
                flat.append(f)
        bmesh.ops.delete(bm, geom=flat, context="FACES")
        bm.to_mesh(ob.data)
        bm.free()
        if moved:
            print(f"ccom fix: {name}: {len(moved)} vertices pressed back, {len(flat)} faces gone")
    return []


def _plain(ob):
    """Make `ob` a plain mesh of what its modifiers give, so the edit is the one the export sees."""
    import bpy

    if not len(ob.modifiers):
        return
    vl = bpy.context.view_layer
    for o in vl.objects.selected:
        o.select_set(False)
    ob.select_set(True)
    vl.objects.active = ob
    with bpy.context.temp_override(active_object=ob, selected_objects=[ob], object=ob):
        bpy.ops.object.convert(target="MESH")
    ob.select_set(False)


def apply(objects, collection):
    import bmesh

    for name, below, _why in LOW:
        ob = objects.get(name)
        if ob is None or ob.type != "MESH":
            continue
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        mw = ob.matrix_world
        cents = [tuple(mw @ f.calc_center_median()) for f in bm.faces]
        faces = list(bm.faces)
        gone = [faces[i] for i in low_faces(cents, below)]
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        bm.to_mesh(ob.data)
        bm.free()
        print(f"ccom fix: {name}: {len(gone)} stretched faces removed")
    for name, top, _why in CAP:
        ob = objects.get(name)
        if ob is None or ob.type != "MESH":
            continue
        _plain(ob)
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        mw = ob.matrix_world
        inv = mw.inverted()
        world = [mw @ v.co for v in ob.data.vertices]
        moved = 0
        for v, w, z in zip(ob.data.vertices, world, capped([w.z for w in world], top), strict=True):
            if z < w.z:
                w.z = z
                v.co = inv @ w
                moved += 1
        ob.data.update()
        print(f"ccom fix: {name}: {moved} vertices brought down to {top}")
    return []
