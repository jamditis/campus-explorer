import bpy, bmesh
from mathutils import Vector

def collect_boxes(obj_names, pad=0.06, min_dz=0.0):
    boxes = []
    for name in obj_names:
        o = bpy.data.objects.get(name)
        if not o or o.type != "MESH" or o.hide_render:
            continue
        mw = o.matrix_world
        me = o.data
        for p in me.polygons:
            pts = [mw @ me.vertices[vi].co for vi in p.vertices]
            xs = [v.x for v in pts]; ys = [v.y for v in pts]; zs = [v.z for v in pts]
            if max(zs) - min(zs) < min_dz:
                continue
            boxes.append((min(xs)-pad, max(xs)+pad, min(ys)-pad, max(ys)+pad, min(zs), max(zs)))
    return boxes

def estimate_dv_dz(face, uv_layer, mw):
    pts = [((mw @ l.vert.co).z, l[uv_layer].uv.y) for l in face.loops]
    zmin = min(p[0] for p in pts); zmax = max(p[0] for p in pts)
    if zmax - zmin < 0.05:
        return 1.0
    low = [p for p in pts if p[0] <= zmin + 0.05]
    high = [p for p in pts if p[0] >= zmax - 0.05]
    v_low = sum(p[1] for p in low) / len(low)
    v_high = sum(p[1] for p in high) / len(high)
    z_low = sum(p[0] for p in low) / len(low)
    z_high = sum(p[0] for p in high) / len(high)
    if abs(z_high - z_low) < 0.05:
        return 1.0
    return (v_high - v_low) / (z_high - z_low)

def seal_wall_tops(
    obj_name,
    z_target,
    z_min_edge,
    x_min=-1e9,
    x_max=1e9,
    win_objs=(),
    win_pad=0.08,
    existing_infill_objs=(),
    parapet_objs=(),
    z_target_no_parapet=None,
    force_mat_idx=None,
):
    o = bpy.data.objects.get(obj_name)
    if not o or o.type != "MESH":
        print(f"F420 SKIP missing {obj_name}", flush=True)
        return 0
    me = o.data
    mw = o.matrix_world
    mwi = mw.inverted()
    win_boxes = collect_boxes(win_objs, pad=win_pad, min_dz=0.25)
    inf_boxes = collect_boxes(existing_infill_objs, pad=0.08, min_dz=0.0)
    par_boxes = collect_boxes(parapet_objs, pad=0.10, min_dz=0.1) if parapet_objs else []

    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    uv_layer = bm.loops.layers.uv.get("facade") or bm.loops.layers.uv.active

    face_boxes = []
    for f in bm.faces:
        xs = [v.co.x for v in f.verts]
        ys = [v.co.y for v in f.verts]
        zs = [v.co.z for v in f.verts]
        face_boxes.append((min(xs)-0.08, max(xs)+0.08, min(ys)-0.08, max(ys)+0.08, max(zs), f.index))

    to_add = []
    for e in bm.edges:
        if len(e.link_faces) != 1:
            continue
        f = e.link_faces[0]
        l0, l1 = None, None
        for loop in f.loops:
            if loop.edge == e:
                l0 = loop
                l1 = loop.link_loop_next
                break
        if l0 is None:
            continue
        v0, v1 = l0.vert, l1.vert
        w0 = mw @ v0.co
        w1 = mw @ v1.co
        mx = 0.5 * (w0.x + w1.x)
        my = 0.5 * (w0.y + w1.y)
        mz = 0.5 * (w0.z + w1.z)
        if not (x_min <= mx <= x_max):
            continue

        zt = z_target
        if z_target_no_parapet is not None and par_boxes:
            has_par = any(bx0 <= mx <= bx1 and by0 <= my <= by1 for bx0, bx1, by0, by1, _, _ in par_boxes)
            if not has_par:
                zt = z_target_no_parapet

        if max(w0.z, w1.z) < z_min_edge or min(w0.z, w1.z) >= zt - 0.03:
            continue
        hlen = ((w1.x - w0.x)**2 + (w1.y - w0.y)**2)**0.5
        if hlen < 0.04:
            continue
        fc_z = sum((mw @ v.co).z for v in f.verts) / len(f.verts)
        if fc_z >= mz - 0.02:
            continue

        has_above = False
        lmx = 0.5 * (v0.co.x + v1.co.x)
        lmy = 0.5 * (v0.co.y + v1.co.y)
        lmz = 0.5 * (v0.co.z + v1.co.z)
        for bx0, bx1, by0, by1, bzmax, fi in face_boxes:
            if fi == f.index:
                continue
            if bx0 <= lmx <= bx1 and by0 <= lmy <= by1 and bzmax > lmz + 0.15:
                has_above = True
                break
        if has_above:
            continue

        z_bot0 = w0.z
        z_bot1 = w1.z
        covered = False
        for bx0, bx1, by0, by1, bz0, bz1 in inf_boxes:
            if bx0 <= mx <= bx1 and by0 <= my <= by1 and bz0 <= min(z_bot0, z_bot1) + 0.08 and bz1 >= zt - 0.05:
                covered = True
                break
        if covered:
            continue

        win_top = None
        for bx0, bx1, by0, by1, bz0, bz1 in win_boxes:
            if bx0 <= mx <= bx1 and by0 <= my <= by1 and bz1 > min(z_bot0, z_bot1) + 0.08:
                if win_top is None or bz1 > win_top:
                    win_top = bz1
        if win_top is not None:
            if win_top >= zt - 0.04:
                continue
            z_bot0 = max(z_bot0, win_top)
            z_bot1 = max(z_bot1, win_top)

        if z_bot0 >= zt - 0.03 and z_bot1 >= zt - 0.03:
            continue

        uv0 = l0[uv_layer].uv.copy() if uv_layer else Vector((0.0, 0.0))
        uv1 = l1[uv_layer].uv.copy() if uv_layer else Vector((0.0, 0.0))
        dv_dz = estimate_dv_dz(f, uv_layer, mw) if uv_layer else 1.0
        mat_idx = force_mat_idx if force_mat_idx is not None else f.material_index
        to_add.append((w0, w1, z_bot0, z_bot1, zt, mat_idx, uv0, uv1, dv_dz))

    added = 0
    for w0, w1, zb0, zb1, zt, mat_idx, uv0, uv1, dv_dz in to_add:
        p_b1 = mwi @ Vector((w1.x, w1.y, zb1))
        p_b0 = mwi @ Vector((w0.x, w0.y, zb0))
        p_t0 = mwi @ Vector((w0.x, w0.y, zt))
        p_t1 = mwi @ Vector((w1.x, w1.y, zt))
        nv = [bm.verts.new(p) for p in (p_b1, p_b0, p_t0, p_t1)]
        try:
            nf = bm.faces.new(nv)
            nf.material_index = mat_idx
            nf.smooth = False
            if uv_layer:
                uvs = [
                    (uv1.x, uv1.y + (zb1 - w1.z) * dv_dz),
                    (uv0.x, uv0.y + (zb0 - w0.z) * dv_dz),
                    (uv0.x, uv0.y + (zt - w0.z) * dv_dz),
                    (uv1.x, uv1.y + (zt - w1.z) * dv_dz),
                ]
                for loop, uv in zip(nf.loops, uvs):
                    loop[uv_layer].uv = uv
            added += 1
        except ValueError:
            pass

    if added > 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
        bm.normal_update()
        bm.to_mesh(me)
        me.update()
    bm.free()
    print(f"F420 {obj_name}: sealed {added} UV-matched brick wall-top quads (z_target={z_target:.2f})", flush=True)
    return added

