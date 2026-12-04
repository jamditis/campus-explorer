# ws310 probe C: evaluated (modifiers ON) terrain + footpaths, base-mesh Kasser / Cole deck / Cole Hall / roads, grid in facade frame -> JSON
import bpy, json, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy.app.handlers import persistent
ON={'Terrain_LiDAR_DTM_1m','Footpaths_OSM'}
@persistent
def _off(*a):
    for o in bpy.data.objects:
        if o.name in ON: continue
        for m in o.modifiers: m.show_viewport=False
bpy.app.handlers.load_post.append(_off)
bpy.ops.wm.open_mainfile(filepath=os.environ.get('INF','/workspace/nj-scenes/montclair-state/montclair_state.blend'))
P0=Vector((-187.0,-57.87,0)); U=Vector((0.9662,-0.2577,0)); NN=Vector((-0.2577,-0.9662,0))
def W(s,d,z=0): return P0+U*s+NN*d+Vector((0,0,z))
dg=bpy.context.evaluated_depsgraph_get()
G={'ter':['Terrain_LiDAR_DTM_1m'],'fp':['Footpaths_OSM'],'kas':['Alexander Kasser Theater roof (LiDAR)'],
   'deck':['COLE_plaza_deck_bs'],'edge':['COLE_plaza_edge_bs'],'bld':['Susan A. Cole Hall walls','Susan A. Cole Hall roof (LiDAR)','Alexander Kasser Theater walls'],'road':['Roads_OSM']}
B={}
for k,ns in G.items():
    B[k]=[]
    for n in ns:
        o=bpy.data.objects[n]; B[k].append((o,BVHTree.FromObject(o,dg),o.matrix_world.inverted()))
def top(k,p):
    best=None
    for o,bv,wi in B[k]:
        h=bv.ray_cast(wi@(p+Vector((0,0,170))),(wi.to_3x3()@Vector((0,0,-1))).normalized())
        if h[0] is not None:
            z=(o.matrix_world@h[0]).z
            if best is None or z>best: best=z
    return best
S0,S1,D0,D1,st=[float(x) for x in os.environ.get('BOX','-2,30,-26,0,0.5').split(',')]
out=[]
d=D0
while d<=D1+1e-6:
    s=S0
    while s<=S1+1e-6:
        p=W(s,d); out.append([round(s,2),round(d,2)]+[None if (z:=top(k,p)) is None else round(z,3) for k in G]); s+=st
    d+=st
json.dump({'keys':list(G),'rows':out},open(os.environ['OUTJ'],'w'))
print('P310C done',len(out))
