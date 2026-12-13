# ws376: geometry near the north hip step (u 0..12, v 48..60) in the CCIS bay frame.
import bpy, collections
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
with bpy.data.libraries.load(FILE) as (a,b):
    b.objects=[n for n in a.objects if 'CCIS' in n or 'Computing' in n]
for o in b.objects:
    if o is None or o.type!='MESH': continue
    mw=o.matrix_world; me=o.data
    hit=[]
    for f in me.polygons:
        c=uvz(mw@f.center)
        if 0<=c[0]<=12 and 48<=c[1]<=60 and c[2]>150: hit.append((f,c))
    if not hit: continue
    us=[c[0] for f,c in hit]; vs=[c[1] for f,c in hit]; zs=[c[2] for f,c in hit]
    print('OBJ %s faces %d u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f mods %s'%(o.name,len(hit),min(us),max(us),min(vs),max(vs),min(zs),max(zs),[m.type for m in o.modifiers]))
    if 'hip' in o.name.lower() or 'roof' in o.name.lower():
        g=collections.defaultdict(list)
        for v in me.vertices:
            u_,v_,z_=uvz(mw@v.co)
            if -1<=u_<=12 and 48<=v_<=60: g[(round(u_),round(v_*2)/2)].append(z_)
        for vv in [x/2 for x in range(98,120)]:
            row=' '.join('u%d:%.2f'%(uu,max(g[(uu,vv)])) for uu in range(-1,13) if (uu,vv) in g)
            if row: print('  v%.1f %s'%(vv,row))
