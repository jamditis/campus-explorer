"""sbx-cesouth S04: the brick band at the foot of the Kasser Theater's east stair reads as one whole band.

Joe's photo of December 1, 2026 (joe-20261201-pm-kasser-entry-stairs) shows an unbroken red brick paver band along the
stair foot. In the model 98 of the band's 546 faces lay at or under the plaza paving (WS310) and its hole patches, so the
paving showed through in patches and the band looked broken. Every band vertex over paving is lifted to 12 mm above it
(never lowered).
"""
import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TAG = "FSOUTH04"
BAND = "WS311_Kasser_E_stair_foot_brick_band_straight_PH02_UNVERIFIED"
UNDER = [
    "WS310_Kasser_E_plaza_paving_over_lawn_PH02_ORTHO_UNVERIFIED",
    "WS311_Kasser_E_stair_foot_slab_hole_patch_UNVERIFIED",
]
LIFT = 0.012


def main():
    band = bpy.data.objects.get(BAND)
    if band is None:
        raise SystemExit(f"{TAG} missing {BAND}")
    bm = bmesh.new()
    for n in UNDER:
        o = bpy.data.objects.get(n)
        if o is None:
            raise SystemExit(f"{TAG} missing {n}")
        t = bmesh.new()
        t.from_mesh(o.data)
        t.transform(o.matrix_world)
        me = bpy.data.meshes.new("s04_tmp")
        t.to_mesh(me)
        t.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    if band.data.users > 1:
        band.data = band.data.copy()
    mw, inv = band.matrix_world, band.matrix_world.inverted()
    moved = 0
    for v in band.data.vertices:
        w = mw @ v.co
        h = tree.ray_cast(Vector((w.x, w.y, w.z + 1.0)), Vector((0, 0, -1)), 2.0)
        if h[0] is not None and w.z < h[0].z + LIFT:
            v.co = inv @ Vector((w.x, w.y, h[0].z + LIFT))
            moved += 1
    # a face whose middle still dips under a hump in the paving: raise its corners by the shortfall
    for p in band.data.polygons:
        c = mw @ p.center
        h = tree.ray_cast(Vector((c.x, c.y, c.z + 1.0)), Vector((0, 0, -1)), 2.0)
        if h[0] is not None and c.z < h[0].z + LIFT / 2:
            dz = h[0].z + LIFT - c.z
            for i in p.vertices:
                w = mw @ band.data.vertices[i].co
                band.data.vertices[i].co = inv @ Vector((w.x, w.y, w.z + dz))
            moved += 1
    band.data.update()
    print(f"{TAG} band clear of the paving: {moved} vertex and face lifts to {LIFT * 1000:.0f} mm")


main()
