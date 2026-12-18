# ws419 (f419a): Rebuild Susan A. Cole Hall roof (LiDAR) slot-0 (Roof_tile_or_membrane)
# from 6,867 crumpled/lumpy LiDAR triangles into crisp, flat-shaded, watertight planar
# architectural terracotta hip-and-valley roof planes (exact 24-corner orthogonal straight
# skeleton matching existing eave perimeter at z=142.930 m, uniform pitch m=0.455 / 24.5 deg
# calibrated to LiDAR ridge heights across main spine, center pavilion, and E/W wings).
# Preserves slot 1 (Eave_tile_top_soffit_under) and slot 2 (Eave_fascia_dark_wood) untouched,
# and sets uniform terracotta roofc + em_ringforce=1.0 on all new sloped faces (zero grey patches).
# Note: exact internal hip/valley geometry is UNVERIFIED architectural reconstruction from
# measured LiDAR footprint, eaves, and ridge heights.

import bpy, bmesh, math
from mathutils import Vector

THETA = math.radians(-13.2121)
U_AX = Vector((math.cos(THETA), math.sin(THETA)))
V_AX = Vector((-math.sin(THETA), math.cos(THETA)))
ORIGIN = Vector((-114.0, -98.0))

Z_EAVE = 142.930
PITCH = 0.455  # ~24.5 deg, calibrated to LiDAR ridges (main spine 148.14 m, E/W blocks 149.20 m)
EPS = 1e-6

# Exact CCW orthogonalized 24-corner eave perimeter of Susan A. Cole Hall (in building UV)
POLY = [
    ( 38.470,  -8.954),
    ( 38.470, -23.290),
    ( 52.500, -23.290),
    ( 52.500,  23.206),
    ( 24.937,  23.206),
    ( 24.937,  13.804),
    ( 12.226,  13.804),
    ( 12.226,  17.622),
    (-12.004,  17.622),
    (-12.004,  14.193),
    (-24.514,  14.193),
    (-24.514,  23.288),
    (-51.984,  23.288),
    (-51.984, -21.126),
    (-36.915, -21.126),
    (-36.915,  -8.894),
    (-10.598,  -8.894),
    (-10.598, -12.958),
    ( -4.184, -12.958),
    ( -4.184, -10.912),
    (  5.279, -10.912),
    (  5.279, -12.911),
    ( 11.067, -12.911),
    ( 11.067,  -8.954),
]

def _signed_area(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]; x1, y1 = pts[(i+1)%n]
        a += x0*y1 - x1*y0
    return 0.5 * a

def _inward_normal(p0, p1):
    dx = p1[0] - p0[0]; dy = p1[1] - p0[1]
    L = math.hypot(dx, dy)
    return (-dy / L, dx / L)

def _vertex_vel(p_prev, p_cur, p_next):
    n0 = _inward_normal(p_prev, p_cur)
    n1 = _inward_normal(p_cur, p_next)
    return (n0[0] + n1[0], n0[1] + n1[1])

def _is_reflex(p_prev, p_cur, p_next):
    dx1 = p_cur[0] - p_prev[0]; dy1 = p_cur[1] - p_prev[1]
    dx2 = p_next[0] - p_cur[0]; dy2 = p_next[1] - p_cur[1]
    return (dx1*dy2 - dy1*dx2) < -EPS

def _clean_poly(pts):
    changed = True
    pts = list(pts)
    while changed and len(pts) >= 3:
        changed = False
        out = []
        n = len(pts)
        for i in range(n):
            p_prev = pts[(i-1)%n]; p_cur = pts[i]
            if math.hypot(p_cur[0]-p_prev[0], p_cur[1]-p_prev[1]) < 1e-5:
                changed = True; continue
            out.append(p_cur)
        pts = out
        if len(pts) < 3: break
        out = []
        n = len(pts)
        for i in range(n):
            p0 = pts[(i-1)%n]; p1 = pts[i]; p2 = pts[(i+1)%n]
            dx1, dy1 = p1[0]-p0[0], p1[1]-p0[1]
            dx2, dy2 = p2[0]-p1[0], p2[1]-p1[1]
            L1 = math.hypot(dx1, dy1); L2 = math.hypot(dx2, dy2)
            if L1 < 1e-5 or L2 < 1e-5:
                changed = True; continue
            if abs((dx1*dy2 - dy1*dx2) / (L1*L2)) < 1e-5:
                changed = True; continue
            out.append(p1)
        pts = out
    return pts

