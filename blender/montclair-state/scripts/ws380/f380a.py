# ws380 f380a: north eave coping west of the u 3.0 step (ws379 NEXT 1). ray380a.out: the eave band u -4.2..3.0 is three things at
# three heights: the WS378/WS377 flat cap at 154.36 (u -1.1..3.0), the OSM CCIS wall top at v 56.30 rising to 154.67 (u -0.5..-3.4)
# and the old parapet coping strip running diagonally (v 56.2..56.6, top ~154.64, u -2.0..-3.6) = the raised step and the angled
# white flap in wip 20261212-1706. Fix: OSM wall top verts in the box down to 154.28, old coping strip faces wholly in the box
# deleted, one straight cap (WS380 object, top 154.365, v 56.10..56.76, u -4.25..3.0, outer edge in line with the
# west coping strip at u -4.3..-3.8) plus a stub carrying that west coping strip north from v 54.86 (where it stops) to the cap.
# insp380a.out: OSM NW wall corner is at u -3.34, the west coping strip sits ~0.7 m further west (LiDAR roof edge); kept as is. Cap in the WS378 step stucco.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): p=O+U*u+V*v; return Vector((p.x,p.y,z))
U0,U1,V0,V1=-4.25,3.0,56.10,56.76
def inbox(u,v): return U0-0.05<u<U1+0.05 and V0-0.15<v<V1+0.15
osm=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('Center for Computing a')]
cop=[o for o in bpy.data.objects if o.type=='MESH' and 'el coping strips' in o.name and 'Comput' in o.name]
wl=bpy.data.objects['Center for Computing and Information Science walls']
cu=[uvz(wl.matrix_world@v.co) for v in wl.data.vertices]
cu=[a for a in cu if 55.8<a[1]<56.8 and -6<a[0]<-2 and a[2]>153.5]
print('F380A wall verts near NW corner',sorted(('%.2f,%.2f,%.2f'%a for a in cu)),flush=True)
print('F380A cap U0 %.2f'%U0,flush=True)
print('F380A osm',[o.name for o in osm],'cop',[o.name for o in cop],flush=True)
for o in osm:
    mw=o.matrix_world; mwi=mw.inverted(); n=0
    for v in o.data.vertices:
        p=mw@v.co; u,vv,z=uvz(p)
        if inbox(u,vv) and 154.28<z<154.9:
            print('F380A osm vert u %.2f v %.2f z %.2f'%(u,vv,z),flush=True)
            v.co=mwi@Vector((p.x,p.y,154.28)); n+=1
    o.data.update(); print('F380A osm verts lowered',o.name,n,flush=True)
for o in cop:
    mw=o.matrix_world; bm=bmesh.new(); bm.from_mesh(o.data)
    dl=[f for f in bm.faces if all(inbox(*uvz(mw@v.co)[:2]) and uvz(mw@v.co)[2]>154.0 for v in f.verts)]
    print('F380A coping faces deleted',o.name,len(dl),flush=True)
    bmesh.ops.delete(bm,geom=dl,context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update()
me=bpy.data.meshes.new('WS380_CCIS_N_eave_coping_cap_W_of_step_UNVERIFIED')
bm=bmesh.new(); zt,zb=154.365,154.18
vs=[bm.verts.new(W(u,v,z)) for z in (zb,zt) for (u,v) in ((U0,V0),(U1,V0),(U1,V1),(U0,V1))]
for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): bm.faces.new([vs[i] for i in f])
a,b,va,vb=-4.11,-3.81,54.86,56.12
q=[bm.verts.new(W(u,v,z)) for (u,v,z) in ((a,va,154.30),(b,va,154.30),(b,vb,154.20),(a,vb,154.20),(a,va,154.40),(b,va,154.40),(b,vb,154.365),(a,vb,154.365))]
for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): bm.faces.new([q[i] for i in f])
bm.normal_update(); bm.to_mesh(me); bm.free()
# stub: west coping strip end face (u -4.11..-3.81, v 54.86, top 154.40, bottom 154.31) carried north to v 56.12, top 154.365
me.materials.append(bpy.data.materials['WS378_CCIS_step_stucco'])
ob=bpy.data.objects.new(me.name,me)
ref=bpy.data.objects['WS378_CCIS_high_block_N_hip_step_u3_LIDAR_UNVERIFIED']
for c in ref.users_collection: c.objects.link(ob)
print('F380A cap added',ob.name,flush=True)
