# FNORTH14 close the entrance openings of CELS, Feliciano and CCIS (main .blend CHAIN script).
#
# #498 took out the rough interiors of these three buildings; where the interiors had their
# entrances the main-model shells stay open, and the openings showed the empty shell. As n4 did for
# the Student Center and Partridge, each opening gets a dark glass pane 0.25 m inside the wall face,
# sized to the opening. The script finds each opening itself (ray casts across the wall line at the
# old interior's entrance point): an entrance whose wall is already closed is left as it is.
# Entrance points and floors: the removed interior.json files (blender/scripted/{cels,feliciano,
# ccis}/interior.json at ebabc71^). Pane material: North_SC_glass_dark_tint (as n1 and n4).
# Prints one line starting with FNORTH14.
import bpy
from mathutils import Vector

MAT = "North_SC_glass_dark_tint"
# name, entrance point (plan x, y), wall direction, floor, building centroid (to tell outside from inside)
ENTRANCES = [
    ("CELS_entry_W", (77.35, 189.2), (0.371, 0.929), 137.4, (92.0, 170.0)),
    ("CELS_entry_E", (106.12, 150.93), (-0.891, 0.455), 137.4, (92.0, 170.0)),
    ("CELS_entry_S", (78.27, 162.33), (-0.926, 0.377), 137.4, (92.0, 170.0)),
    ("Feliciano_entry_N", (-193.22, 193.54), (-0.06, -0.998), 139.0, (-206.0, 193.0)),
    ("Feliciano_entry_W", (-215.72, 167.25), (-0.998, 0.059), 134.16, (-206.0, 193.0)),
    ("Feliciano_entry_E", (-219.94, 218.59), (0.998, -0.06), 134.16, (-206.0, 193.0)),
    ("CCIS_entry_S", (8.45, 198.4), (-0.398, -0.918), 138.6, (20.0, 220.0)),
    ("CCIS_entry_W", (30.17, 241.5), (-0.919, 0.395), 138.6, (20.0, 220.0)),
]

mat = bpy.data.materials.get(MAT)
if mat is None:
    raise SystemExit("FNORTH14 missing material " + MAT)
scene = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()


def hit(origin, direction, dist):
    ok, loc, _n, _i, ob, _m = scene.ray_cast(dg, origin, direction, distance=dist)
    return (loc, ob) if ok else (None, None)


made, closed, notes = 0, 0, []
for name, (x, y), (dx, dy), floor, (cx, cy) in ENTRANCES:
    p = Vector((x, y, 0.0))
    u = Vector((dx, dy, 0.0)).normalized()
    n = Vector((u.y, -u.x, 0.0))
    if n.dot(Vector((x - cx, y - cy, 0.0))) < 0:
        n = -n  # outward

    def wall_at(s, z):
        """Depth of the wall face (along n, from the entrance point) at s along the wall and height z,
        or None where the ray finds nothing within 1.5 m of the wall line."""
        o = p + u * s + n * 4.0
        o.z = z
        loc, ob = hit(o, -n, 5.5)
        if loc is None:
            return None, None
        d = (loc - p).dot(n)
        return (d, ob) if abs(d) < 1.5 else (None, None)

    z = floor + 1.2
    d0, _ = wall_at(0.0, z)
    if d0 is not None:
        closed += 1
        notes.append(name + " closed")
        continue
    # the opening's jambs: the first wall either side along the wall line
    def edge(sign):
        s = 0.0
        while s < 4.0:
            s += 0.1
            d, ob = wall_at(sign * s, z)
            if d is not None:
                return sign * s, d, ob
        return None, None, None
    sl, dl, obl = edge(-1)
    sr, dr, obr = edge(1)
    if sl is None or sr is None:
        notes.append(name + " no jambs")
        continue
    head = floor + 5.0
    zz = floor + 0.3
    while zz < floor + 6.0:
        zz += 0.1
        d, _ = wall_at((sl + sr) / 2, zz)
        if d is not None:
            head = zz
            break
    depth = max(dl, dr) - 0.25  # 0.25 m inside the wall face
    s0, s1 = sl - 0.05, sr + 0.05
    corners = [p + u * s0 + n * depth, p + u * s1 + n * depth, p + u * s1 + n * depth, p + u * s0 + n * depth]
    for c, zc in zip(corners, (floor, floor, head + 0.05, head + 0.05)):
        c.z = zc
    me = bpy.data.meshes.new(name + "_pane_UNVERIFIED")
    # wound to face outward (along n)
    me.from_pydata([tuple(c) for c in corners], [], [(0, 1, 2, 3) if u.cross(Vector((0, 0, 1))).dot(n) > 0 else (3, 2, 1, 0)])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name + "_pane_UNVERIFIED", me)
    coll = (obl or obr).users_collection[0] if (obl or obr) and (obl or obr).users_collection else scene.collection
    coll.objects.link(ob)
    made += 1
    notes.append("%s %.1fx%.1f m in %s" % (name, s1 - s0, head + 0.05 - floor, coll.name[:40]))
import os  # noqa: E402
if os.environ.get("FNORTH14_DUMP"):  # preview only: the panes in world coordinates
    import json  # noqa: E402
    panes = [o for o in bpy.data.objects if o.name.endswith("_pane_UNVERIFIED") and o.name.split("_")[0] in ("CELS", "Feliciano", "CCIS")]
    with open(os.environ["FNORTH14_DUMP"], "w") as fh:
        json.dump([[list(o.matrix_world @ v.co) for v in o.data.vertices] for o in panes], fh)
print("FNORTH14 closed %d entrance openings (%d were already closed): %s" % (made, closed, "; ".join(notes)))
