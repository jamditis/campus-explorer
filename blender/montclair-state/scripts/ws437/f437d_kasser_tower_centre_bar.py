# sbx-cesouth S17 (merge208 CHAIN): the Kasser Theater stair tower's big front window is two halves divided by a thick
# maroon centre bar, each half split again by a thin mullion (Joe's photo of December 1, 2026,
# joe-20261201-pm-kasser-entry-stairs, and the Commons oblique). In the model it was two lights with one thin mullion.
# The centre mullion is widened to 0.24 m and two thin mullions (copies of it) are added at the middle of each half.
# +12 faces, no new material. Bar width UNVERIFIED (read off the photos).
import bpy


def _s17():
    import bmesh
    from mathutils import Vector
    tag = 'FSOUTH17'
    kas = bpy.data.objects.get('Alexander Kasser Theater roof (LiDAR)')
    if kas is None:
        raise SystemExit(tag + ' missing Kasser object')
    if kas.get('s17_centre_bar'):
        raise SystemExit(tag + ' already applied')
    names = [m.name if m else '' for m in kas.data.materials]
    if 'Kasser_window_frame_maroon_cj' not in names or 'Kasser_window_glass_cj' not in names:
        raise SystemExit(tag + ' missing window slots')
    fr = names.index('Kasser_window_frame_maroon_cj'); gl = names.index('Kasser_window_glass_cj')
    mw = kas.matrix_world; mwi = mw.inverted()
    bm = bmesh.new(); bm.from_mesh(kas.data); bm.transform(mw)

    def comps(faces):
        ids = {x.index for x in faces}; seen = set(); out = []
        for f0 in faces:
            if f0.index in seen:
                continue
            st = [f0]; cur = []; seen.add(f0.index)
            while st:
                fc = st.pop(); cur.append(fc)
                for e in fc.edges:
                    for g in e.link_faces:
                        if g.index in ids and g.index not in seen:
                            seen.add(g.index); st.append(g)
            out.append(cur)
        return out

    def inbox(c):
        return -204.0 < c.x < -186.0 and -56.0 < c.y < -38.0 and 139.0 < c.z < 147.0
    # the big window: the tallest glass pane group on the tower
    glass = [fc for fc in bm.faces if fc.material_index == gl and inbox(fc.calc_center_median())]
    cands = []
    for cp in comps(glass):
        cz = [v.co.z for fc in cp for v in fc.verts]
        if max(cz) - min(cz) > 3.0:
            cands.append(cp)
    if not cands:
        raise SystemExit(tag + ' no tall glass on the tower')
    big = max(cands, key=lambda cp: sum(fc.calc_area() for fc in cp))
    vs = {v for fc in big for v in fc.verts}
    nrm = max(big, key=lambda fc: fc.calc_area()).normal.copy(); nrm.z = 0; nrm.normalize()
    if nrm.x < 0:
        nrm = -nrm
    t = (-nrm).cross(Vector((0, 0, 1))).normalized()
    p0 = sum((v.co for v in vs), Vector()) / len(vs)
    us = [(v.co - p0).dot(t) for v in vs]; zs = [v.co.z for v in vs]
    if max(zs) - min(zs) < 3.0 or max(us) - min(us) < 2.5:
        raise SystemExit(tag + ' big tower window not found')
    umid = (min(us) + max(us)) / 2; half = (max(us) - min(us)) / 2
    # its centre mullion: a thin, tall frame piece at the middle of the glass
    frames = [fc for fc in bm.faces if fc.material_index == fr and inbox(fc.calc_center_median())
              and abs((fc.calc_center_median() - p0).dot(nrm)) < 0.3]
    mull = None
    for cp in comps(frames):
        cv = {v for fc in cp for v in fc.verts}
        cu = [(v.co - p0).dot(t) for v in cv]; cz = [v.co.z for v in cv]
        if max(cu) - min(cu) < 0.2 and max(cz) - min(cz) > 3.0 and abs((max(cu) + min(cu)) / 2 - umid) < 0.15:
            mull = cp
    if mull is None:
        raise SystemExit(tag + ' centre mullion not found')
    mv = list({v for fc in mull for v in fc.verts})
    # two thin copies at the middle of each half
    added = 0
    for side in (-1, 1):
        res = bmesh.ops.duplicate(bm, geom=list(mull) + mv + list({e for fc in mull for e in fc.edges}))
        nv = [g for g in res['geom'] if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, verts=nv, vec=t * (side * half / 2))
        added += len([g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)])
    # widen the centre one to 0.24 m about its own middle
    cu = [(v.co - p0).dot(t) for v in mv]; cmid = (max(cu) + min(cu)) / 2; w0 = max(cu) - min(cu)
    k = 0.24 / max(w0, 1e-3)
    for v in mv:
        u = (v.co - p0).dot(t)
        v.co += t * ((u - cmid) * (k - 1))
    bm.transform(mwi); bm.to_mesh(kas.data); bm.free(); kas.data.update()
    kas['s17_centre_bar'] = 1
    print(tag, 'window', round(2 * half, 2), 'x', round(max(zs) - min(zs), 2), 'm; centre bar', round(w0, 3), '->', 0.24,
          'm; thin mullions added', 2, 'faces +', added, flush=True)


_s17()
