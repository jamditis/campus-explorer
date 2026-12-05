# ws332 f332a (merge208 CHAIN, on ws331c): #243 remaining main-model candidates (insp332c, read-only raycasts at 1.5/4/7 m):
# six trees whose crowns (radius from bbox) reach 0.5-1.5 m past the nearest wall/roof. Each trunk moves straight away from the
# nearest hit by (crownR - wall + 0.3 m), z re-seated by a ground ray, and the name gets _moved_ws332_UNVERIFIED (AGENTS.md).
# T_RedMaple_L1_0023 (no wall within its crown) is left as is. New positions UNVERIFIED.
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import re
TAG='F332A'; OB=bpy.data.objects
# name: (hit angle deg, move m)
MOVE={'T_RedMaple_L1_0166':(300,0.86),'T_RedMaple_L1_0435':(170,1.04),'T_RedMaple_L1_0513':(160,0.80),
      'T_SugarMaple_L1_0493':(70,1.08),'WS143_forecourt_tree_small_ornamental_LiDAR2023_h4m_UNVERIFIEDs':(190,0.70),'TL_tree_131_UNVERIFIED':(340,1.84)}
SK=re.compile(r'Tree|^T_|TL_tree|WS143_forecourt_tree|grass|Lamp|WS3_|shrub|Shrub',re.I)
def ground(x,y,ztop,cands):
    best=None
    for o in cands:
        me=o.data; M=o.matrix_world
        b=BVHTree.FromPolygons([M@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons])
        r=b.ray_cast(Vector((x,y,ztop)),Vector((0,0,-1)),12)
        if r[0] and (best is None or r[0].z>best[0]): best=(r[0].z,o.name)
    return best
for n,(ang,dist) in MOVE.items():
    t=OB[n]; a=math.radians(ang+180); d=Vector((math.cos(a),math.sin(a),0))*dist
    L=t.matrix_world.translation.copy(); tb=[t.matrix_world@Vector(c) for c in t.bound_box]; base=min(p.z for p in tb)
    cands=[]
    for o in OB:
        if o.type!='MESH' or o.hide_render or not o.data.vertices or SK.search(o.name): continue
        bb=[o.matrix_world@Vector(c) for c in o.bound_box]
        if min(p.x for p in bb)-2<=L.x<=max(p.x for p in bb)+2 and min(p.y for p in bb)-2<=L.y<=max(p.y for p in bb)+2 and min(p.z for p in bb)<base+1 and max(p.x for p in bb)-min(p.x for p in bb)<700: cands.append(o)
    g0=ground(L.x,L.y,base+1.5,cands); g1=ground(L.x+d.x,L.y+d.y,base+2.5,cands)
    dz=(g1[0]-g0[0]) if (g0 and g1 and abs(g1[0]-g0[0])<1.5) else 0.0
    t.location.x+=d.x; t.location.y+=d.y; t.location.z+=dz
    new=n+'_moved_ws332_UNVERIFIED' if not n.endswith('UNVERIFIED') else n+'_moved_ws332'
    new=new[:63]; t.name=new; assert t.name==new,(t.name,new)
    _OFF[:]=[((new if on==n else on),mn) for on,mn in _OFF]
    print(TAG,'moved',n,'->',new,'from (%.2f,%.2f) by (%.2f,%.2f,%.2f) ground0 %s ground1 %s'%(L.x,L.y,d.x,d.y,dz,g0,g1),flush=True)
