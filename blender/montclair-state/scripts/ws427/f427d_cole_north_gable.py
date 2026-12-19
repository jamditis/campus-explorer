"""sbx-cesouth S03: Susan A. Cole Hall's north addition gable reads as part of the Mission Revival building.

At eye level from the north quad the addition's gable was a huge blank stucco wall under a grey membrane roof with a
white rake board as thick as a plank. HMR Architects (the renovation's architects) describe the 2020 atrium as
incorporating "elements of the existing 1908 building's Mission Revival style", and the 1908 wings around it have red
clay tile roofs, deep eaves and dark red brackets (Joe's photo of December 1, 2026, joe-20261201-pm-cole-hall-cupola).
So, all UNVERIFIED (no photo of this face):
- the addition's two roof slopes take a red clay tile material (they were the grey LiDAR membrane);
- the pale rake board turns dark oxblood, as on the wings' eaves;
- oxblood brackets under both gable rakes, 1.3 m apart, like the wings' eave brackets;
- two arched windows flank the existing tall arched window, copies of it 6.5 m to each side.
"""
import math
import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TAG = "FSOUTH03"
ADD = "TZ_Cole_north_addition_UNVERIFIED"
RAKE = "COLE_add_rake_trim_bs"
WIN = "WS6_Cole_gable_arched_window_UNVERIFIED"
OX = "TW_Cole_oxblood_wood_UNVERIFIED"
ROOF_SLOT = "Roof_tile_or_membrane"
GABLE_SLOT = "COLE_stucco_plain_bq"


def need(name, coll):
    x = coll.get(name)
    if x is None:
        raise SystemExit(f"{TAG} missing: {name}")
    return x


def main():
    add = need(ADD, bpy.data.objects)
    rake = need(RAKE, bpy.data.objects)
    win = need(WIN, bpy.data.objects)
    ox = need(OX, bpy.data.materials)
    slots = [s.material.name if s.material else None for s in add.material_slots]
    if ROOF_SLOT not in slots or GABLE_SLOT not in slots:
        raise SystemExit(f"{TAG} {ADD} slots changed: {slots}")

    # 1. red clay tile on the addition's roof (this object's slot only; other roofs keep the shared material)
    tile = bpy.data.materials.get("S03_Cole_addition_roof_tile_clay_UNVERIFIED")
    if tile is None:
        tile = bpy.data.materials.new("S03_Cole_addition_roof_tile_clay_UNVERIFIED")
        tile.use_nodes = True
        bs = next(n for n in tile.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bs.inputs["Base Color"].default_value = (0.52, 0.2, 0.11, 1)
        bs.inputs["Roughness"].default_value = 0.75
        tile.diffuse_color = (0.52, 0.2, 0.11, 1)
    if add.data.users > 1:
        add.data = add.data.copy()
    add.data.materials[slots.index(ROOF_SLOT)] = tile

    # the gable wall: its plane gives the wall's outward normal and tangent
    mw = add.matrix_world
    gi = slots.index(GABLE_SLOT)
    gable = max((p for p in add.data.polygons if p.material_index == gi), key=lambda p: p.area)
    n = (mw.to_3x3() @ gable.normal).normalized()
    n = Vector((n.x, n.y, 0)).normalized()
    t = Vector((n.y, -n.x, 0))
    gv = [mw @ add.data.vertices[i].co for i in gable.vertices]
    p0 = gv[0]
    us = [(v - p0).dot(t) for v in gv]
    u0, u1 = min(us), max(us)
    zmax = max(v.z for v in gv)

    # 2. the rake board in dark oxblood, as on the wings' eaves (it read as a pale plank)
    for i in range(len(rake.data.materials)):
        rake.data.materials[i] = ox

    # 3. brackets under both rakes, found by casting up to the roof's underside just outside the wall
    bm = bmesh.new()
    bm.from_mesh(add.data)
    bm.transform(mw)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    bmb = bmesh.new()
    nb = 0
    um = (u0 + u1) / 2
    for side in (-1, 1):
        k = 0
        while True:
            u = um + side * (0.9 + 1.3 * k)
            if (side < 0 and u < u0 + 0.5) or (side > 0 and u > u1 - 0.5):
                break
            k += 1
            base = p0 + t * u + n * 0.3
            h = tree.ray_cast(Vector((base.x, base.y, 130.0)), Vector((0, 0, 1)), 40)
            if h[0] is None or h[0].z > zmax + 0.5:
                continue
            ztop = h[0].z - 0.01
            # an L-shaped bracket: a 0.55 m arm under the roof, a 0.35 m drop at the wall
            for (a0, a1, z0, z1) in ((0.0, 0.55, ztop - 0.16, ztop), (0.0, 0.14, ztop - 0.42, ztop - 0.16)):
                c = p0 + t * u
                corners = []
                for dz in (z0, z1):
                    for da in (a0, a1):
                        for dw in (-0.06, 0.06):
                            q = c + n * da + t * dw
                            corners.append(bmb.verts.new((q.x, q.y, dz)))
                bmesh.ops.convex_hull(bmb, input=corners)
            nb += 1
    me_b = bpy.data.meshes.new("S03_Cole_addition_gable_brackets_oxblood_UNVERIFIED")
    bmb.to_mesh(me_b)
    bmb.free()
    me_b.materials.append(ox)
    ob = bpy.data.objects.new("S03_Cole_addition_gable_brackets_oxblood_UNVERIFIED", me_b)
    for c in add.users_collection:
        c.objects.link(ob)

    # 4. two more arched windows, copies of the existing one along the wall
    made = 0
    for side, nm in ((-1, "W"), (1, "E")):
        name = f"S03_Cole_addition_gable_arched_window_{nm}_UNVERIFIED"
        if bpy.data.objects.get(name):
            raise SystemExit(f"{TAG} {name} already exists")
        cp = win.copy()
        cp.name = name
        cp.matrix_world.translation = win.matrix_world.translation + t * (6.5 * side)
        for c in win.users_collection:
            c.objects.link(cp)
        made += 1
    print(f"{TAG} roof tile slot set; rake board oxblood; {nb} brackets; {made} arched windows")


main()
