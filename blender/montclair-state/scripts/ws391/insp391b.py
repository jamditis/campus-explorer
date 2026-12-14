# ws391 insp391b (read-only): the CCIS LiDAR roof object's steep dark faces at the east bay/wall join; rays from the ws390 close-up camera.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
o=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']
mw=o.matrix_world;me=o.data
print('INSP391B obj faces',len(me.polygons),'verts',len(me.vertices),'mats',[s.material.name if s.material else None for s in o.material_slots],'mods',[m.type for m in o.modifiers],'hide',o.hide_viewport,o.hide_render,flush=True)
for p in me.polygons:
    c=[uvz(mw@me.vertices[i].co) for i in p.vertices]
    if min(x[2] for x in c)<150 and max(x[2] for x in c)>152 or (min(x[1] for x in c)<24 and max(x[2] for x in c)-min(x[2] for x in c)>3):
        mat=o.material_slots[p.material_index].material.name
        print('INSP391B f%d A%.3f %s %s'%(p.index,p.area,mat,[tuple(round(t,2) for t in x) for x in c]),flush=True)
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
cam=W(28,14,146.5)
for (u,v,z) in [(17.0,21.0,149),(17.2,21.2,148),(17.1,20.6,152),(17.3,21.4,147),(17.0,20.3,154)]:
    t=W(u,v,z); d=(t-cam).normalized(); st=cam; out=[]
    for _ in range(6):
        h,loc,n,i,ob,m=sc.ray_cast(dg,st,d,distance=60)
        if not h: break
        out.append('%.2f,%.2f,%.2f:%s f%d'%(*uvz(loc),ob.name[:30],i)); st=loc+d*0.003
    print('INSP391B cam->(%.1f,%.1f,%.1f): %s'%(u,v,z,' | '.join(out)),flush=True)
