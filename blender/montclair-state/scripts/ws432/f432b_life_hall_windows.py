# sbx-cesouth S07 (merge208 CHAIN): Life Hall gets real windows. Its walls ('Life Hall walls') draw their windows only in the
# Wall_stucco_mission shader (facade grid from the object's win_* properties and the 'facade' UV); the web export flattens
# that shader to plain stucco, so in the viewer Life Hall stood with blank walls inside its window reveals. This builds one
# object on the same grid the shader uses (centre U = win_u0 + win_pitch*(k+0.5), win_w wide; rows from win_bottom every
# floor_h, win_h tall, under win_top), each window a Dark_glass pane 3 cm proud of the wall with a Window_frame_brown frame,
# centre mullion (mull_w) and transom bar, all flat quads. Both materials are already in tile t_0_0, so no draw call and no
# texture is added. The shader windows are then turned off on Life Hall (facade v shifted -1000, as morehead_windows.py
# does) so Blender and the web agree. It also deletes the 'Eave drip / moss streaks on stucco (3g)' faces on Life Hall's
# walls: on the web they read as grey wedges hanging from the eave. Window size and pattern UNVERIFIED (shader grid).
import bpy, bmesh, math
from mathutils import Vector
TAG = 'FSOUTH07'; OB = bpy.data.objects; MA = bpy.data.materials
WALL = 'Life Hall walls'; NAME = 'S07_Life_Hall_windows_UNVERIFIED'
DRIP = 'Eave drip / moss streaks on stucco (3g)'
for n in (WALL, DRIP):
    if OB.get(n) is None: raise SystemExit(TAG + ' missing ' + n)
GL = MA.get('Dark_glass'); FR = MA.get('Window_frame_brown')
if GL is None or FR is None: raise SystemExit(TAG + ' missing Dark_glass / Window_frame_brown')
wo = OB[WALL]; me = wo.data; mw = wo.matrix_world
if wo.get('s07_windows'):
    print(TAG, 'already done', flush=True)
else:
    from mathutils.bvhtree import BVHTree
    REV = OB.get('Life Hall window reveals + sills')
    if REV is None: raise SystemExit(TAG + ' missing Life Hall window reveals + sills')
    MULL = float(wo.get('mull_w', 0.1))
    wbm0 = bmesh.new(); wbm0.from_mesh(me); wbm0.transform(mw); WT_ = BVHTree.FromBMesh(wbm0); wbm0.free()
    cen = sum((mw @ v.co for v in me.vertices), Vector()) / len(me.vertices)
    rb = bmesh.new(); rb.from_mesh(REV.data); rb.transform(REV.matrix_world)
    seen = set(); comps = []
    for v in rb.verts:
        if v.index in seen: continue
        st = [v]; c = []; seen.add(v.index)
        while st:
            x = st.pop(); c.append(x.co.copy())
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        comps.append(c)
    rb.free()
    jambs = []
    for c in comps:
        zs = [p.z for p in c]
        if max(zs) - min(zs) < 1.0: continue
        xs = [p.x for p in c]; ys = [p.y for p in c]
        if max(max(xs) - min(xs), max(ys) - min(ys)) > 0.4: continue
        m = sum(c, Vector()) / len(c)
        jambs.append(dict(c=c, m=Vector((m.x, m.y, 0)), z0=min(zs), z1=max(zs)))
    bm = bmesh.new(); nwin = 0; used = set()
    def quad(o, t, n, u0, u1, z0, z1, d, mi):
        vs = [bm.verts.new(o + t * u + n * d + Vector((0, 0, z))) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))]
        f = bm.faces.new(vs); f.material_index = mi
        if f.normal.dot(n) < 0: f.normal_flip()
    FW = 0.07
    for a, ja in enumerate(jambs):
        if a in used: continue
        best = None
        for b, jb in enumerate(jambs):
            if b == a or b in used: continue
            if abs(jb['z0'] - ja['z0']) > 0.05 or abs(jb['z1'] - ja['z1']) > 0.05: continue
            d = (jb['m'] - ja['m']).length
            if 1.0 < d < 4.0 and (best is None or d < best[0]): best = (d, b)
        if best is None: continue
        jb = jambs[best[1]]; used.add(a); used.add(best[1])
        t = (jb['m'] - ja['m']).normalized(); n = Vector((t.y, -t.x, 0))
        mid = (ja['m'] + jb['m']) / 2
        if n.dot(Vector((mid.x - cen.x, mid.y - cen.y, 0))) < 0: n = -n
        ua = max((p - mid).dot(t) for p in ja['c']); ub = min((p - mid).dot(t) for p in jb['c'])
        z0, z1 = ja['z0'], ja['z1']
        if ub - ua < 0.5: continue
        hit = WT_.ray_cast(Vector((mid.x, mid.y, (z0 + z1) / 2)) + n * 1.0, -n, 2.0)
        if hit[0] is None: continue
        base = Vector((hit[0].x, hit[0].y, 0))
        u0, u1 = ua, ub; uc = (u0 + u1) / 2
        quad(base, t, n, u0, u1, z0, z1, 0.03, 0)                                  # glass
        quad(base, t, n, u0, u1, z0, z0 + FW, 0.04, 1); quad(base, t, n, u0, u1, z1 - FW, z1, 0.04, 1)
        quad(base, t, n, u0, u0 + FW, z0 + FW, z1 - FW, 0.04, 1); quad(base, t, n, u1 - FW, u1, z0 + FW, z1 - FW, 0.04, 1)
        quad(base, t, n, uc - MULL / 2, uc + MULL / 2, z0 + FW, z1 - FW, 0.045, 1)  # centre mullion
        tz = z0 + (z1 - z0) * 0.72
        quad(base, t, n, u0 + FW, u1 - FW, tz - 0.03, tz + 0.03, 0.045, 1)          # transom bar
        nwin += 1
    groups = jambs
    nm = bpy.data.meshes.new(NAME); bm.to_mesh(nm); bm.free()
    nm.materials.append(GL); nm.materials.append(FR)
    ob = OB.new(NAME, nm)
    for c in wo.users_collection: c.objects.link(ob)
    ob['UNVERIFIED'] = 'S07: windows on the Wall_stucco_mission shader grid; size, glazing pattern and frames not photo-checked'
    # shader windows off on Life Hall
    fa = me.attributes['facade'].data
    for d in fa:
        if d.vector[1] > -500: d.vector = (d.vector[0], d.vector[1] - 1000.0)
    wo['s07_windows'] = NAME
    print(TAG, 'windows', nwin, 'faces', len(nm.polygons), 'groups', len(groups), flush=True)
# drip streaks on Life Hall's walls go
do = OB[DRIP]; dm = do.data; dmw = do.matrix_world
from mathutils.bvhtree import BVHTree
wbm = bmesh.new(); wbm.from_mesh(wo.data); wbm.transform(mw); tree = BVHTree.FromBMesh(wbm); wbm.free()
dbm = bmesh.new(); dbm.from_mesh(dm)
def near(f):
    c = dmw @ f.calc_center_median(); hit = tree.find_nearest(c)
    return hit[0] is not None and hit[3] < 0.5
gone = [f for f in dbm.faces if near(f)]
bmesh.ops.delete(dbm, geom=gone, context='FACES'); dbm.to_mesh(dm); dbm.free(); dm.update()
print(TAG, 'drip faces removed on Life Hall', len(gone), flush=True)
