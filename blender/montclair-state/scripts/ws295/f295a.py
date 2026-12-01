# ws295 f295a (merge208 CHAIN, base meshes): a lawn berm round the Kasser amphitheatre (#295 spot 2, Joe's phone
# screenshot 2 of Nov 30; #228). The bowl Kasser_amphitheater_bowl_hl was modelled standing on the LiDAR ground, not set
# into it: its outer rim (the stage's edge and the seat rows' ends) stands 0.02 to 2.56 m over the lawn outside, so its
# side faces read as a raised slab with a brown layer. Ground can't be lowered and the LiDAR terrain is re-snapped by
# its modifiers, so the lawn comes up to the rim instead. probe295b.py wrote berm295.json: a height field on a 0.25 m grid
# where each rim vertex casts a cone down at 1 in 2.5 and the berm takes the highest, kept where it stands over the
# ground and off the walks, and 5 cm under the bowl's surface beneath it. This builds one continuous mesh from it: the
# cells over the ground, the cells under the bowl within two cells of them, so the joint at the rim never opens, and one
# ring of cells round it at the ground, so its outer edge lies on the lawn. Within 1 m of a walk the berm lies on the
# ground, so it never meets a path.
# Slope and reach are the agent's choice (UNVERIFIED): no photo shows the amphitheatre's surroundings.
import json

import bmesh
import bpy
import numpy as np

TAG = "F295A"
S = "/workspace/nj-scenes/montclair-state/scripts/ws295/"
d = json.load(open(S + "berm295.json"))
Z = np.array([[np.nan if v is None else v for v in r] for r in d["z"]], dtype=float)
K = np.array(d["k"])
x0, y0, st = d["x0"], d["y0"], d["step"]
near = K == 1
for _ in range(2):  # grow the berm cells by two, so the under-bowl cells kept are the ones at the rim
    g = near.copy()
    g[1:, :] |= near[:-1, :]
    g[:-1, :] |= near[1:, :]
    g[:, 1:] |= near[:, :-1]
    g[:, :-1] |= near[:, 1:]
    near = g
one = K == 1
g = one.copy()
g[1:, :] |= one[:-1, :]
g[:-1, :] |= one[1:, :]
g[:, 1:] |= one[:, :-1]
g[:, :-1] |= one[:, 1:]
# the berm, the cells under the bowl within two cells of it, and one ring of ground cells round it (at the ground), so
# the berm's outer edge lies on the lawn instead of standing over it
keep = one | ((K == 2) & near) | ((K == 3) & g)
bm = bmesh.new()
vid = {}


def vert(j, i):
    if (j, i) not in vid:
        vid[(j, i)] = bm.verts.new((x0 + i * st, y0 + j * st, Z[j, i]))
    return vid[(j, i)]


faces = 0
for j in range(Z.shape[0] - 1):
    for i in range(Z.shape[1] - 1):
        c = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
        if all(keep[p] and not np.isnan(Z[p]) for p in c) and any(K[p] == 1 for p in c):
            bm.faces.new([vert(*p) for p in c])
            faces += 1
bowl = bpy.data.objects["Kasser_amphitheater_bowl_hl"]
mat = bpy.data.materials[d["material"]]
me = bpy.data.meshes.new("KA_amphi_lawn_berm_UNVERIFIED")
bm.to_mesh(me)
bm.free()
me.materials.append(mat)
ob = bpy.data.objects.new("KA_amphi_lawn_berm_UNVERIFIED", me)
for c in bowl.users_collection:
    c.objects.link(ob)
print(TAG, "berm", ob.name, "faces", faces, "verts", len(me.vertices), "material", mat.name, flush=True)
