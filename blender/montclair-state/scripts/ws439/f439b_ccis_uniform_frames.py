# ws439 (sbx-cebase): the CCIS window frames were copied piecemeal, so some windows had a full red cross, some one
# bar, some half a surround. In every CCIS window object, the red frame faces over each window's glass go, and each
# window gets the same flat red frame: a surround and a centre cross, 7 cm bars, 2 cm proud of the glass. A window
# is the union of touching parallel glass faces (QG_CCIS_glass_pale_reflective_photo) within 0.6 m in depth; the
# frame sits on the outermost.
import bpy, bmesh
from mathutils import Vector
def _f439b():
    tag = 'F439B'
    OBJS = ['WS374_CCIS_high_block_E_wall_windows_copied_UNVERIFIED',
            'WS374_CCIS_high_block_N_wall_windows_copied_UNVERIFIED',
            'QF_CCIS_windows_red_frames_spandrels_brackets_photo',
            'QF_qe_cover_wall_windows_kept_red_UNVERIFIED',
            'QL_ccis_cover_wall_window_column_UNVERIFIED']
    GLASS, FRAME = 'QG_CCIS_glass_pale_reflective_photo', 'QF_CCIS_red_frame_photo'
    W, OUT, PAD = 0.07, 0.02, 0.12
    Z = Vector((0, 0, 1))
    tot_w = tot_del = 0
    for name in OBJS:
        o = bpy.data.objects[name]
        if o.data.users > 1:
            o.data = o.data.copy()
        slots = [s.material.name if s.material else '' for s in o.material_slots]
        gi = [i for i, s in enumerate(slots) if s == GLASS]
        fi = [i for i, s in enumerate(slots) if s.startswith(FRAME)]
        if not gi or not fi:
            print(tag, name, 'no glass or frame slot, skipped'); continue
        gi, fi = gi[0], fi[0]
        mw = o.matrix_world; inv = mw.inverted()
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        rects = []
        for f in bm.faces:
            if f.material_index != gi:
                continue
            n = (mw.to_3x3() @ f.normal).normalized()
            if abs(n.z) > 0.3:
                continue
            n.z = 0; n.normalize(); u = Z.cross(n).normalized()
            ps = [mw @ v.co for v in f.verts]
            us = [p.dot(u) for p in ps]; zs = [p.z for p in ps]
            rects.append([n, u, sum(p.dot(n) for p in ps) / len(ps), min(us), max(us), min(zs), max(zs)])
        # merge touching coplanar glass rects into windows
        wins = []
        for r in rects:
            for w in wins:
                if w[0].dot(r[0]) > 0.99 and abs(w[2] - r[2]) < 0.6 and r[3] < w[4] + 0.2 and r[4] > w[3] - 0.2 \
                        and r[5] < w[6] + 0.2 and r[6] > w[5] - 0.2:
                    w[2] = max(w[2], r[2]); w[3] = min(w[3], r[3]); w[4] = max(w[4], r[4]); w[5] = min(w[5], r[5]); w[6] = max(w[6], r[6])
                    break
            else:
                wins.append(list(r))
        # the sides of the old interior boxes are glass now too (n18): too narrow to be a window
        wins = [w for w in wins if w[4] - w[3] > 0.35 and w[6] - w[5] > 0.5]
        def inside(p, w, pad):
            return -0.7 < p.dot(w[0]) - w[2] < 0.3 and w[3] - pad < p.dot(w[1]) < w[4] + pad and w[5] - pad < p.z < w[6] + pad
        dele = [f for f in bm.faces if f.material_index == fi and any(inside(mw @ f.calc_center_median(), w, PAD) for w in wins)]
        bmesh.ops.delete(bm, geom=dele, context='FACES')
        def quad(w, u0, u1, z0, z1):
            d = w[2] + OUT
            vs = [bm.verts.new(inv @ (w[0] * d + w[1] * uu + Z * zz)) for uu, zz in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))]
            f = bm.faces.new(vs); f.material_index = fi
            if (mw.to_3x3() @ f.normal).dot(w[0]) < 0:
                f.normal_flip()
        for w in wins:
            u0, u1, z0, z1 = w[3], w[4], w[5], w[6]
            um, zm = (u0 + u1) / 2, (z0 + z1) / 2
            quad(w, u0 - W / 2, u1 + W / 2, z0 - W / 2, z0 + W / 2)
            quad(w, u0 - W / 2, u1 + W / 2, z1 - W / 2, z1 + W / 2)
            quad(w, u0 - W / 2, u0 + W / 2, z0 + W / 2, z1 - W / 2)
            quad(w, u1 - W / 2, u1 + W / 2, z0 + W / 2, z1 - W / 2)
            quad(w, um - W / 2, um + W / 2, z0 + W / 2, z1 - W / 2)
            quad(w, u0 + W / 2, um - W / 2, zm - W / 2, zm + W / 2)
            quad(w, um + W / 2, u1 - W / 2, zm - W / 2, zm + W / 2)
        bm.to_mesh(o.data); bm.free(); o.data.update()
        tot_w += len(wins); tot_del += len(dele)
        print(tag, name, 'windows', len(wins), 'frame faces removed', len(dele), 'added', 7 * len(wins))
    if tot_w == 0:
        raise SystemExit(tag + ' no CCIS windows found')
    print(tag, 'done windows', tot_w, 'removed', tot_del)
_f439b()
