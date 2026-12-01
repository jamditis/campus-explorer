# ws295 f295a (merge208 CHAIN, base meshes): a lawn berm round the Kasser amphitheatre (#295 spot 2, Joe's phone
# screenshot 2 of Nov 30; #228). The bowl Kasser_amphitheater_bowl_hl was modelled standing on the LiDAR ground, not set
# into it: its outer rim (the stage's edge and the seat rows' ends) stands 0.02 to 2.56 m over the lawn outside, so its
# side faces read as a raised slab with a brown layer. Ground can't be lowered and the LiDAR terrain is re-snapped by
# its modifiers, so the lawn comes up to the rim instead: a berm from just under each rim vertex to the ground outside,
# 2.5 m out per metre of step (1 to 4 m), stopped 0.2 m short of any walk. probe295a.py measured the rim and the
# evaluated ground and wrote apron295.json; this builds the mesh from it. Slope and widths are the agent's choice
# (UNVERIFIED): no photo shows the amphitheatre's surroundings.
import json

import bmesh
import bpy

TAG = "F295A"
S = "/workspace/nj-scenes/montclair-state/scripts/ws295/"
d = json.load(open(S + "apron295.json"))
bowl = bpy.data.objects["Kasser_amphitheater_bowl_hl"]
mat = bpy.data.materials[d["material"]]
bm = bmesh.new()
index = {}


def vert(p):
    k = tuple(round(c, 4) for c in p)
    if k not in index:
        index[k] = bm.verts.new(p)
    return index[k]


faces = 0
for a, b in d["strips"]:
    for i in range(2):  # rim to half way, half way to the outer edge
        q = [vert(a[i]), vert(b[i]), vert(b[i + 1]), vert(a[i + 1])]
        if len(set(q)) == 4:
            try:
                bm.faces.new(q)
                faces += 1
            except ValueError:  # the same quad twice (a rim edge shared by two strips)
                pass
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for f in bm.faces:  # the berm faces up
    if f.normal.z < 0:
        f.normal_flip()
me = bpy.data.meshes.new("KA_amphi_lawn_berm_UNVERIFIED")
bm.to_mesh(me)
bm.free()
me.materials.append(mat)
ob = bpy.data.objects.new("KA_amphi_lawn_berm_UNVERIFIED", me)
for c in bowl.users_collection:
    c.objects.link(ob)
print(TAG, "berm", ob.name, "faces", faces, "verts", len(me.vertices), "material", mat.name, flush=True)
