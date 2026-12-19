# cm_roof_coplanar.py (sbx-cemid): roof faces that lie within GAP above another upward roof face flicker against it
# in the viewer and read as broken dotted lines ("stitching"): Dickson's walk pads, Schmitt's membrane deck on its
# LiDAR roof, Dickson's LiDAR roof on the wing roof strip, doubled faces inside the CCIS and Life Hall roofs.
# Found by geometry (ray down from every upward face at roof level), not by eye. Fix:
#   two objects           -> lift the smaller one (roof furniture: pads, strips, copings, decks), whole object, so it
#                            ends LIFT above the larger; rescan and repeat so a lifted piece never lands on a third
#                            (an object never rises more than MAXLIFT in total)
#   same mesh             -> an upper face lying wholly over the same mesh within GAP (centre and corners nudged
#                            5 cm inward): deleted if it has the material below it (a sliver strip laid on a deck
#                            that continues under it: the Life Hall seam), raised by LIFT if it is another material
#                            (flashing). A same-material face that bridges a gap in the deck (not wholly over it)
#                            stays put: same material shades identically, and moving it (down or up) drew new seams.
# Roof level only: z > ZMIN, and both objects named like roofs and roof furniture (ground, trees, interiors excluded).
import bpy, bmesh, re
from mathutils import Vector
from mathutils.bvhtree import BVHTree
GAP, LIFT, ZMIN, RAISEFILL, MAXLIFT = 0.04, 0.06, 139.0, 0.05, 0.12
ROOFY = re.compile(r"roof|deck|walkpad|parapet|coping|RTU|vent|fan|tier_|step_wall|membrane", re.I)
NOT = re.compile(r"interior|ceiling|soffit|slab|rug|carpet|hallway|counter|tree|terrain|ground|paving|walk_|footway|window|glass|pane|fanlight|Red Hawk|rhd_|Feliciano", re.I)
obs = []
for ob in bpy.data.objects:
    if ob.type != 'MESH' or ob.hide_render or not ROOFY.search(ob.name) or NOT.search(ob.name): continue
    bb = [ob.matrix_world @ Vector(b) for b in ob.bound_box]
    box = (min(b.x for b in bb), min(b.y for b in bb), min(b.z for b in bb), max(b.x for b in bb), max(b.y for b in bb), max(b.z for b in bb))
    if box[5] > ZMIN: obs.append((ob, box))
trees = {}
def tree(ob):
    if ob.name not in trees:
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world)
        trees[ob.name] = BVHTree.FromBMesh(bm); bm.free()
    return trees[ob.name]
down = Vector((0, 0, -1))
def up_area(ob):
    R = ob.matrix_world.to_3x3(); sc = ob.matrix_world.to_scale()
    return sum(p.area for p in ob.data.polygons if (R @ p.normal).normalized().z > 0.97) * sc.x * sc.y
def scan(first):
    """One pass: object pairs -> rise needed for the smaller object; same-mesh pairs collected on the first pass."""
    need = {}
    for ob, b in obs:
        mw = ob.matrix_world; R = mw.to_3x3()
        nb = [o for o, c in obs if o is not ob and c[0] <= b[3] and c[3] >= b[0] and c[1] <= b[4] and c[4] >= b[1] and c[5] >= b[2] - GAP - 0.5 and c[2] <= b[5] + 0.5]
        for p in ob.data.polygons:
            if (R @ p.normal).normalized().z < 0.97: continue
            c = mw @ p.center
            if c.z < ZMIN: continue
            start = c - Vector((0, 0, 0.002))
            for o in nb:
                loc, nrm, idx, d = tree(o).ray_cast(start, down, GAP)
                if loc is not None and nrm.z > 0.9:
                    g = c.z - loc.z                                  # ob lies g above o
                    if up_area(ob) <= up_area(o): small, dz = ob, LIFT - g   # small on top: raise to LIFT above
                    else: small, dz = o, g + LIFT                            # small underneath: raise past ob
                    need[small.name] = max(need.get(small.name, 0.0), dz); break
            else:
                if first:
                    loc, nrm, idx, d = tree(ob).ray_cast(start, down, GAP)
                    if loc is not None and nrm.z > 0.9 and idx != p.index:
                        dup.setdefault(ob.name, []).append((p.index, idx))
    return need
# lift whole objects; rescan after each pass so a lifted object never lands on a third one
dup = {}; lifted = {}
for it in range(4):
    need = scan(it == 0)
    if not need: break
    need = {n: dz for n, dz in need.items() if lifted.get(n, 0.0) + dz <= MAXLIFT}   # overlapping furniture would climb
    if not need: break
    for name, dz in need.items():
        ob = bpy.data.objects[name]; ob.location.z += dz; lifted[name] = lifted.get(name, 0.0) + dz
    bpy.context.view_layer.update(); trees.clear()
    print("FCMCOPL pass", it + 1, "objects lifted", len(need))
for name, dz in sorted(lifted.items()):
    print("FCMCOPL lift", round(dz, 3), "|", name[:70])
for name, pairs in dup.items():
    ob = bpy.data.objects[name]; mw = ob.matrix_world; inv = mw.inverted()
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(mw); bm.faces.ensure_lookup_table()
    t = BVHTree.FromBMesh(bm)
    kill, raise_, drop = [], [], []
    for top, low in pairs:
        f = bm.faces[top]; c = f.calc_center_median()
        pts = [c] + [v.co.lerp(c, min(1.0, 0.05 / max((v.co - c).length, 1e-6))) for v in f.verts]
        over = True
        for q in pts:
            loc, nrm, idx, d = t.ray_cast(q - Vector((0, 0, 0.002)), down, GAP)
            if loc is None or idx == top: over = False; break
        same = f.material_index == bm.faces[low].material_index
        if over: (kill if same else raise_).append(f)
        elif same: drop.append(f)
    # detach the moved faces from the deck first, so shared corners do not pin them in place
    def detach(fs, dz):
        if not fs: return 0
        out = bmesh.ops.split(bm, geom=fs, use_only_faces=True)["geom"]
        vs = {e for e in out if isinstance(e, bmesh.types.BMVert)}
        for v in vs: v.co.z += dz
        return len(vs)
    rv = detach(raise_, LIFT)
    dv = 0   # gap fills stay: same material and normal, so any flicker against the deck shades identically (moving them drew seams)
    bmesh.ops.delete(bm, geom=kill, context="FACES_ONLY")
    bm.transform(inv); bm.to_mesh(ob.data); bm.free(); ob.data.update()
    print("FCMCOPL", name[:50], "| pairs", len(pairs), "| slivers deleted", len(kill), "| faces raised", len(raise_), "verts", rv, "| gap fills left", len(drop), "verts", dv)
print("FCMCOPL objects lifted", len(lifted), "meshes cleaned", len(dup), "| pairs left after last pass", len(need))
