import math

# Exact orthogonalization of the 24 measured Cole Hall roof eave corners (CCW in building UV frame)
# Grouping nearly-equal U and V coordinates (max shift <= 0.055 m, well inside 0.5 m eave)
# Let's check exact U and V values from insp419b:
# U lines:
#   U_W_OUT = -51.984  (avg of -52.036, -51.931)
#   U_W_S_IN = -36.915 (avg of -36.901, -36.928)
#   U_W_N_IN = -24.514 (avg of -24.505, -24.522)
#   U_CN_W = -12.004   (avg of -12.008, -11.999)
#   U_BEL_W_OUT = -10.598 (avg of -10.605, -10.592)
#   U_BEL_W_IN = -4.184   (avg of -4.185, -4.183)
#   U_BEL_E_IN =  5.279   (avg of  5.280,  5.278)
#   U_BEL_E_OUT = 11.067  (exact!)
#   U_CN_E = 12.226       (avg of 12.228, 12.224)
#   U_E_N_IN = 24.937     (avg of 24.935, 24.939)
#   U_E_S_IN = 38.470     (avg of 38.469, 38.472)
#   U_E_OUT = 52.500      (avg of 52.493, 52.506)
# V lines:
#   V_E_S = -23.290       (avg of -23.277, -23.302)
#   V_W_S = -21.126       (avg of -21.129, -21.124)
#   V_BEL_W_S = -12.958   (avg of -12.958, -12.959)
#   V_BEL_E_S = -12.911   (avg of -12.906, -12.916)
#   V_GABLE_S = -10.912   (avg of -10.908, -10.915)
#   V_MAIN_S_W = -8.894   (avg of -8.903, -8.886)
#   V_MAIN_S_E = -8.954   (avg of -8.979, -8.930)
#   V_MAIN_N_E = 13.804   (avg of 13.796, 13.813)
#   V_MAIN_N_W = 14.193   (avg of 14.191, 14.195)
#   V_CN_N = 17.622       (avg of 17.610, 17.633)
#   V_E_N = 23.206        (avg of 23.174, 23.237)
#   V_W_N = 23.288        (avg of 23.295, 23.281)

# Build exact CCW orthogonal polygon (reversed from CW RAW):
POLY = [
    ( 38.470,  -8.954), # 23
    ( 38.470, -23.290), # 22
    ( 52.500, -23.290), # 21
    ( 52.500,  23.206), # 20
    ( 24.937,  23.206), # 19
    ( 24.937,  13.804), # 18
    ( 12.226,  13.804), # 17
    ( 12.226,  17.622), # 16
    (-12.004,  17.622), # 15
    (-12.004,  14.193), # 14
    (-24.514,  14.193), # 13
    (-24.514,  23.288), # 12
    (-51.984,  23.288), # 11
    (-51.984, -21.126), # 10
    (-36.915, -21.126), # 9
    (-36.915,  -8.894), # 8
    (-10.598,  -8.894), # 7
    (-10.598, -12.958), # 6
    ( -4.184, -12.958), # 5
    ( -4.184, -10.912), # 4
    (  5.279, -10.912), # 3
    (  5.279, -12.911), # 2
    ( 11.067, -12.911), # 1
    ( 11.067,  -8.954), # 0
]

EPS = 1e-6

def signed_area(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]; x1, y1 = pts[(i+1)%n]
        a += x0*y1 - x1*y0
    return 0.5 * a

def edge_inward_normal(p0, p1):
    # CCW polygon -> inward normal is left normal (-dy, dx) / L
    dx = p1[0] - p0[0]; dy = p1[1] - p0[1]
    L = math.hypot(dx, dy)
    return (-dy / L, dx / L)

def vertex_vel(p_prev, p_cur, p_next):
    n0 = edge_inward_normal(p_prev, p_cur)
    n1 = edge_inward_normal(p_cur, p_next)
    # Orthogonal edges: n0 and n1 are perpendicular unit vectors, so velocity = n0 + n1!
    return (n0[0] + n1[0], n0[1] + n1[1])

def is_reflex(p_prev, p_cur, p_next):
    # Cross product < 0 means right turn (reflex for CCW)
    dx1 = p_cur[0] - p_prev[0]; dy1 = p_cur[1] - p_prev[1]
    dx2 = p_next[0] - p_cur[0]; dy2 = p_next[1] - p_cur[1]
    return (dx1*dy2 - dy1*dx2) < -EPS

