# ws302 probe A (#347): list near-vertical faces with the yellow paint material on the RHD apron / SE sidewalk, with
# heights, neighbours' materials and evaluated terrain under them. Only the needed objects appended into an empty file.
import bpy, json, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
MAIN='/workspace/nj-scenes/montclair-state/montclair_state.blend'
NAMES=[n for n in os.environ.get('OBJS','KX_drive_apron,WS215_RHD_SE_sidewalk,Terrain_LiDAR_DTM_1m').split(',')]
with bpy.data.libraries.load(MAIN) as (a,b): b.objects=[n for n in a.objects if n in NAMES or 'KX_' in n and 'apron' in n]
for o in b.objects:
    if o: bpy.context.scene.collection.objects.link(o)
print('P302 loaded',[o.name for o in b.objects if o])
dg=bpy.context.evaluated_depsgraph_get()
T=bpy.data.objects.get('Terrain_LiDAR_DTM_1m')
tb=BVHTree.FromObject(T,dg) if T else None
def tz(x,y):
    if not tb: return None
    h=tb.ray_cast(Vector((x,y,400)),Vector((0,0,-1)))
    return round(h[0].z,3) if h[0] else None
out={}
for o in b.objects:
    if not o or o.type!='MESH' or o.name.startswith('Terrain'): continue
    me=o.data; mw=o.matrix_world; mats=[s.material.name if s.material else None for s in o.material_slots]
    print('P302',o.name,'mats',mats,'mods',[(m.name,m.type,m.show_render) for m in o.modifiers],'faces',len(me.polygons))
    rows=[]
    for p in me.polygons:
        mn=mats[p.material_index] if p.material_index<len(mats) else None
        if not mn or 'yellow' not in mn.lower(): continue
        n=(mw.to_3x3()@p.normal).normalized()
        ws=[mw@me.vertices[i].co for i in p.vertices]
        c=sum(ws,Vector())/len(ws)
        zs=[w.z for w in ws]
        rows.append(dict(i=p.index,nz=round(n.z,3),c=[round(c.x,2),round(c.y,2),round(c.z,3)],zmin=round(min(zs),3),zmax=round(max(zs),3),area=round(p.area,3),t=tz(c.x,c.y)))
    vert=[r for r in rows if abs(r['nz'])<0.5]
    print('P302',o.name,'yellow faces',len(rows),'near-vertical',len(vert))
    for r in vert: print('P302 V',r)
    out[o.name]=dict(mats=mats,rows=rows)
json.dump(out,open('/workspace/nj-scenes/montclair-state/scripts/ws302/probe302a.json','w'))
