import bpy, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
F='/workspace/nj-scenes/montclair-state/montclair_state.blend'
P0=Vector((-12.0,266.0,0)); U=Vector((0.913,-0.409,0)); NN=Vector((0.409,0.913,0))
def W(s,d,z): return P0+U*s+NN*d+Vector((0,0,z))
want=('QXP_pedestrian_area_313024781_paving_UNVERIFIED','QXP_pedestrian_area_313027423_paving_UNVERIFIED','QXP_footway_313026397_UNVERIFIED','QXP_footway_313026396_UNVERIFIED','SA_ground_lower_patch_UNVERIFIED','RZ2_SC_LiDAR_ground_patch_UNVERIFIED','MN lawn bank south of the Annex lower walk (UNVERIFIED)')
with bpy.data.libraries.load(F) as (a,b):
    names=[n for n in a.objects if n in want or False]
    b.objects=names
print('LOADED',names)
trees={}
for o in b.objects:
    if o.type!='MESH': continue
    me=o.data; mw=o.matrix_world
    vs=[mw@v.co for v in me.vertices]; fs=[tuple(p.vertices) for p in me.polygons]
    if not fs: continue
    # bbox filter
    trees[o.name]=BVHTree.FromPolygons(vs,fs)
    print('OBJ',o.name,len(fs),[m.type for m in o.modifiers])
import json
out={}
for s in [x*1.0 for x in range(-4,31,1)]:
    row=[]
    for d in [-0.5,0.2,1.2,3.0,5.0,6.2]:
        hits=[]
        for n,t in trees.items():
            o=W(s,d,160); r=t.ray_cast(o,Vector((0,0,-1)),60)
            while r[0] is not None:
                hits.append((n[:14],round(r[0].z,2)))
                r=t.ray_cast(r[0]+Vector((0,0,-0.001)),Vector((0,0,-1)),60)
        row.append(sorted(hits,key=lambda h:-h[1])[:4])
    print('S',s,row)
