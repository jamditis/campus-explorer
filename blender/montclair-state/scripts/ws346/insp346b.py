# ws346 read-only: what places the shrubs on the #245 walk beds (x -83..-70, y -72..-60)
import bpy
from mathutils import Vector
X0,X1,Y0,Y1=-84,-69,-73,-59
for o in bpy.data.objects:
    if o.type not in ('MESH','CURVE','POINTCLOUD','EMPTY'): continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    if max(p.x for p in bb)<X0 or min(p.x for p in bb)>X1 or max(p.y for p in bb)<Y0 or min(p.y for p in bb)>Y1: continue
    ext=max(max(p.x for p in bb)-min(p.x for p in bb),max(p.y for p in bb)-min(p.y for p in bb))
    if ext>200: continue
    n=o.name.lower()
    print('OBJ',o.name,o.type,'ext',round(ext,1),'mods',[(m.type,m.name,getattr(m,'node_group',None) and m.node_group.name) for m in o.modifiers],'hide_r',o.hide_render,flush=True)
    if o.type=='MESH' and ('shrub' in n or 'ws13' in n or 'hedge' in n or 'bush' in n):
        M=o.matrix_world
        pts=[M@v.co for v in o.data.vertices]
        ins=[p for p in pts if X0<p.x<X1 and Y0<p.y<Y1]
        print('  verts',len(pts),'in box',len(ins),'faces',len(o.data.polygons),flush=True)
        if len(o.data.polygons)==0 or len(ins)<80:
            for p in sorted(ins,key=lambda p:(round(p.y),p.x)): print('  PT',round(p.x,2),round(p.y,2),round(p.z,2))
