# sbx-cesouth S16 (merge208 CHAIN): ALEXANDER KASSER THEATER in dark maroon capitals on the theater's front wall, above
# the tall window row over the arcade (Joe's photo of December 1, 2026, joe-20261201-pm-kasser-entry-stairs, and the
# Commons oblique, commons-theater-with-freestanding-mission-arch-oblique). Flat letter faces only (no extrusion sides,
# low curve resolution), one merged mesh in the existing maroon Kasser_window_frame_maroon_cj, 3 cm proud of the wall.
# Letter height and exact spacing UNVERIFIED (read off the photos).
import bpy


def _s16():
    from mathutils import Vector, Matrix
    tag = 'FSOUTH16'
    name = 'S16_Kasser_front_name_letters_maroon_UNVERIFIED_size'
    if bpy.data.objects.get(name):
        raise SystemExit(tag + ' already applied')
    mat = bpy.data.materials.get('Kasser_window_frame_maroon_cj')
    kas = bpy.data.objects.get('Alexander Kasser Theater roof (LiDAR)')
    if mat is None or kas is None:
        raise SystemExit(tag + ' missing Kasser object or maroon material')
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
    # the front wall plane, found by casting west at the window row's middle, above the window heads
    ok, loc, nrm, fi, ob, _ = sc.ray_cast(dg, Vector((-165.0, -26.0, 142.6)), Vector((-1, 0, 0)))
    if not ok or ob != kas:
        raise SystemExit(tag + ' front wall not found')
    n = Vector((nrm.x, nrm.y, 0)).normalized()
    if n.x < 0.8:
        raise SystemExit(tag + ' unexpected wall normal ' + str(tuple(round(c, 2) for c in n)))
    right = (-n).cross(Vector((0, 0, 1))).normalized()     # reading direction for someone facing the wall
    # centre the line over the tall window row on this wall, its baseline 0.35 m above the window heads
    kw = kas.matrix_world; km = kas.data
    gi = [m.name if m else '' for m in km.materials].index('Kasser_window_glass_cj')
    us, tops = [], []
    for poly in km.polygons:
        if poly.material_index != gi or poly.area < 0.5:
            continue
        c = kw @ poly.center
        pn = (kw.to_3x3() @ poly.normal).normalized()
        if pn.dot(n) > 0.9 and abs((c - loc).dot(n)) < 0.4 and 136.0 < c.z < 143.0:
            for i in poly.vertices:
                w = kw @ km.vertices[i].co
                us.append((w - loc).dot(right)); tops.append(w.z)
    if len(us) < 8:
        raise SystemExit(tag + ' window row not found')
    umid = (min(us) + max(us)) / 2; row = max(us) - min(us); zhead = max(tops)
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = 'ALEXANDER KASSER THEATER'
    cu.size = 1.0; cu.space_character = 1.15; cu.extrude = 0.0; cu.bevel_depth = 0.0
    cu.resolution_u = 2; cu.fill_mode = 'BOTH'; cu.align_x = 'CENTER'
    tmp = bpy.data.objects.new(name + '_tmp', cu); sc.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp); bpy.data.curves.remove(cu)
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]
    width = max(xs) - min(xs); cap = max(ys) - min(ys)
    k = min(1.0, (row + 1.0) / width)                        # no wider than the window row and a little more
    base = loc + right * umid + n * 0.03
    base.z = zhead + 0.35
    rot = Matrix((right, Vector((0, 0, 1)), n)).transposed().to_4x4()
    me.transform(Matrix.Translation(base) @ rot @ Matrix.Scale(k, 4))
    me.materials.clear(); me.materials.append(mat)
    ob2 = bpy.data.objects.new(name, me)
    for c in kas.users_collection:
        c.objects.link(ob2)
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    print(tag, 'letters', len(me.polygons), 'faces', tris, 'triangles, width', round(width * k, 2), 'm, cap', round(cap * k, 2),
          'm, window row', round(row, 2), 'm, heads at', round(zhead, 2), flush=True)


_s16()
