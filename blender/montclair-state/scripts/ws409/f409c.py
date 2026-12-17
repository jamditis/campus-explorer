# ws409 f409c (CHAIN for run409.sh): Finley Hall roof. insp409c: the LiDAR roof drape has two flat levels, 145.4 (south-west half
# and the rim) and 146.2 (a plateau over the north-east half, flush with the wall top), split by a diagonal raster staircase that
# runs at ~16 deg to the building's long axis. From above it reads as a broken zigzag stair across the roof, not a real roof.
# Fix: one flat roof at the lower level (the wall top at 146.2 stays as the parapet). Roof items (vents, hoods, boxes) standing on the
# plateau are lowered by the same amount so they sit on the roof.
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=bpy.data.objects['Finley Hall roof (LiDAR)']; me=R.data; mw=R.matrix_world
assert me.users==1 and mw.is_identity if hasattr(mw,'is_identity') else True
Lz=sorted(v.co.z for v in me.vertices if v.co.z<145.6); Lz=Lz[len(Lz)//2]
dg=bpy.context.evaluated_depsgraph_get()
bvh=BVHTree.FromObject(R,dg)  # before flattening
moved=0
for v in me.vertices:
    if v.co.z>Lz+0.05: v.co.z=Lz; moved+=1
me.update()
print('F409c roof level %.3f verts lowered %d'%(Lz,moved),flush=True)
bb=(-64.5,-14.5,87.5,126.0)
skip=('Finley Hall roof','Finley Hall walls','T_','Terrain','Context','BD_')
tot=0
for o in list(bpy.data.objects):
    if o.type!='MESH' or o.name.startswith(skip): continue
    B=[o.matrix_world@Vector(c) for c in o.bound_box]
    if max(v.x for v in B)<bb[0] or min(v.x for v in B)>bb[1] or max(v.y for v in B)<bb[2] or min(v.y for v in B)>bb[3]: continue
    if max(v.z for v in B)<146.1 or min(v.z for v in B)>152: continue
    if len(o.data.vertices)>300000: print('F409c skip big',o.name,flush=True); continue
    om=o.matrix_world; oi=om.inverted()
    bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    seen=set(); nmv=0; parts=0
    for v in bm.verts:
        if v.index in seen: continue
        st=[v]; comp=[]; seen.add(v.index)
        while st:
            a=st.pop(); comp.append(a)
            for e in a.link_edges:
                b=e.other_vert(a)
                if b.index not in seen: seen.add(b.index); st.append(b)
        P=[om@a.co for a in comp]; zb=min(p.z for p in P)
        if not (146.05<zb<146.6): continue
        c=sum(P,Vector())/len(P)
        if not(bb[0]<c.x<bb[1] and bb[2]<c.y<bb[3]): continue
        h=bvh.ray_cast(Vector((c.x,c.y,zb+0.05)),Vector((0,0,-1)),1.0)
        if h[0] is None or h[0].z<146.1: continue
        d=h[0].z-Lz
        for a in comp:
            p=om@a.co; p.z-=d; a.co=oi@p
        nmv+=len(comp); parts+=1
    if parts:
        if o.data.users>1: print('F409c SHARED mesh, skipped',o.name,flush=True); bm.free(); continue
        bm.to_mesh(o.data); o.data.update(); tot+=parts
        print('F409c lowered',o.name,'parts',parts,'verts',nmv,flush=True)
    bm.free()
R['mx_note_ws409']='ws409: two-level LiDAR drape with a diagonal staircase flattened to one roof at the lower level'
print('F409c done parts',tot,flush=True)
