# ws304 probe C (no save): base-mesh vertices of footway 313028552 near its gap (x -25..-13, y 343..358) and of footway
# 313028550 inside the SC north door notch (|p - door| < 2.5 m), appended alone into a factory-startup Blender.
import bpy, os
from mathutils import Vector
F=os.environ.get('FILE','/workspace/nj-scenes/montclair-state/montclair_state.blend')
N=['SF_footway_313028552_UNVERIFIED','SF_footway_313028550_UNVERIFIED','SF_footway_313028553_UNVERIFIED']
with bpy.data.libraries.load(F) as (a,b): b.objects=N
for o in b.objects:
    mw=o.matrix_world; print('P304C',o.name,'mods',[m.type+':'+m.name for m in o.modifiers],'verts',len(o.data.vertices),'mats',[m.name for m in o.data.materials])
    for v in o.data.vertices:
        w=mw@v.co
        if o.name.endswith('52_UNVERIFIED') and -25<w.x<-13 and 343<w.y<358 or o.name.endswith('53_UNVERIFIED') and -18<w.x<-13 and 352<w.y<360:
            print('P304C V',o.name[11:20],v.index,'%.2f %.2f %.3f'%(w.x,w.y,w.z))
        if o.name.endswith('50_UNVERIFIED') and (Vector((w.x,w.y))-Vector((-7.67,333.28))).length<2.5:
            print('P304C D',v.index,'%.2f %.2f %.3f'%(w.x,w.y,w.z))
