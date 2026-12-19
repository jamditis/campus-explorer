# ws425a: fill the Memorial Auditorium SE lawn holes again (the ws421 result; f421a.py was never committed).
# QM_terrain_band_to_DTM_cut on Terrain_LiDAR_DTM_1m cuts strips (x 69..97, y 64..99) and two pockets ((61,128), (57,146))
# that QM_terrain_band_underlay_UNVERIFIED does not cover, so the ground shows black voids. This finds every 0.5 m cell
# with no terrain or underlay surface and nothing else below it either (a courtyard floor or slab is not a void)
# and adds smooth grass quads to the underlay (slot 0), heights solved from
# the surrounding ground (Laplace), 1.5 cm below it, with UVs fitted to the nearby underlay UVs.
# Runs in the ws208/merge208.py CHAIN (modifiers are off there; this turns on only the two objects' own while it measures).
import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TAG = 'F425A'
STEP = 0.5
TUCK = 0.015
BOXES = {'lawn': (64.0, 101.0, 60.0, 103.0), 'pocket128': (52.0, 74.0, 119.0, 137.0), 'pocket146': (50.0, 64.0, 139.0, 153.0)}
try:
    TER = bpy.data.objects['Terrain_LiDAR_DTM_1m']
    UND = bpy.data.objects['QM_terrain_band_underlay_UNVERIFIED']
except KeyError as e:
    raise SystemExit(f'{TAG} missing object {e}')


def trees():
    keep = []
    for o in (TER, UND):
        for m in o.modifiers:
            keep.append((m, m.show_viewport))
            m.show_viewport = True
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    out = []
    for o in (TER, UND):
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        mw = o.matrix_world
        out.append(BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]))
        e.to_mesh_clear()
    for m, v in keep:
        m.show_viewport = v
    return out


def ground(ts, x, y):
    # 1 mm off the grid: a ray exactly on a quad corner or edge can slip between two faces
    o = Vector((x + 0.0011, y + 0.0007, 600.0))
    zs = [h[0].z for h in (t.ray_cast(o, Vector((0, 0, -1))) for t in ts) if h[0] is not None]
    return max(zs) if zs else None


def grid(box):
    x0, x1, y0, y1 = box
    xs = np.arange(x0, x1 + 1e-6, STEP)
    ys = np.arange(y0, y1 + 1e-6, STEP)
    return xs, ys


def others(box):
    # every other mesh near the box (as stored: modifiers are off in this chain); a point with no terrain or underlay
    # over something of theirs (a courtyard floor, a path, a slab) is not a void
    x0, x1, y0, y1 = box
    out = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o in (TER, UND) or not o.data.polygons or o.hide_render:
            continue
        if any(c.name.startswith('Trees') for c in o.users_collection):  # a canopy or trunk is not ground
            continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if max(v.x for v in bb) < x0 - 1 or min(v.x for v in bb) > x1 + 1 or max(v.y for v in bb) < y0 - 1 or min(v.y for v in bb) > y1 + 1:
            continue
        mw = o.matrix_world
        out.append((o.name, BVHTree.FromPolygons([mw @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])))
    return out


def void(oth, x, y, top):
    # nothing at all below `top` here: the black void the band cut leaves (returns the blocking object's name otherwise)
    o = Vector((x + 0.0011, y + 0.0007, top))
    for name, t in oth:
        if t.ray_cast(o, Vector((0, 0, -1)), 80.0)[0] is not None:
            return name
    return None


def holes(ts, oth, box, why=None):
    xs, ys = grid(box)
    z = np.full((len(xs), len(ys)), np.nan)
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            g = ground(ts, x, y)
            if g is not None:
                z[i, j] = g
    fallback = np.nanmax(z) if (~np.isnan(z)).any() else 600.0

    def top(i, j):
        w = z[max(0, i - 3):i + 4, max(0, j - 3):j + 4]
        return (np.nanmax(w) if (~np.isnan(w)).any() else fallback) + 0.5

    def is_void(x, y, t):
        name = void(oth, x, y, t)
        if name is not None and why is not None:
            why[name] = why.get(name, 0) + 1
        return name is None
    pv = np.zeros(z.shape, bool)
    for i, j in zip(*np.nonzero(np.isnan(z))):
        pv[i, j] = is_void(xs[i], ys[j], top(i, j))
    cen = np.zeros((len(xs) - 1, len(ys) - 1), bool)
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cx, cy = xs[i] + STEP / 2, ys[j] + STEP / 2
            cen[i, j] = ground(ts, cx, cy) is None and is_void(cx, cy, top(i, j))
    cells = cen | pv[:-1, :-1] | pv[1:, :-1] | pv[:-1, 1:] | pv[1:, 1:]
    return xs, ys, z, cells


