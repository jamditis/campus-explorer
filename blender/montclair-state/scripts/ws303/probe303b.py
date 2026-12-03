import bpy, math
from mathutils import Vector
MAIN='/workspace/nj-scenes/montclair-state/montclair_state.blend'
P=('StudentCenter L0_low','SC wing rhythm L0','StudentCenter L1_high','RZ2_SC_LiDAR_ground')
with bpy.data.libraries.load(MAIN) as (a,b): b.objects=[n for n in a.objects if n.startswith(P)]
C=Vector((-7.9,334.1))
for o in b.objects:
    mw=o.matrix_world; me=o.data; mats=[m.name if m else '' for m in me.materials]
    print('P303B OBJ',o.name,len(me.polygons),[md.type for md in o.modifiers])
    if o.name.startswith('RZ2_SC'):
        # heights near point
        for dy in (-3,-1,0,1,2,4,6,8,10):
            p=C+Vector((0,dy)); best=None
            for v in me.vertices:
                w=mw@v.co
                dd=(Vector((w.x,w.y))-p).length
                if best is None or dd<best[0]: best=(dd,w.z)
            print('P303B GROUND y+%d'%dy,round(best[0],2),round(best[1],3))
        continue
    for f in me.polygons:
        ws=[mw@me.vertices[i].co for i in f.vertices]
        c=sum(ws,Vector())/len(ws)
        if (Vector((c.x,c.y))-C).length>14: continue
        n=(mw.to_3x3()@f.normal).normalized()
        if o.name.startswith('SC wing') and abs(n.z)>0.3: continue
        xs=[(round(w.x,2),round(w.y,2)) for w in ws]
        print('P303B F',o.name[:14],f.index,'n',(round(n.x,2),round(n.y,2),round(n.z,2)),'z',round(min(w.z for w in ws),2),round(max(w.z for w in ws),2),'xy',sorted(set(xs))[:6],mats[f.material_index][:28])
