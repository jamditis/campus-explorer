# cm_feliciano_eastwall.py (sbx-cemid): the Feliciano east wall is stitched from faces at slightly different depths
# (x -194.2 to -192.5 along a wall 6 degrees off north) with open diagonal seams that read as cracks. Put every face of that wall onto
# one fitted plane (area-weighted normal, median depth), so the faces meet edge to edge. Openings keep their shape: wall vertices
# move onto the plane along its normal (0.39 m at most here; anything over 0.45 m is a different wall and stays).
import bpy, bmesh
OB = "Feliciano School of Business walls"
ob = next(o for o in bpy.data.objects if o.name.startswith(OB))
mw = ob.matrix_world; inv = mw.inverted(); R = mw.to_3x3()
bm = bmesh.new(); bm.from_mesh(ob.data)
# the wall runs about 6 degrees off north and its faces point west (single faces, seen from both sides)
wall = []
for f in bm.faces:
    n = (R @ f.normal).normalized(); c = mw @ f.calc_center_median()
    if abs(n.x) > 0.97 and abs(n.z) < 0.1 and -194.5 < c.x < -192.3 and 165 < c.y < 222:
        wall.append(f)
from mathutils import Vector
N = sum(((R @ f.normal).normalized() * f.calc_area() * (1 if (R @ f.normal).x < 0 else -1) for f in wall), Vector()).normalized()
ds = sorted((N.dot(mw @ f.calc_center_median()), f.calc_area()) for f in wall)
tot = sum(a for _, a in ds); acc = 0; D = ds[0][0]
for d, a in ds:
    acc += a
    if acc >= tot / 2: D = d; break
vs = {v for f in wall for v in f.verts}
moved = 0; mx = 0
for v in vs:
    w = mw @ v.co; e = N.dot(w) - D
    if abs(e) > 1e-4 and abs(e) < 0.45:
        v.co = inv @ (w - N * e); moved += 1; mx = max(mx, abs(e))
XP = D
# weld vertices that now coincide along the seams
bmesh.ops.remove_doubles(bm, verts=list(vs), dist=0.02)
bm.to_mesh(ob.data); bm.free(); ob.data.update()
print("FCMFEW", ob.name, "east faces", len(wall), "normal", tuple(round(x, 3) for x in N), "verts moved", moved, "max move", round(mx, 3))
