# ws369 insp369a (read-only): CCIS west slope profile next to the ws365 deck's west/north-west edge (u -10..3, v 22..50):
# LiDAR roof, ws365 deck, ws368 hip tile, walls, at a 0.5 m step in u; LiDAR vertex/material census west of u 0.3.
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v): return O+U*u+V*v
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
NM={'L':'Center for Computing and Information Science roof (LiDAR)','D':'WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED','H':'WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED','N':'WS368_CCIS_deck_north_end_ORTHO_UNVERIFIED','Wl':'Center for Computing and Information Science walls','C':'el coping strips Center for Computing and Information Science ('}
B={}
for k,n in NM.items():
    o=[ob for ob in bpy.data.objects if ob.name.startswith(n)][0]; bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); B[k]=BVHTree.FromBMesh(bm); bm.free()
def hz(k,u,v):
    p=W(u,v); h=B[k].ray_cast(Vector((p.x,p.y,175)),Vector((0,0,-1)),60); return h[0].z if h[0] else None
for v in [23,24,26,28,30,32,34,36,38,40,42,44,46,48,49.5,51,53]:
    row=[]
    for i in range(27):
        u=-10+0.5*i; L=hz('L',u,v); D=hz('D',u,v); H=hz('H',u,v); N=hz('N',u,v)
        top=max([x for x in (D,H,N) if x] or [0])
        row.append('%5.1f:%s%s'%(u,'%.2f'%L if L else '  -   ','*' if D or N else ('h' if H else ' ')))
    print('ROW v',v,' '.join(row))
ro=bpy.data.objects[NM['L']]; me=ro.data; mw=ro.matrix_world
print('LMATS',[m.name if m else None for m in me.materials])
from collections import Counter
c=Counter()
for f in me.polygons:
    u,v,z=uvz(mw@f.center)
    if -10<u<0.3 and 22.5<v<50 and z>153.5: c[(me.materials[f.material_index].name, 'flat' if f.normal.z>0.97 else 'slope')]+=1
print('LFACES west',c)
nv=sum(1 for vt in me.vertices if (lambda t: -10<t[0]<0.3 and 22.5<t[1]<50 and t[2]>153.5)(uvz(mw@vt.co)))
print('LVERTS west',nv)
for o in bpy.data.objects:
    if o.type!='MESH' or o.name in [ob for ob in NM.values()]: continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]; us=[uvz(p) for p in bb]
    u0=min(t[0] for t in us);u1=max(t[0] for t in us);v0=min(t[1] for t in us);v1=max(t[1] for t in us);z1=max(t[2] for t in us)
    if u1>-10 and u0<3 and v1>22 and v0<50 and z1>153: print('OBJ',o.name,'u %.1f..%.1f v %.1f..%.1f ztop %.1f'%(u0,u1,v0,v1,z1))
