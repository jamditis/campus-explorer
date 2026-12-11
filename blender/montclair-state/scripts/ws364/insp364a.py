# ws364 insp364a: far-ridge grey band north of the ws363 ring (v > 21.6) on the CCIS LiDAR roof; picks from the ws363 oblique camera
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
o=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; me=o.data; mw=o.matrix_world
print('smooth faces',sum(1 for f in me.polygons if f.use_smooth),'of',len(me.polygons),'mats',[m.name for m in me.materials])
a=me.attributes['roofc']; print('roofc',a.domain,a.data_type)
us=[];vs=[]
for vtx in me.vertices:
    u,v,z=uvz(mw@vtx.co); us.append(u); vs.append(v)
print('u range %.1f %.1f v range %.1f %.1f'%(min(us),max(us),min(vs),max(vs)))
# per face summary for slope faces in bands of v
import collections
B=collections.defaultdict(lambda:[0,0,0,0])
rows=[]
for f in me.polygons:
    mn=me.materials[f.material_index].name
    u,v,z=uvz(mw@f.center); nz=(mw.to_3x3()@f.normal).normalized().z
    al=min(a.data[i].color[3] for i in f.vertices)
    rows.append((u,v,z,nz,al,mn))
# grid: v bins of 4 m, u bins of 2 m: count slope faces (nz<0.97) with min alpha<0.02 among Roof_tile_or_membrane
G=collections.Counter(); T=collections.Counter()
for u,v,z,nz,al,mn in rows:
    if mn!='Roof_tile_or_membrane' or nz<0.6: continue
    k=(int(v//4)*4,int(u//2)*2)
    if nz<0.97: T[k]+=1; G[k]+=(al<0.02)
print('slope faces (nz 0.6-0.97) with a vertex alpha<0.02 / total, by v bin (rows) and u bin (cols)')
ks=sorted(set(k[1] for k in T)); print('u:',ks)
for vb in sorted(set(k[0] for k in T)):
    print('v %4d'%vb,' '.join(('%2d/%-3d'%(G[(vb,ub)],T[(vb,ub)])) if T[(vb,ub)] else '   .  ' for ub in ks))
# picks from oblique cam
cam=Vector((70,180,165)); tgt=Vector((27,198,147)); fl=28; W,H=704,396
q=(tgt-cam).to_track_quat('-Z','Y'); R=q.to_matrix()
bm=bmesh.new(); bm.from_mesh(me); bm.transform(mw); bm.faces.ensure_lookup_table(); T2=BVHTree.FromBMesh(bm)
for py in (62,66,70,74,78,82,86):
  for px in range(300,704,50):
    x=(px+0.5-W/2)/W*36; y=-(py+0.5-H/2)/W*36
    d=(R@Vector((x,y,-fl))).normalized(); h=T2.ray_cast(cam,d)
    if h[0] is None: continue
    f=me.polygons[h[2]]; u,v,z=uvz(h[0]); al=min(a.data[i].color[3] for i in f.vertices)
    print('PICK',px,py,'uvz %.1f %.1f %.2f nz %.3f amin %.2f %s'%(u,v,z,h[1].z,al,me.materials[f.material_index].name[:22]))
