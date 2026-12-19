# Feliciano entrance doors: close the door holes (sbx-cemid).
# In the viewer the north and east entrances of Feliciano were open holes into the hollow shell: lawn and the
# backs of the far walls showed through. The model had one-face dark panes there (Feliciano_entry_*_pane), but they
# sit in Buildings_context and reach no exported tile. This replaces them with a closed double door in each hole,
# in materials the tile already has (no new material, no new draw call): opaque dark storefront glass in a maroon
# frame like the windows. Door form UNVERIFIED (no close photo): a plain closed pair, the panes' own reading.
# The hole is found by casting rays at the wall around each old pane, so the door covers exactly the opening.
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

PANES = ("Feliciano_entry_N_pane_UNVERIFIED", "Feliciano_entry_E_pane_UNVERIFIED", "Feliciano_entry_W_pane_UNVERIFIED")
HOST = "Feliciano School of Business walls"
NAME = "CM_Feliciano_entrance_doors_closed_UNVERIFIED"
MAT_GLASS = "North_Feliciano_storefront_glass"
MAT_FRAME = "North_Feliciano_frame_maroon"
STEP = 0.08
FR = 0.09        # frame and centre stile width
KICK = 0.22      # bottom rail
PROUD = 0.012    # frame stands this far in front of the glass

host = bpy.data.objects[HOST]
mats = [bpy.data.materials[MAT_GLASS], bpy.data.materials[MAT_FRAME]]
old = bpy.data.objects.get(NAME)
if old:
    bpy.data.objects.remove(old, do_unlink=True)

dg = bpy.context.evaluated_depsgraph_get()
scene = bpy.context.scene
pane_obs = [bpy.data.objects.get(n) for n in PANES]
skip = set(o.name for o in pane_obs if o)


def near_bvh(c, r=4.0):
    """World-space BVH of the rendered faces within r of c (old panes left out): cheap rays at one door."""
    bm = bmesh.new()
    for ob in bpy.data.objects:
        if ob.type != "MESH" or ob.hide_render or ob.name in skip or len(ob.data.polygons) > 300000:
            continue
        lo = ob.matrix_world @ Vector(ob.bound_box[0])
        hi = ob.matrix_world @ Vector(ob.bound_box[6])
        if any(min(a, b) - r > q or max(a, b) + r < q for a, b, q in zip(lo, hi, c)):
            continue
        t = bmesh.new()
        try:
            t.from_object(ob, dg)
        except ValueError:
            t.free()
            continue
        t.transform(ob.matrix_world)
        far = [f for f in t.faces if (f.calc_center_median() - c).length > r + 2.0]
        bmesh.ops.delete(t, geom=far, context="FACES")
        me_t = bpy.data.meshes.new("_tmp_near")
        t.to_mesh(me_t)
        t.free()
        bm.from_mesh(me_t)
        bpy.data.meshes.remove(me_t)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return tree


