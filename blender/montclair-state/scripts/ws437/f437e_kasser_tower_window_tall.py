# sbx-cesouth S18 (merge208 CHAIN, after S17): the Kasser Theater stair tower's big front window rises from the ledge
# over the arcade nearly to the cornice band under the clerestory, and a small square window flanks it on EACH side
# (Joe's photo of December 1, 2026, joe-20261201-pm-kasser-entry-stairs, and the Commons oblique). The model's window
# stopped about a metre short of the cornice band, was narrower, and had a square window on one side only. The whole
# window (glass, frame, centre bar and mullions from S17) is stretched to 0.25 m under the cornice band and to 4.3 m
# wide about its own centre, kept just proud of the wall, and the square window is copied to the other side, 0.35 m
# off the big window's edge.
# No new material; +the mirrored square window's faces. Sizes UNVERIFIED (read off the photos).
import bpy


def _s18():
    import bmesh
    from mathutils import Vector
    tag = 'FSOUTH18'
    kas = bpy.data.objects.get('Alexander Kasser Theater roof (LiDAR)')
    if kas is None:
        raise SystemExit(tag + ' missing Kasser object')
    if not kas.get('s17_centre_bar'):
        raise SystemExit(tag + ' run S17 first')
    if kas.get('s18_tall_window'):
        raise SystemExit(tag + ' already applied')
    names = [m.name if m else '' for m in kas.data.materials]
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
    glass = [fc for fc in bm.faces if fc.material_index == gl and inbox(fc.calc_center_median())]
    tall = [cp for cp in comps(glass) if max(v.co.z for fc in cp for v in fc.verts) - min(v.co.z for fc in cp for v in fc.verts) > 3.0]
    if not tall:
        raise SystemExit(tag + ' big tower window not found')
    big = max(tall, key=lambda cp: sum(fc.calc_area() for fc in cp))
    nrm = max(big, key=lambda fc: fc.calc_area()).normal.copy(); nrm.z = 0; nrm.normalize()
    if nrm.x < 0:
        nrm = -nrm
    t = (-nrm).cross(Vector((0, 0, 1))).normalized()
    gv = {v for fc in big for v in fc.verts}
    p0 = sum((v.co for v in gv), Vector()) / len(gv)
    U = lambda co: (co - p0).dot(t)
    D = lambda co: (co - p0).dot(nrm)
    u0, u1 = min(U(v.co) for v in gv), max(U(v.co) for v in gv)
    z0, z1 = min(v.co.z for v in gv), max(v.co.z for v in gv)
    gfront = max(D(v.co) for v in gv)
    # the window assembly: the big glass plus every frame piece inside its outline
    frames = [fc for fc in bm.faces if fc.material_index == fr and inbox(fc.calc_center_median())]
    parts = list(big)
    for cp in comps(frames):
        cv = {v for fc in cp for v in fc.verts}
        if all(u0 - 0.2 < U(v.co) < u1 + 0.2 and z0 - 0.2 < v.co.z < z1 + 0.2 and abs(D(v.co)) < 0.35 for v in cv):
            parts += cp
    wv = list({v for fc in parts for v in fc.verts})
    # the cornice band above it: the lowest maroon band piece spanning the window, higher than the window head
    bands = []
    for cp in comps(frames):
        cv = {v for fc in cp for v in fc.verts}
        if min(U(v.co) for v in cv) < u0 and max(U(v.co) for v in cv) > u1 and min(v.co.z for v in cv) > z1 + 0.1:
            bands.append(min(v.co.z for v in cv))
    if not bands:
        raise SystemExit(tag + ' cornice band not found')
    ztop = min(bands) - 0.25
    # the shaft wall's surface beside the window, so the stretched window stays in front of it
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
    probe = p0 + t * (u1 + 0.5) + nrm * 3.0; probe.z = (z0 + z1) / 2
    ok, loc, n2, fi, ob, _ = sc.ray_cast(dg, probe, -nrm)
    dwall = D(loc) if ok else gfront
    shift = max(0.0, dwall + 0.015 - gfront)
    umid = (u0 + u1) / 2; sx = 4.3 / (u1 - u0); sz = (ztop - z0) / (z1 - z0)
    for v in wv:
        du = (U(v.co) - umid) * (sx - 1)
        v.co += t * du + nrm * shift
        v.co.z = z0 + (v.co.z - z0) * sz
    # the small square window on one side, mirrored to the other side about the window's centre
    def on_face(cp):
        cv = [v for fc in cp for v in fc.verts]
        return (max(v.co.z for v in cv) - min(v.co.z for v in cv) < 1.2 and all(abs(D(v.co)) < 0.4 for v in cv)
                and all(abs(U(v.co) - umid) < 6.0 for v in cv) and min(abs(U(v.co) - umid) for v in cv) > 2.2)
    smalls = [cp for cp in comps(glass) if cp is not big and on_face(cp)]
    added = 0
    if len(smalls) == 1:
        sq = smalls[0]
        su0 = min(U(v.co) for fc in sq for v in fc.verts); su1 = max(U(v.co) for fc in sq for v in fc.verts)
        sz0 = min(v.co.z for fc in sq for v in fc.verts); sz1 = max(v.co.z for fc in sq for v in fc.verts)
        grp = list(sq)
        for cp in comps(frames):
            cv = {v for fc in cp for v in fc.verts}
            if all(su0 - 0.15 < U(v.co) < su1 + 0.15 and sz0 - 0.15 < v.co.z < sz1 + 0.15 for v in cv):
                grp += cp
        gverts = list({v for fc in grp for v in fc.verts}); gedges = list({e for fc in grp for e in fc.edges})
        res = bmesh.ops.duplicate(bm, geom=grp + gverts + gedges)
        nv = [g for g in res['geom'] if isinstance(g, bmesh.types.BMVert)]
        for v in nv:
            v.co -= t * (2 * (U(v.co) - umid))
        # the tower face is not centred on the window: set the copy 0.35 m off the window's edge, not mirrored outright
        uin = max(U(v.co) for v in nv) if su0 > umid else min(U(v.co) for v in nv)
        side = -1 if su0 > umid else 1
        want = umid + side * (4.3 / 2 + 0.35)
        for v in nv:
            v.co += t * (want - uin)
        nf = [g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)]
        bmesh.ops.reverse_faces(bm, faces=nf)     # a mirror flips the winding
        added = len(nf)
    bm.transform(mwi); bm.to_mesh(kas.data); bm.free(); kas.data.update()
    kas['s18_tall_window'] = 1
    print(tag, 'window now', round(4.3, 2), 'x', round(ztop - z0, 2), 'm (was', round(u1 - u0, 2), 'x', round(z1 - z0, 2),
          '); verts moved', len(wv), 'shift out', round(shift, 3), 'm; square windows found', len(smalls), 'mirrored faces +', added, flush=True)


_s18()