def _split_touching(lps):
    for li in range(len(lps)):
        lp = lps[li]; n = len(lp)
        for i in range(n):
            for j in range(i+2, n):
                if i == 0 and j == n-1: continue
                if math.hypot(lp[i][0]-lp[j][0], lp[i][1]-lp[j][1]) < 1e-4:
                    p1 = _clean_poly(lp[i:j])
                    p2 = _clean_poly(lp[j:] + lp[:i])
                    out = lps[:li] + lps[li+1:]
                    if len(p1) >= 3 and _signed_area(p1) > 1e-4: out.append(p1)
                    if len(p2) >= 3 and _signed_area(p2) > 1e-4: out.append(p2)
                    return out, True
        for i in range(n):
            px, py = lp[i]
            for e in range(n):
                if e == i or (e+1)%n == i: continue
                a, b = lp[e], lp[(e+1)%n]
                hit = False
                if abs(a[1]-b[1]) < 1e-4 and abs(py-a[1]) < 1e-4:
                    if min(a[0], b[0]) + 1e-4 < px < max(a[0], b[0]) - 1e-4:
                        hit = True
                elif abs(a[0]-b[0]) < 1e-4 and abs(px-a[0]) < 1e-4:
                    if min(a[1], b[1]) + 1e-4 < py < max(a[1], b[1]) - 1e-4:
                        hit = True
                if hit:
                    lp_ins = lp[:e+1] + [(px, py)] + lp[e+1:]
                    ni = i if i <= e else i + 1
                    nj = e + 1
                    lo, hi = min(ni, nj), max(ni, nj)
                    p1 = _clean_poly(lp_ins[lo:hi])
                    p2 = _clean_poly(lp_ins[hi:] + lp_ins[:lo])
                    out = lps[:li] + lps[li+1:]
                    if len(p1) >= 3 and _signed_area(p1) > 1e-4: out.append(p1)
                    if len(p2) >= 3 and _signed_area(p2) > 1e-4: out.append(p2)
                    return out, True
    return lps, False

def solve_ortho_skeleton(init_poly):
    loops = [_clean_poly(init_poly)]
    t_now = 0.0
    faces = []
    step = 0
    while loops and step < 200:
        step += 1
        vels = [[_vertex_vel(lp[(i-1)%len(lp)], lp[i], lp[(i+1)%len(lp)]) for i in range(len(lp))] for lp in loops]
        min_dt = float("inf")
        for li, lp in enumerate(loops):
            n = len(lp)
            for i in range(n):
                j = (i+1)%n
                p0, p1 = lp[i], lp[j]
                v0, v1 = vels[li][i], vels[li][j]
                dx, dy = p1[0]-p0[0], p1[1]-p0[1]
                dvx, dvy = v1[0]-v0[0], v1[1]-v0[1]
                if abs(dy) < EPS:
                    if dx * dvx < -EPS:
                        dt = -dx / dvx
                        if EPS < dt < min_dt: min_dt = dt
                else:
                    if dy * dvy < -EPS:
                        dt = -dy / dvy
                        if EPS < dt < min_dt: min_dt = dt
        for li, lp in enumerate(loops):
            n = len(lp)
            for i in range(n):
                if not _is_reflex(lp[(i-1)%n], lp[i], lp[(i+1)%n]): continue
                rx, ry = lp[i]; rvx, rvy = vels[li][i]
                for lj, lp2 in enumerate(loops):
                    m = len(lp2)
                    for e in range(m):
                        if li == lj and (e == i or (e+1)%m == i): continue
                        p0, p1 = lp2[e], lp2[(e+1)%m]
                        v0, v1 = vels[lj][e], vels[lj][(e+1)%m]
                        enx, eny = _inward_normal(p0, p1)
                        if abs(p1[1] - p0[1]) < EPS:
                            rel_vy = rvy - eny
                            if abs(rel_vy) > EPS:
                                dt = (p0[1] - ry) / rel_vy
                                if EPS < dt < min_dt + 1e-7:
                                    hx = rx + rvx * dt
                                    x0 = p0[0] + v0[0] * dt; x1 = p1[0] + v1[0] * dt
                                    if min(x0, x1) - 1e-5 <= hx <= max(x0, x1) + 1e-5:
                                        if dt < min_dt: min_dt = dt
                        else:
                            rel_vx = rvx - enx
                            if abs(rel_vx) > EPS:
                                dt = (p0[0] - rx) / rel_vx
                                if EPS < dt < min_dt + 1e-7:
                                    hy = ry + rvy * dt
                                    y0 = p0[1] + v0[1] * dt; y1 = p1[1] + v1[1] * dt
                                    if min(y0, y1) - 1e-5 <= hy <= max(y0, y1) + 1e-5:
                                        if dt < min_dt: min_dt = dt
        if not math.isfinite(min_dt) or min_dt <= EPS:
            break
        t_next = t_now + min_dt
        new_loops = []
        for li, lp in enumerate(loops):
            n = len(lp)
            adv = [(lp[i][0] + vels[li][i][0]*min_dt, lp[i][1] + vels[li][i][1]*min_dt) for i in range(n)]
            for i in range(n):
                j = (i+1)%n
                a0 = (lp[i][0], lp[i][1], t_now)
                a1 = (lp[j][0], lp[j][1], t_now)
                b1 = (adv[j][0], adv[j][1], t_next)
                b0 = (adv[i][0], adv[i][1], t_next)
                if math.hypot(b1[0]-b0[0], b1[1]-b0[1]) < 1e-5:
                    bm = ((b0[0]+b1[0])*0.5, (b0[1]+b1[1])*0.5, t_next)
                    faces.append([a0, a1, bm])
                else:
                    faces.append([a0, a1, b1, b0])
            new_loops.append(adv)
        cleaned = [c for lp in new_loops if len(c := _clean_poly(lp)) >= 3 and _signed_area(c) > 1e-4]
        did = True
        while did:
            cleaned, did = _split_touching(cleaned)
        loops = cleaned
        t_now = t_next
    return faces, t_now