doors = []
for po in pane_obs:
    if po is None:
        continue
    mw = po.matrix_world
    vs = [mw @ v.co for v in po.data.vertices]
    c = sum(vs, Vector()) / len(vs)
    n = (mw.to_3x3() @ po.data.polygons[0].normal)
    n.z = 0
    n.normalize()
    u = Vector((-n.y, n.x, 0))
    us = [(v - c).dot(u) for v in vs]
    zs = [v.z for v in vs]
    # ground in front of the door
    ok, gl, *_ = scene.ray_cast(dg, c + n * 1.2 + Vector((0, 0, 30)), Vector((0, 0, -1)), distance=80)
    gz = gl.z if ok else min(zs)
    # sample the wall around the pane with rays from 1.5 m out
    tree = near_bvh(c)
    grid = {}
    nu = int((max(us) - min(us) + 3.0) / STEP)
    nz = int((max(zs) - gz + 1.2) / STEP)
    for i in range(nu):
        du = min(us) - 1.5 + i * STEP
        for k in range(nz):
            z = gz + 0.03 + k * STEP
            o = c + u * du + n * 1.5
            o.z = z
            h = tree.ray_cast(o, -n, 3.0)[3]
            # open: nothing within 0.45 m behind the old pane plane (the wall is ~0.3 m; the shell is metres deep)
            grid[i, k] = h is None or h > 1.5 + 0.45
    # the open region connected to the sample at the pane's centre, near the ground: the door opening
    i0 = int((0 - (min(us) - 1.5)) / STEP)
    k0 = max(0, int(((min(zs) + 0.3) - (gz + 0.03)) / STEP))
    if not grid.get((i0, k0)):
        print("FFD", po.name, "pane centre not open: skipped")
        continue
    seen = {(i0, k0)}
    st = [(i0, k0)]
    while st:
        i, k = st.pop()
        for q in ((i + 1, k), (i - 1, k), (i, k + 1), (i, k - 1)):
            if q not in seen and grid.get(q):
                seen.add(q)
                st.append(q)
    hole = [(min(us) - 1.5 + i * STEP, gz + 0.03 + k * STEP) for i, k in seen]
    # never wider or taller than the old pane plus a margin (a gap beside a window must not stretch the door; the east opening is ~0.4 m wider than its pane)
    u0 = max(min(p[0] for p in hole), min(us) - 0.8)
    u1 = min(max(p[0] for p in hole), max(us) + 0.8)
    z0 = min(p[1] for p in hole)
    z1 = min(max(p[1] for p in hole), max(zs) + 0.35)
    print("FFD", po.name, "pane u %.2f..%.2f z %.2f..%.2f ground %.2f | hole u %.2f..%.2f z %.2f..%.2f samples %d" % (
        min(us), max(us), min(zs), max(zs), gz, u0, u1, z0, z1, len(hole)))
    doors.append((c, n, u, u0 - 0.06, u1 + 0.06, min(z0, gz) - 0.12, z1 + 0.06))

bm = bmesh.new()


def quad(p0, p1, p2, p3, mi):
    f = bm.faces.new([bm.verts.new(p) for p in (p0, p1, p2, p3)])
    f.material_index = mi


for c, n, u, a, b, z0, z1 in doors:
    def P(du, z, off=0.0):
        p = c + u * du + n * off
        return Vector((p.x, p.y, z))
    # glass leaf (opaque dark), facing out
    quad(P(a, z0), P(b, z0), P(b, z1), P(a, z1), 0)
    m = (a + b) / 2
    f = PROUD
    rails = [
        (a, a + FR, z0, z1),            # left stile
        (b - FR, b, z0, z1),            # right stile
        (a + FR, b - FR, z1 - FR, z1),  # head
        (a + FR, b - FR, z0, z0 + KICK + 0.12),  # bottom rail incl. kick (z0 sits 0.12 below grade)
        (m - FR / 2, m + FR / 2, z0 + KICK + 0.12, z1 - FR),  # meeting stiles
    ]
    for x0, x1, y0, y1 in rails:
        quad(P(x0, y0, f), P(x1, y0, f), P(x1, y1, f), P(x0, y1, f), 1)
        # thin returns so the frame does not read as paint from an angle
        quad(P(x0, y0, 0), P(x0, y0, f), P(x0, y1, f), P(x0, y1, 0), 1)
        quad(P(x1, y1, 0), P(x1, y1, f), P(x1, y0, f), P(x1, y0, 0), 1)

me = bpy.data.meshes.new(NAME)
bm.to_mesh(me)
bm.free()
for f in me.polygons:
    f.use_smooth = False
for m in mats:
    me.materials.append(m)
ob = bpy.data.objects.new(NAME, me)
for col in host.users_collection:
    col.objects.link(ob)
print("FFD made", NAME, "doors", len(doors), "faces", len(me.polygons))
if len(doors) == len([p for p in pane_obs if p]):
    for po in pane_obs:
        if po:
            bpy.data.objects.remove(po, do_unlink=True)
    print("FFD removed old panes", len(pane_obs))
else:
    print("FFD kept old panes (not every door placed)")