# 1. Dickson Hall lower east wing (x > -158.0): seal SE corner cavity & south/east wall-top gaps flush to flat lower roof (z=145.26)
# Use slot 1 (QB_Dickson_brick_no_shader_windows_UNVERIFIED) so brick courses match seamlessly without fake procedural shader windows.
seal_wall_tops(
    "Dickson Hall walls",
    z_target=145.26,
    z_min_edge=141.5,
    x_min=-158.0,
    x_max=-129.0,
    win_objs=("PX_Dickson_fullheight_toprow_windows_UNVERIFIED", "PU_Dickson_window_frames_UNVERIFIED", "PV2_Dickson_window_reveals_glass_UNVERIFIED"),
    win_pad=0.08,
    existing_infill_objs=(),
    force_mat_idx=1,
)

# 2. Calcia Hall: seal all remaining wall-top gaps/holes on west, south, and east facades flush to parapet/coping
seal_wall_tops(
    "Calcia Hall walls",
    z_target=147.42,
    z_min_edge=141.0,
    win_objs=("PR_Calcia_slot_surrounds_UNVERIFIED", "PS_Calcia_slot_reveals_glass_UNVERIFIED", "QC_Calcia_cornerbay_frames_reveals_glass_UNVERIFIED"),
    win_pad=0.02,
    existing_infill_objs=("PT_Calcia_wall_top_infill_UNVERIFIED", "QC_Calcia_west_step_gap_infill_UNVERIFIED", "PU_Calcia_slot_head_infill_UNVERIFIED"),
    parapet_objs=("WS292_Calcia_parapet_brick_UNVERIFIED",),
    z_target_no_parapet=148.12,
    force_mat_idx=1,
)