roof_ob = bpy.data.objects.get("Susan A. Cole Hall roof (LiDAR)")
assert roof_ob is not None, "Missing Susan A. Cole Hall roof (LiDAR)"
me = roof_ob.data
inv_mw = roof_ob.matrix_world.inverted()

def uvz_local(u, v, z):
    wx = ORIGIN.x + u * U_AX.x + v * V_AX.x
    wy = ORIGIN.y + u * U_AX.y + v * V_AX.y
    return inv_mw @ Vector((wx, wy, z))

faces_uvt, t_max = solve_ortho_skeleton(POLY)
assert len(faces_uvt) > 100, f"Unexpected skeleton face count: {len(faces_uvt)}"

bm = bmesh.new()
bm.from_mesh(me)

# Delete ONLY slot-0 faces (keep slots 1 & 2 eave soffit + fascia untouched)
old_m0 = [f for f in bm.faces if f.material_index == 0]
old_cnt = len(old_m0)
bmesh.ops.delete(bm, geom=old_m0, context="FACES")

# Remove any isolated verts left behind from slot-0 deletion
iso_verts = [v for v in bm.verts if not v.link_faces]
if iso_verts:
    bmesh.ops.delete(bm, geom=iso_verts, context="VERTS")

# Add exact planar roof faces with welded shared vertices
v_cache = {}
def get_v(u, v, t):
    key = (round(u, 4), round(v, 4), round(t, 4))
    bv = v_cache.get(key)
    if bv is None:
        z = Z_EAVE + PITCH * t
        bv = bm.verts.new(uvz_local(u, v, z))
        v_cache[key] = bv
    return bv

new_faces = []
for f_pts in faces_uvt:
    bvs = [get_v(u, v, t) for (u, v, t) in f_pts]
    # Ensure unique verts
    if len(set(bvs)) >= 3:
        try:
            f = bm.faces.new(bvs)
            f.material_index = 0
            f.smooth = False
            new_faces.append(f)
        except ValueError:
            pass

bmesh.ops.recalc_face_normals(bm, faces=new_faces)
for f in new_faces:
    if f.normal.z < 0:
        f.normal_flip()

bm.to_mesh(me)
bm.free()
me.update()

# Set uniform warm terracotta roofc on all vertices belonging to slot-0 faces,
# and em_ringforce=1.0 on all slot-0 faces so zero grey patches appear.
rc = me.attributes.get("roofc")
if rc is None:
    rc = me.attributes.new("roofc", "FLOAT_COLOR", "POINT")
m0_vidxs = set()
for p in me.polygons:
    if p.material_index == 0:
        for vi in p.vertices:
            m0_vidxs.add(vi)
for vi in m0_vidxs:
    rc.data[vi].color = (0.33, 0.18, 0.14, 1.0)

em = me.attributes.get("em_ringforce")
if em is None:
    em = me.attributes.new("em_ringforce", "FLOAT", "FACE")
for p in me.polygons:
    if p.material_index == 0:
        em.data[p.index].value = 1.0

me.update()
print(f"F419 Cole Hall roof rebuilt: old_m0={old_cnt} -> new_m0={len(new_faces)}, total_F={len(me.polygons)}, max_Z={Z_EAVE + PITCH * t_max:.3f}")

# --- 2. Extend central cupola base plinth on TW_Cole_roof_towers_UNVERIFIED down to z=146.50 m ---
# The central cupola plinth bottom sat at z=149.00 m (floating ~0.85 m above the clean central ridge);
# extending its 4 bottom vertices to z=146.50 m seats it solidly into the planar ridge (matching the
# two wing cupolas whose bases extend to z=146.30 m).
tw_ob = bpy.data.objects.get("TW_Cole_roof_towers_UNVERIFIED")
assert tw_ob is not None, "Missing TW_Cole_roof_towers_UNVERIFIED"
tw_mw = tw_ob.matrix_world
tw_inv = tw_mw.inverted()
lowered = 0
for v in tw_ob.data.vertices:
    w = tw_mw @ v.co
    if -115.5 <= w.x <= -111.0 and -97.8 <= w.y <= -93.2 and abs(w.z - 149.0) < 0.05:
        w.z = 146.50
        v.co = tw_inv @ w
        lowered += 1
tw_ob.data.update()
assert lowered == 4, f"Expected 4 central cupola base verts lowered, got {lowered}"
print(f"F419 central cupola plinth extended: lowered={lowered} verts to z=146.50")
