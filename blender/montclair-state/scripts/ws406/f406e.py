# ws406 f406e (CHAIN for run406.sh): Life Hall north pavilion, west eave. The ray probe ray406d.py showed the dark line between tile
# and barrel course is the underside of the barrel eave pieces: they float ~0.1-0.3 m above the roof there (the eave strip slopes
# down to 144.74 while the pieces stayed near the old eave height). Each barrel piece in the west eave zone is lowered so its lowest
# point sits 2 cm into the roof surface below it (ray down onto the Life Hall roof). Pieces elsewhere are not moved.
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
U=Vector((0.9777832367586061,-0.20961856290382183,0)); V=Vector((0.20961856290382183,0.9777832367586061,0))
NW=U*-7.92+V*106.88; SW=U*-8.4+V*88.35
t=(SW-NW).normalized(); n=Vector((-t.y,t.x,0))
R=bpy.data.objects['Life Hall roof (LiDAR)']; rm=R.data
T=BVHTree.FromPolygons([R.matrix_world@v.co for v in rm.vertices],[p.vertices[:] for p in rm.polygons])
o=bpy.data.objects['Life Hall barrel tile eave course']; me=o.data; M=o.matrix_world; Mi=M.inverted(); assert me.users==1
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
seen=set(); moved=0; gaps=[]
for v0 in bm.verts:
    if v0.index in seen: continue
    comp=[]; st=[v0]; seen.add(v0.index)
    while st:
        x=st.pop(); comp.append(x)
        for e in x.link_edges:
            y=e.other_vert(x)
            if y.index not in seen: seen.add(y.index); st.append(y)
    W=[M@x.co for x in comp]; c=sum(W,Vector())/len(W); d=(c-NW).dot(n); vv=c.dot(V)
    if not (-1.4<d<0.3 and 88.6<vv<106.6): continue
    gap=None
    for w in W:
        h=T.ray_cast(Vector((w.x,w.y,w.z+3.0)),Vector((0,0,-1)))
        if h[0] is None: continue
        g=w.z-h[0].z; gap=g if gap is None else min(gap,g)
    if gap is None: continue
    gaps.append(gap)
    if gap>-0.01:
        dz=-(gap+0.02)
        for x in comp: w=M@x.co; w.z+=dz; x.co=Mi@w
        moved+=1
bm.to_mesh(me); bm.free(); me.update()
gaps.sort()
print('F406E pieces in zone',len(gaps),'moved',moved,'gap min/med/max %.2f %.2f %.2f'%(gaps[0],gaps[len(gaps)//2],gaps[-1]) if gaps else '',flush=True)
o['mx_note_ws406']='ws406: %d barrel pieces on the N pavilion west eave lowered onto the roof'%moved
