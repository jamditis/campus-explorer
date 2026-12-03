# ws309 probe B: faces in the ramp zone (facade frame s -3..11, d -2.5..4.5) of the Kasser mesh, plaza deck/edge and WS30x objects
import bpy, json
from mathutils import Vector
MAIN='/workspace/nj-scenes/montclair-state/montclair_state.blend'
P0=Vector((-187.0,-57.87,0)); U=Vector((0.9662,-0.2577,0)); NN=Vector((-0.2577,-0.9662,0))
def SD(w): q=Vector((w.x,w.y,0))-P0; return q.dot(U), q.dot(NN)
want=['Alexander Kasser Theater roof (LiDAR)','Alexander Kasser Theater walls','COLE_plaza_deck_bs','COLE_plaza_edge_bs','Terrain_LiDAR_DTM_1m']
with bpy.data.libraries.load(MAIN) as (a,b):
    b.objects=[n for n in a.objects if n in want or n.startswith(('WS306','WS307_Kasser','WS308'))]
out={}
for o in b.objects:
    if o is None or o.type!='MESH': continue
    m=o.matrix_world; c=0; rows=[]
    for p in o.data.polygons:
        w=m@p.center; s,d=SD(w)
        if -3<s<11 and -2.5<d<4.5:
            mat=o.material_slots[p.material_index].name if o.material_slots else '-'
            n=(m.to_3x3()@p.normal).normalized()
            rows.append([round(s,2),round(d,2),round(w.z,2),round(n.z,2),mat[:28],round(p.area,2)])
    out[o.name]=rows
    print('P309B',o.name[:60],len(rows),'users',o.data.users, 'mods',[md.type for md in o.modifiers][:4])
json.dump(out,open('/workspace/nj-scenes/montclair-state/scripts/ws309/zone309.json','w'))
