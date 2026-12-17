# ws407 inspect (no save): Life Hall roof tile-mask node tree, and roof faces in the SW valley between the N pavilion S face and the west band.
import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
m=bpy.data.materials['Roof_tile_or_membrane__life_ws401']; nt=m.node_tree
for n in nt.nodes:
    ins=[]
    for i in n.inputs:
        if i.is_linked: ins.append('%s<L'%i.name)
        elif hasattr(i,'default_value'):
            dv=i.default_value
            try: dv=tuple(round(x,3) for x in dv)
            except TypeError: dv=round(dv,3) if isinstance(dv,float) else dv
            ins.append('%s=%s'%(i.name,dv))
    extra=getattr(n,'operation','') or getattr(n,'attribute_name','') or getattr(n,'data_type','')
    print('INSPB node',n.name,n.bl_idname,extra,ins,flush=True)
for l in nt.links: print('INSPB link',l.from_node.name,l.from_socket.identifier,'->',l.to_node.name,l.to_socket.identifier,flush=True)
U=Vector((0.9777832367586061,-0.20961856290382183,0)); V=Vector((0.20961856290382183,0.9777832367586061,0))
ob=bpy.data.objects['Life Hall roof (LiDAR)']; me=ob.data
print('INSPB mats',[x.name for x in me.materials],'attrs',[(a.name,a.domain,a.data_type) for a in me.attributes],flush=True)
for p in me.polygons:
    c=p.center; u=c.dot(U); v=c.dot(V)
    if -14<u<4 and 80<v<92:
        print('INSPB f',p.index,'u%.2f v%.2f z%.2f'%(u,v,c.z),'m',p.material_index,'n %.2f %.2f %.2f'%(p.normal.dot(U),p.normal.dot(V),p.normal.z),'A%.2f'%p.area,flush=True)
