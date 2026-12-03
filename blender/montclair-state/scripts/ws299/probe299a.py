# ws299 probe (no save): COLE_plaza_deck_bs boundary edges in the SW (sawtooth vs berm lawn) and the deck/landing near the stair top.
import bpy, bmesh
from mathutils import Vector
SRC='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(SRC, link=False) as (fr,to): to.objects=['COLE_plaza_deck_bs','COLE_plaza_edge_bs']
for o in to.objects:
    mw=o.matrix_world; me=o.data
    print('OBJ',o.name,len(me.vertices),len(me.polygons),[m.name for m in me.materials],'mods',[m.type for m in o.modifiers])
    bm=bmesh.new(); bm.from_mesh(me)
    bd=[e for e in bm.edges if e.is_boundary]
    pts=[]
    for e in bd:
        a=mw@e.verts[0].co; b=mw@e.verts[1].co
        if -215<a.x<-170 and -80<a.y<-55: pts.append((round(a.x,2),round(a.y,2),round(a.z,2),round(b.x,2),round(b.y,2),round(b.z,2)))
    pts.sort(key=lambda p:(p[0],p[1]))
    print('BOUNDARY edges in box',len(pts))
    for p in pts: print('E',p)
    bb=[mw@Vector(k) for k in o.bound_box]; print('BB',min(v.x for v in bb),max(v.x for v in bb),min(v.y for v in bb),max(v.y for v in bb))
