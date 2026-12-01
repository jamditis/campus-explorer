"""Fixes on objects adopted from the main model for the College of Communication and Media
(blender/scripted/ccom/adopt.json, group key "fix": "ccom_adopt_fixes:apply").

Session 20261014y lowered the east band of the main model's CCOM by pulling vertices down to the
false eave at 143.1; faces of the soffit that reached from the south wall into that band were
stretched into long diagonals (one runs across the whole south facade). They are deleted here by
height: no sound soffit face lies below its eave band.

The main model's red hallway wall has an end pier (an object of its own) that rose past floor 2,
beside the double-height bay it had there; the scripted plan floors that bay (interior.json
SW_CCOM_F2_slab_old_bay_UNVERIFIED), so the pier is cut at the underside of that slab (CAP).
"""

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
