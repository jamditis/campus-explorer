import bpy, math, numpy as np
from mathutils import Vector
OB=bpy.data.objects
o=OB['WS339_Cole_court_low_plants_rows_UNVERIFIED']; me=o.data
print('PL mw identity',o.matrix_world.is_identity,'v',len(me.vertices),'f',len(me.polygons),'mats',[m.name for m in me.materials],flush=True)
import bmesh
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
seen=set(); cen=[]
for f in bm.faces:
    if f.index>=62720: break
    if f.index in seen: continue
    st=[f]; grp=[]; seen.add(f.index)
    while st:
        g=st.pop(); grp.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); st.append(h)
    vs={v for g in grp for v in g.verts}
    c=sum((v.co for v in vs),Vector())/len(vs); r=max((v.co.xy-c.xy).length for v in vs)
    cen.append((c.x,c.y,c.z,r,len(grp),min(g.index for g in grp)))
print('PL plants',len(cen),flush=True)
C=np.array(cen)
a=math.radians(13)
for ang in (13,-13,77,-77,103):
    a=math.radians(ang); u=np.array([math.cos(a),math.sin(a)]); n=np.array([-math.sin(a),math.cos(a)])
    p=C[:,:2]@n
    print('ANG',ang,'perp spread',round(p.min(),2),round(p.max(),2),'uniq(0.1)',len(np.unique(np.round(p,1))))
print('PL xy range',C[:,0].min(),C[:,0].max(),C[:,1].min(),C[:,1].max(),'r',C[:,3].min(),C[:,3].max(),'faces/plant',set(C[:,4].astype(int)))
for row in cen[:40]: print('PC',[round(x,3) for x in row])
pb=OB['WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED']
Wn=Vector((0.9733,-0.2303)); W0=Vector((-96.94,-79.7)); tt=Vector((0.2303,0.9733))
S=[];
for v in pb.data.vertices:
    c=pb.matrix_world@v.co; d=c.to_2d()-W0; S.append((d.dot(tt),d.dot(Wn),c.z))
S=np.array(S); print('PB v',len(S),'s',S[:,0].min(),S[:,0].max(),'o',S[:,1].min(),S[:,1].max(),'mats',[m.name for m in pb.data.materials],'faces',len(pb.data.polygons))
print('PB o hist',np.histogram(S[:,1],bins=12))
for p in pb.data.polygons[:5]: print('PBF',p.index,p.material_index,[tuple(round(x,2) for x in pb.data.vertices[i].co) for i in p.vertices])
# what lies under plants
for n in [x.name for x in OB if 'Cole' in x.name and x.type=='MESH']:
    ob=OB[n]; bb=[ob.matrix_world@Vector(cc) for cc in ob.bound_box]
    x0=min(p.x for p in bb);x1=max(p.x for p in bb);y0=min(p.y for p in bb);y1=max(p.y for p in bb)
    if x1>C[:,0].min() and x0<C[:,0].max() and y1>C[:,1].min() and y0<C[:,1].max(): print('NEAR',n,[round(x,1) for x in (x0,y0,x1,y1)],[m.name for m in ob.data.materials if m][:4])
