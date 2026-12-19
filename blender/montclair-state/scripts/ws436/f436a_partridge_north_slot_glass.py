# FNORTH15 glaze the window slots of Partridge Hall's north end wall (main .blend CHAIN script).
#
# Cause of the "slanted slivers and hairlines" on the long wall left of the University Hall gable
# (pose uh_gable): that wall is Partridge Hall's north end. There the stucco precast frame ("TX Partridge
# precast frame: piers, spandrels, top band, plinth") leaves 16 openings (4 columns x 4 floors, 1.3 m
# wide), and behind them sits "TX Partridge core: dark glazing behind frame (UNVERIFIED)", whose north
# face WS25 re-tinted to the walls' cream stucco. So each opening is cream wall 0.15-0.65 m behind cream
# wall: seen along the wall, only its lit sill (pale) and shaded head (dark) show, as loose slanted
# parallelograms, plus thin lines at the opening edges.
# Fix: a pane of the Partridge window glass (WS26_Partridge_window_glass, as in its punched windows on
# the other faces) at the back of each opening, 2 cm in front of the core and 6 cm larger all round so
# its edges tuck behind the frame. Panes are appended to the WS26_Partridge_window_glass object: no new
# material, texture or object. Openings are found by ray casts against the frame, the core and the
# WS26 infill: a cell counts when the first thing behind the wall line is the core.
# Prints one line starting with FNORTH15.
import bpy, bmesh, os, json
from mathutils import Vector

ARC = "TX Partridge precast frame: piers, spandrels, top band, plinth "
SHELLS = ("WS26_Partridge_infill_stucco_JoePhoto",)
CORE = "TX Partridge core: dark glazing behind frame (UNVERIFIED)"
GLASS = "WS26_Partridge_window_glass"
for nm in (ARC, CORE, GLASS) + SHELLS:
    if bpy.data.objects.get(nm) is None:
        raise SystemExit("FNORTH15 missing object " + nm)
arc, core, gl = bpy.data.objects[ARC], bpy.data.objects[CORE], bpy.data.objects[GLASS]
if gl.get("fnorth15"):
    raise SystemExit("FNORTH15 already applied")
if len(gl.data.materials) < 1 or gl.data.materials[0].name != GLASS:
    raise SystemExit("FNORTH15 unexpected material on " + GLASS)

# the north end wall (the arcade object wraps round from the east front): outward normal measured on
# main's t_-1_1 tile, (0.063, 0.998) in plan; only arcade faces facing that way are used.
mw = arc.matrix_world
nm3 = mw.to_3x3().inverted().transposed()
N = Vector((0.0631, 0.998, 0.0)).normalized()
U = Vector((N.y, -N.x, 0.0))
front, ss, zs = -1e9, [], []
for p in arc.data.polygons:
    n = (nm3 @ p.normal).normalized()
    if n.dot(N) < 0.99:
        continue
    for vi in p.vertices:
        w = mw @ arc.data.vertices[vi].co
        front = max(front, w.dot(N)); ss.append(w.dot(U)); zs.append(w.z)
s0, s1, z0, z1 = min(ss), max(ss), min(zs), max(zs)

STEP, LIFT = 0.1, 0.3
ns, nz = int((s1 - s0) / STEP), int((z1 - z0) / STEP)
casters = []
for ob in (arc, core) + tuple(bpy.data.objects[n] for n in SHELLS):
    m = ob.matrix_world
    casters.append((ob, m, m.inverted(), m.to_3x3().inverted()))


def first_hit(o, d):
    best = None
    for ob, m, mi, mi3 in casters:
        ok, loc, _n, _i = ob.ray_cast(mi @ o, (mi3 @ d).normalized(), distance=1e4)
        if ok:
            w = m @ loc
            t = (w - o).length
            if best is None or t < best[0]:
                best = (t, ob, w)
    return best


cells = {}
for i in range(1, ns):
    for k in range(1, nz):
        s, z = s0 + i * STEP, z0 + k * STEP
        o = U * s + N * (front + LIFT)
        o.z = z
        h = first_hit(o, -N)
        if h is None or h[1] is not core or h[0] > LIFT + 1.0:
            continue
        depth = front - h[2].dot(N)
        if 0.12 < depth < 1.0:
            cells[(i, k)] = depth

# connected slots -> rectangles
seen, slots = set(), []
for c in cells:
    if c in seen:
        continue
    stack, comp = [c], []
    seen.add(c)
    while stack:
        a = stack.pop(); comp.append(a)
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            b = (a[0] + d[0], a[1] + d[1])
            if b in cells and b not in seen:
                seen.add(b); stack.append(b)
    i0, i1 = min(a[0] for a in comp), max(a[0] for a in comp)
    k0, k1 = min(a[1] for a in comp), max(a[1] for a in comp)
    w, h = (i1 - i0 + 1) * STEP, (k1 - k0 + 1) * STEP
    fill = len(comp) / float((i1 - i0 + 1) * (k1 - k0 + 1))
    if w < 0.5 or h < 0.5 or fill < 0.85:
        continue
    depth = sorted(cells[a] for a in comp)[len(comp) // 2]
    slots.append((s0 + (i0 - 0.5) * STEP - 0.06, s0 + (i1 + 0.5) * STEP + 0.06,
                  z0 + (k0 - 0.5) * STEP - 0.06, z0 + (k1 + 0.5) * STEP + 0.06, front - depth + 0.02))
if not slots:
    raise SystemExit("FNORTH15 found no open slots on %s (N %.3f %.3f, front %.2f, s %.1f..%.1f, z %.1f..%.1f, %d slot cells)" % (ARC, N.x, N.y, front, s0, s1, z0, z1, len(cells)))

inv = gl.matrix_world.inverted()
bm = bmesh.new()
bm.from_mesh(gl.data)
quads = []
for (a0, a1, b0, b1, d) in slots:
    corners = []
    for (s, z) in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
        w = U * s + N * d
        w.z = z
        corners.append(w)
    if (corners[1] - corners[0]).cross(corners[3] - corners[0]).dot(N) < 0:
        corners.reverse()
    f = bm.faces.new([bm.verts.new(inv @ w) for w in corners])
    f.material_index = 0
    quads.append([list(w) for w in corners])
bm.to_mesh(gl.data)
bm.free()
gl.data.update()
gl["fnorth15"] = len(slots)
if os.environ.get("FNORTH15_DUMP"):  # preview only: the panes in world coordinates
    with open(os.environ["FNORTH15_DUMP"], "w") as fh:
        json.dump(quads, fh)
print("FNORTH15 glazed %d Partridge north-end openings (+%d tris); wall normal (%.3f, %.3f), front %.2f; slot sizes %s" % (
    len(slots), 2 * len(slots), N.x, N.y, front,
    sorted(set("%.1fx%.1f" % (a1 - a0 - 0.12, b1 - b0 - 0.12) for (a0, a1, b0, b1, d) in slots))))
