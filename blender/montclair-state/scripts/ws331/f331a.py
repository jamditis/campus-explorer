# ws331 f331a (merge208 CHAIN, base meshes): #243 trunks within 2 m of walls (main-model candidates).
# Café Diem tulip poplar: already gone from main (removed ws292); verified ws331 (no tree within 3.5 m of (-52.9,69.5)).
# 1. Stone Hall east wall (t_0_1): nine LiDAR trees in a 1 m line at x=153.5, y 231.5..239.5 (0.15..3.1 m from the wall, crowns
#    6-8 m radius through the wall). 2020 ortho: that line is Stone Hall's roof edge / the paved strip beside it; the woods start
#    east of the road (~x 160). LiDAR roof-edge artefact -> deleted.
# 2. Moved off walls (crowns cleared; positions UNVERIFIED): honey locust by Balance Kitchen E wall +1.5 m E (stays in the bed);
#    Schmitt NW tulip poplar 3 m away from Schmitt's wall; Sprague N-side sugar maple 1.6 m N. z re-seated on the ground below.
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F331A'; OB=bpy.data.objects
DEL=['T_RedMaple_L1_0611','T_RedMaple_L1_0614','T_RedMaple_L1_0617','T_LondonPlane_L1_0619','T_SugarMaple_L1_0621','T_RedMaple_L1_0625','T_RedMaple_L1_0629','T_LondonPlane_L1_0632','T_LondonPlane_L1_0635']
for n in DEL:
    o=OB[n]; assert abs(o.matrix_world.translation.x-153.5)<0.2, n
    _OFF[:]=[(on,mn) for on,mn in _OFF if on!=n]; OB.remove(o,do_unlink=True); print(TAG,'deleted',n,flush=True)
def unit(deg): return Vector((math.cos(math.radians(deg)),math.sin(math.radians(deg)),0))
MOVE={'T_PinOak_L1_0028':unit(350)*1.5,'T_RedMaple_L1_0534':unit(160)*3.0,'T_SugarMaple_L1_0440':unit(80)*1.6}
import re
SK=re.compile(r'Tree|^T_|TL_tree|grass|Lamp|WS3_|shrub|Shrub',re.I)
def ground(x,y,ztop,cands):
    best=None
    for o in cands:
        me=o.data; M=o.matrix_world
        b=BVHTree.FromPolygons([M@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons])
        r=b.ray_cast(Vector((x,y,ztop)),Vector((0,0,-1)),12)
        if r[0] and (best is None or r[0].z>best[0]): best=(r[0].z,o.name)
    return best
for n,d in MOVE.items():
    t=OB[n]; L=t.matrix_world.translation.copy(); tb=[t.matrix_world@Vector(c) for c in t.bound_box]; base=min(p.z for p in tb)
    cands=[]
    for o in OB:
        if o.type!='MESH' or o.hide_render or not o.data.vertices or SK.search(o.name): continue
        bb=[o.matrix_world@Vector(c) for c in o.bound_box]
        if min(p.x for p in bb)-1<=L.x<=max(p.x for p in bb)+1 and min(p.y for p in bb)-1<=L.y<=max(p.y for p in bb)+1 and min(p.z for p in bb)<base+1 and max(p.x for p in bb)-min(p.x for p in bb)<700: cands.append(o)
    g0=ground(L.x,L.y,base+1.5,cands); g1=ground(L.x+d.x,L.y+d.y,base+2.5,cands)
    dz=(g1[0]-g0[0]) if (g0 and g1 and abs(g1[0]-g0[0])<1.5) else 0.0
    t.location.x+=d.x; t.location.y+=d.y; t.location.z+=dz
    print(TAG,'moved',n,'from (%.2f,%.2f) by (%.2f,%.2f,%.2f) ground0 %s ground1 %s'%(L.x,L.y,d.x,d.y,dz,g0,g1),flush=True)
