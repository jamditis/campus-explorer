# ws308 probe A (appended objects only, no save): plan dump of the Kasser front (x -225..-150, y -95..-30)
import bpy, json
MAIN='/workspace/nj-scenes/montclair-state/montclair_state.blend'
B=json.load(open('/workspace/nj-scenes/montclair-state/scripts/ws205/bbox205.json'))
X0,X1,Y0,Y1=-225,-150,-95,-30
names=[n for n,v in B.items() if v[0]=='MESH' and v[3]>X0 and v[2]<X1 and v[5]>Y0 and v[4]<Y1 and (v[3]-v[2])<150]
with bpy.data.libraries.load(MAIN) as (a,b):
    names=[n for n in names if n in a.objects]+[n for n in a.objects if n.startswith(('WS306','WS307')) and n not in names]
    b.objects=names
out=[]
for o in b.objects:
    if o is None or o.type!='MESH': continue
    m=o.matrix_world; me=o.data
    for p in me.polygons:
        c=m@p.center
        if X0<c.x<X1 and Y0<c.y<Y1:
            n=(m.to_3x3()@p.normal).normalized()
            mat=o.material_slots[p.material_index].name if o.material_slots and o.material_slots[p.material_index].material else '-'
            out.append([o.name[:50],mat[:30],[list((m@me.vertices[v].co)[:]) for v in p.vertices],round(n.z,2)])
json.dump(out,open('/workspace/nj-scenes/montclair-state/scripts/ws308/plan308.json','w'))
print('P308A',len(out),'faces from',len(b.objects),'objects')