def solve(z):
    # Laplace fill of the unknown corners from the known ground around them
    known = ~np.isnan(z)
    if not known.any():
        raise SystemExit(f'{TAG} no ground around a hole region')
    f = np.where(known, z, np.nanmean(z))
    for _ in range(4000):
        p = np.pad(f, 1, mode='edge')
        avg = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4
        nf = np.where(known, z, avg)
        if np.abs(nf - f).max() < 1e-5:
            f = nf
            break
        f = nf
    return f


def uv_fit(box):
    me = UND.data
    uvl = me.uv_layers.active
    if uvl is None:
        raise SystemExit(f'{TAG} underlay has no UV layer')
    mw = UND.matrix_world
    x0, x1, y0, y1 = box
    A, U = [], []
    for pad in (10.0, 30.0, 80.0):
        A, U = [], []
        for p in me.polygons:
            for li in p.loop_indices:
                w = mw @ me.vertices[me.loops[li].vertex_index].co
                if x0 - pad <= w.x <= x1 + pad and y0 - pad <= w.y <= y1 + pad:
                    A.append((w.x, w.y, 1.0))
                    U.append(tuple(uvl.data[li].uv))
        if len(A) >= 12:
            break
    if len(A) < 12:
        raise SystemExit(f'{TAG} too few underlay UVs near {box}')
    A, U = np.array(A), np.array(U)
    coef, *_ = np.linalg.lstsq(A, U, rcond=None)
    err = np.abs(A @ coef - U).max()
    return coef, err


ts = trees()
oth = {name: others(box) for name, box in BOXES.items()}
plan = []
for name, box in BOXES.items():
    why = {}
    xs, ys, z, cells = holes(ts, oth[name], box, why)
    print(TAG, name, 'not void (other surface below):', sorted(why.items(), key=lambda kv: -kv[1])[:6], flush=True)
    if not cells.any():
        print(TAG, name, 'no holes', flush=True)
        continue
    need = np.zeros_like(z, bool)
    need[:-1, :-1] |= cells
    need[1:, :-1] |= cells
    need[:-1, 1:] |= cells
    need[1:, 1:] |= cells
    zz = solve(z) - TUCK
    coef, err = uv_fit(box)
    plan.append((name, xs, ys, zz, cells, coef))
    print(TAG, name, 'hole cells', int(cells.sum()), 'unknown corners', int((np.isnan(z) & need).sum()), f'uv fit err {err:.2e}', flush=True)

if UND.data.users > 1:
    raise SystemExit(f'{TAG} underlay mesh is shared ({UND.data.users} users)')
bm = bmesh.new()
bm.from_mesh(UND.data)
uvl = bm.loops.layers.uv.active
inv = UND.matrix_world.inverted()
added = 0
for name, xs, ys, zz, cells, coef in plan:
    vid = {}

    def vert(i, j):
        if (i, j) not in vid:
            vid[(i, j)] = bm.verts.new(inv @ Vector((xs[i], ys[j], zz[i, j])))
        return vid[(i, j)]
    for i, j in zip(*np.nonzero(cells)):
        f = bm.faces.new((vert(i, j), vert(i + 1, j), vert(i + 1, j + 1), vert(i, j + 1)))
        f.material_index = 0
        f.smooth = True
        for lp in f.loops:
            w = UND.matrix_world @ lp.vert.co
            lp[uvl].uv = tuple(np.array((w.x, w.y, 1.0)) @ coef)
        added += 1
bm.normal_update()
bm.to_mesh(UND.data)
bm.free()
UND.data.update()

left = 0
ts = trees()
for name, box in BOXES.items():
    xs, ys, z, cells = holes(ts, oth[name], box)
    for i, j in zip(*np.nonzero(cells)):
        print(TAG, 'left', name, f'cell x {xs[i]:.2f} y {ys[j]:.2f}', 'corner z', [None if np.isnan(v) else round(float(v), 3) for v in (z[i, j], z[i + 1, j], z[i, j + 1], z[i + 1, j + 1])], flush=True)
    left += int(cells.sum())
print(TAG, 'done: added', added, 'quads to', UND.name, 'slot0', UND.material_slots[0].name if UND.material_slots else None, 'holes left', left, flush=True)
if left:
    raise SystemExit(f'{TAG} {left} hole cells remain')