def clean_poly(pts):
    # Remove consecutive duplicate vertices and collinear vertices (180-deg or 0-deg)
    changed = True
    pts = list(pts)
    while changed and len(pts) >= 3:
        changed = False
        out = []
        n = len(pts)
        for i in range(n):
            p_prev = pts[(i-1)%n]
            p_cur = pts[i]
            if math.hypot(p_cur[0]-p_prev[0], p_cur[1]-p_prev[1]) < 1e-5:
                changed = True
                continue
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
            cross = (dx1*dy2 - dy1*dx2) / (L1*L2)
            if abs(cross) < 1e-5:
                changed = True; continue
            out.append(p1)
        pts = out
    return pts

def solve_ortho_skeleton(init_poly):
    # Returns list of 3D faces: each face is list of (u, v, t) tuples (3 or 4 verts)
    loops = [clean_poly(init_poly)]
    t_now = 0.0
    faces = []
    step = 0

    while loops and step < 200:
        step += 1
        # Compute velocities for every vertex in every loop
        vels = []
        for lp in loops:
            n = len(lp)
            vels.append([vertex_vel(lp[(i-1)%n], lp[i], lp[(i+1)%n]) for i in range(n)])

        # Find earliest positive event time dt
        min_dt = float("inf")

        # 1. Edge collapse events
        for li, lp in enumerate(loops):
            n = len(lp)
            for i in range(n):
                j = (i+1) % n
                p0, p1 = lp[i], lp[j]
                v0, v1 = vels[li][i], vels[li][j]
                dx, dy = p1[0]-p0[0], p1[1]-p0[1]
                dvx, dvy = v1[0]-v0[0], v1[1]-v0[1]
                # Edge shrinks along its axis:
                if abs(dy) < EPS:  # horizontal
                    if dx * dvx < -EPS:
                        dt = -dx / dvx
                        if dt > EPS and dt < min_dt:
                            min_dt = dt
                else:  # vertical
                    if dy * dvy < -EPS:
                        dt = -dy / dvy
                        if dt > EPS and dt < min_dt:
                            min_dt = dt

        # 2. Split events (reflex vertex hitting an opposite non-adjacent edge)
        for li, lp in enumerate(loops):
            n = len(lp)
            for i in range(n):
                if not is_reflex(lp[(i-1)%n], lp[i], lp[(i+1)%n]):
                    continue
                rx, ry = lp[i]
                rvx, rvy = vels[li][i]
                for lj, lp2 in enumerate(loops):
                    m = len(lp2)
                    for e in range(m):
                        if li == lj and (e == i or (e+1)%m == i):
                            continue
                        p0, p1 = lp2[e], lp2[(e+1)%m]
                        v0, v1 = vels[lj][e], vels[lj][(e+1)%m]
                        enx, eny = edge_inward_normal(p0, p1)
                        # Horizontal edge (p0.y == p1.y, moves by eny)
                        if abs(p1[1] - p0[1]) < EPS:
                            rel_vy = rvy - eny
                            if abs(rel_vy) > EPS:
                                dt = (p0[1] - ry) / rel_vy
                                if dt > EPS and dt < min_dt + 1e-7:
                                    # Check if hit x is within moving segment [x0(dt), x1(dt)]
                                    hx = rx + rvx * dt
                                    x0 = p0[0] + v0[0] * dt
                                    x1 = p1[0] + v1[0] * dt
                                    if min(x0, x1) - 1e-5 <= hx <= max(x0, x1) + 1e-5:
                                        if dt < min_dt:
                                            min_dt = dt
                        else:  # Vertical edge
                            rel_vx = rvx - enx
                            if abs(rel_vx) > EPS:
                                dt = (p0[0] - rx) / rel_vx
                                if dt > EPS and dt < min_dt + 1e-7:
                                    hy = ry + rvy * dt
                                    y0 = p0[1] + v0[1] * dt
                                    y1 = p1[1] + v1[1] * dt
                                    if min(y0, y1) - 1e-5 <= hy <= max(y0, y1) + 1e-5:
                                        if dt < min_dt:
                                            min_dt = dt

        if not math.isfinite(min_dt) or min_dt <= EPS:
            print(f"Stopped at step {step}, min_dt={min_dt}")
            break

        t_next = t_now + min_dt

        # Advance all loops to t_next and emit planar swept faces!
        new_loops = []
        for li, lp in enumerate(loops):
            n = len(lp)
            adv = [(lp[i][0] + vels[li][i][0]*min_dt, lp[i][1] + vels[li][i][1]*min_dt) for i in range(n)]
            for i in range(n):
                j = (i+1) % n
                a0 = (lp[i][0], lp[i][1], t_now)
                a1 = (lp[j][0], lp[j][1], t_now)
                b1 = (adv[j][0], adv[j][1], t_next)
                b0 = (adv[i][0], adv[i][1], t_next)
                # Check if top edge collapsed
                if math.hypot(b1[0]-b0[0], b1[1]-b0[1]) < 1e-5:
                    bm = ((b0[0]+b1[0])*0.5, (b0[1]+b1[1])*0.5, t_next)
                    faces.append([a0, a1, bm])
                else:
                    faces.append([a0, a1, b1, b0])
            new_loops.append(adv)

        # Handle split events at t_next: check if any vertex of any loop lies on a non-adjacent edge of any loop
        # First collapse zero-length edges in each loop
        cleaned = []
        for lp in new_loops:
            c = clean_poly(lp)
            if len(c) >= 3 and signed_area(c) > 1e-4:
                cleaned.append(c)

        # Now split any loop where a vertex touches a non-adjacent edge or another vertex
        # (Iterative splitting until all loops are simple)
        def split_touching(lps):
            for li in range(len(lps)):
                lp = lps[li]
                n = len(lp)
                # Check vertex-to-vertex touch within same loop
                for i in range(n):
                    for j in range(i+2, n):
                        if i == 0 and j == n-1: continue
                        if math.hypot(lp[i][0]-lp[j][0], lp[i][1]-lp[j][1]) < 1e-4:
                            p1 = clean_poly(lp[i:j])
                            p2 = clean_poly(lp[j:] + lp[:i])
                            out = lps[:li] + lps[li+1:]
                            if len(p1) >= 3 and signed_area(p1) > 1e-4: out.append(p1)
                            if len(p2) >= 3 and signed_area(p2) > 1e-4: out.append(p2)
                            return out, True
                # Check vertex-to-edge touch within same loop
                for i in range(n):
                    px, py = lp[i]
                    for e in range(n):
                        if e == i or (e+1)%n == i: continue
                        a, b = lp[e], lp[(e+1)%n]
                        if abs(a[1]-b[1]) < 1e-4 and abs(py-a[1]) < 1e-4:
                            if min(a[0], b[0]) + 1e-4 < px < max(a[0], b[0]) - 1e-4:
                                # Insert (px, py) after e and split
                                lp_ins = lp[:e+1] + [(px, py)] + lp[e+1:]
                                ni = i if i <= e else i + 1
                                nj = e + 1
                                lo, hi = min(ni, nj), max(ni, nj)
                                p1 = clean_poly(lp_ins[lo:hi])
                                p2 = clean_poly(lp_ins[hi:] + lp_ins[:lo])
                                out = lps[:li] + lps[li+1:]
                                if len(p1) >= 3 and signed_area(p1) > 1e-4: out.append(p1)
                                if len(p2) >= 3 and signed_area(p2) > 1e-4: out.append(p2)
                                return out, True
                        elif abs(a[0]-b[0]) < 1e-4 and abs(px-a[0]) < 1e-4:
                            if min(a[1], b[1]) + 1e-4 < py < max(a[1], b[1]) - 1e-4:
                                lp_ins = lp[:e+1] + [(px, py)] + lp[e+1:]
                                ni = i if i <= e else i + 1
                                nj = e + 1
                                lo, hi = min(ni, nj), max(ni, nj)
                                p1 = clean_poly(lp_ins[lo:hi])
                                p2 = clean_poly(lp_ins[hi:] + lp_ins[:lo])
                                out = lps[:li] + lps[li+1:]
                                if len(p1) >= 3 and signed_area(p1) > 1e-4: out.append(p1)
                                if len(p2) >= 3 and signed_area(p2) > 1e-4: out.append(p2)
                                return out, True
            return lps, False

        did = True
        while did:
            cleaned, did = split_touching(cleaned)

        loops = cleaned
        t_now = t_next

    return faces, t_now, step

faces, t_max, steps = solve_ortho_skeleton(POLY)
print(f"Solved in {steps} steps: {len(faces)} planar faces, t_max={t_max:.3f} m")
print(f"Predicted max Z (m=0.443): {142.930 + 0.443 * t_max:.3f} m")

# Verify total XY area of faces == POLY area
def face_xy_area(f):
    return signed_area([(p[0], p[1]) for p in f])
tot_area = sum(face_xy_area(f) for f in faces)
print(f"POLY area = {signed_area(POLY):.4f}, faces XY sum = {tot_area:.4f}, diff = {abs(tot_area - signed_area(POLY)):.6f}")
