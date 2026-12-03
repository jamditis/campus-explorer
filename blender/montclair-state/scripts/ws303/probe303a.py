# ws303 probe A (#348): Student Center north face near the planned entrance (-7.9, 334.1). Empty file + appended objects.
import bpy, json, math
from mathutils import Vector
MAIN='/workspace/nj-scenes/montclair-state/montclair_state.blend'
CH=json.load(open('/workspace/nj-scenes/web/build/main/chunks.json'))
objs=set(CH.get('t_-1_1',{}).get('objects',[]))|set(CH.get('t_0_1',{}).get('objects',[]))
print('P303 chunk objs',len(objs))
with bpy.data.libraries.load(MAIN) as (a,b): b.objects=[n for n in a.objects if n in objs and not n.startswith('Terrain')]
C=Vector((-7.9,334.1))
near=[]
for o in b.objects:
    if o is None or o.type!='MESH': continue
    mw=o.matrix_world; me=o.data
    vs=[mw@v.co for v in me.vertices]
    if not vs: continue
    d=min((Vector((v.x,v.y))-C).length for v in vs)
    if d<12: near.append((round(d,2),o.name,len(me.polygons),[m.name if m else '' for m in me.materials][:6],o.hide_render))
for r in sorted(near): print('P303 NEAR',r)
