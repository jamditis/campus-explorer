# sbx-cesouth S19 (merge208 CHAIN; for the export round after the next one): the roof over the Kasser Theater's front
# loggia is a deep clay-tile shed roof on maroon brackets (Commons oblique, Montclarion front photo, Joe's photo of
# December 1, 2026). In the model it sloped about 8 degrees, so from the ground it read as a thin red line. Its own
# vertices are re-pitched to about 18 degrees, from just under the front window sills down to the eave; the eave is
# pushed 0.6 m further out; and maroon brackets go under it every 2.2 m. Everything stays in the Kasser mesh with
# existing materials (Roof_tile_or_membrane__kasser_cg tiles by slope in the viewer; brackets in
# Kasser_window_frame_maroon_cj). Pitch, overhang and bracket spacing UNVERIFIED (read off the photos).
import bpy


def _s19():
    import bmesh
    from mathutils import Vector
    tag = 'FSOUTH19'
    kas = bpy.data.objects.get('Alexander Kasser Theater roof (LiDAR)')
    if kas is None:
        raise SystemExit(tag + ' missing Kasser object')
    if kas.get('s19_loggia_roof'):
        raise SystemExit(tag + ' already applied')
    names = [m.name if m else '' for m in kas.data.materials]
    rt = names.index('Roof_tile_or_membrane__kasser_cg'); mar = names.index('Kasser_window_frame_maroon_cj')
    gl = names.index('Kasser_window_glass_cj')
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
    # the front wall above the loggia (the one the name letters are on)
    ok, loc, nrm, fi, ob, _ = sc.ray_cast(dg, Vector((-165.0, -26.0, 138.6)), Vector((-1, 0, 0)))
    if not ok or ob != kas:
        raise SystemExit(tag + ' front wall not found')
    n = Vector((nrm.x, nrm.y, 0)).normalized(); t = (-n).cross(Vector((0, 0, 1))).normalized()
    mw = kas.matrix_world; mwi = mw.inverted()
    bm = bmesh.new(); bm.from_mesh(kas.data); bm.transform(mw)
    D = lambda co: (co - loc).dot(n)
    U = lambda co: (co - loc).dot(t)
    # the loggia roof: near-flat tile faces in front of the wall, between 135.5 and 137
    roof = [fc for fc in bm.faces if fc.material_index == rt and fc.normal.z > 0.9
            and -0.2 < D(fc.calc_center_median()) < 5.3 and 135.5 < fc.calc_center_median().z < 137.0]
    if len(roof) < 2:
        raise SystemExit(tag + ' loggia roof not found')
    rv = {v for fc in roof for v in fc.verts}
    ulo = min(U(v.co) for v in rv); uhi = max(U(v.co) for v in rv)
    dmax = max(D(v.co) for v in rv)
    zwall = max(v.co.z for v in rv if D(v.co) < 0.3)
    zeave = min(v.co.z for v in rv if D(v.co) > dmax - 0.3)
    # the front window sills above it
    sills = [v.co.z for fc in bm.faces if fc.material_index == gl and abs(D(fc.calc_center_median())) < 0.4
             and ulo < U(fc.calc_center_median()) < uhi and 136.5 < fc.calc_center_median().z < 142 for v in fc.verts]
    ztop = min(min(sills) - 0.1 if sills else zwall + 0.5, zwall + 0.6)
    out = 0.6
    roofmats = {names.index(m) for m in ('Roof_tile_or_membrane__kasser_cg', 'Eave_tile_top_soffit_under__kasser_cg',
                                          'Eave_fascia_dark_wood', 'Roof_barrel_tile_course__kasser_cg',
                                          'Kasser_tile_edge_terracotta_co') if m in names}
    # the loggia front is not parallel to the wall: the roof's depth (its outer edge) is read per 0.5 m of wall length
    bins = {}
    for v in rv:
        k = int((U(v.co) - ulo) // 0.5)
        bins[k] = max(bins.get(k, 0.0), D(v.co))
    def depth(u):
        k = int((u - ulo) // 0.5)
        near = [bins[j] for j in (k - 1, k, k + 1) if j in bins]
        return max(near) if near else dmax
    zeave2 = zeave - 0.1                 # the new eave just under the old one, so the loggia wall top stays covered
    band = set()
    for fc in bm.faces:
        if fc.material_index in roofmats:
            for v in fc.verts:
                if ulo - 0.15 < U(v.co) < uhi + 0.15 and -0.08 < D(v.co) < dmax + 0.3 and zeave - 0.45 < v.co.z < zwall + 0.05:
                    band.add(v)
    band = list(band)
    moved = []
    for v in band:
        u = U(v.co); d = D(v.co); df = depth(u)
        s_old = min(max(d / df, 0.0), 1.2)
        zold = zwall + (zeave - zwall) * s_old
        znew = ztop + (zeave2 - ztop) * s_old
        v.co.z += znew - zold
        if d > df - 0.25:
            v.co += n * out
            moved.append(v)
    # brackets: a maroon block hung from the roof's underside every 2.2 m, from the loggia face out to the eave
    from mathutils.bvhtree import BVHTree
    rf = [fc for fc in bm.faces if fc.material_index in roofmats and any(v in set(band) for v in fc.verts)]
    bvh = BVHTree.FromPolygons([v.co.copy() for v in bm.verts], [[v.index for v in fc.verts] for fc in rf]) if rf else None
    bm.verts.index_update()
    bvh = BVHTree.FromPolygons([v.co.copy() for v in bm.verts], [[v.index for v in fc.verts] for fc in rf])
    nb = 0
    u = ulo + 0.6
    while u < uhi - 0.5:
        df = depth(u)
        d0, d1 = df - 0.7, df + out - 0.15
        vs = []
        ok_all = True
        for dd, h in ((d0, 0.36), (d1, 0.2)):
            p = loc + t * u + n * dd; p.z = ztop - 3.0
            hit = bvh.ray_cast(p, Vector((0, 0, 1)), 6.0)
            if hit[0] is None:
                ok_all = False; break
            ztopd = hit[0].z - 0.02
            for zz in (ztopd - h, ztopd):
                for w in (-0.07, 0.07):
                    q = loc + t * (u + w) + n * dd; q.z = zz
                    vs.append(bm.verts.new(q))
        if ok_all:
            hull = bmesh.ops.convex_hull(bm, input=vs)
            for g in hull['geom']:
                if isinstance(g, bmesh.types.BMFace):
                    g.material_index = mar
            nb += 1
        else:
            for v in vs:
                bm.verts.remove(v)
        u += 2.2
    bm.normal_update(); bm.transform(mwi); bm.to_mesh(kas.data); bm.free(); kas.data.update()
    kas['s19_loggia_roof'] = 1
    print(tag, 'loggia roof faces', len(roof), 'band verts moved', len(band), 'wall edge', round(zwall, 2), '->', round(ztop, 2),
          'eave', round(zeave, 2), '->', round(zeave2, 2), 'depth', round(min(bins.values()), 2), '-', round(max(bins.values()), 2), 'out', out, 'm; brackets', nb,
          '(about', nb * 12, 'triangles)', flush=True)


_s19()
