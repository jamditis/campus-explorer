# ws302 probe C (#347): yellow faces on the RHD apron + WS215 sidewalk; surface heights just outside each skirt face
# (ground, carriageway, sidewalk, brick band; evaluated), i.e. how much skirt shows. Empty file + appended objects only.
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
MAIN='/workspace/nj-scenes/montclair-state/montclair_state.blend'
P=('KX_drive_apron','WS215_RHD_SE_core','WS68_RHD_ground','KY_college_ave_carriageway','WS217_RHD_SE_curbside','WS217_RHD_SE_Kasser_gap')
with bpy.data.libraries.load(MAIN) as (a,b): b.objects=[n for n in a.objects if n.startswith(P)]
for o in b.objects: bpy.context.scene.collection.objects.link(o)
dg=bpy.context.evaluated_depsgraph_get()
bv={}
for o in b.objects:
    if o.type=='MESH':
        e=o.evaluated_get(dg); me=e.to_mesh(); mw=o.matrix_world
        vs=[mw@v.co for v in me.vertices]; bv[o.name]=BVHTree.FromPolygons(vs,[tuple(p.vertices) for p in me.polygons]); e.to_mesh_clear()
def surf(x,y,skip):
    r=[]
    for n,t in bv.items():
        if n==skip: continue
        h=t.ray_cast(Vector((x,y,200)),Vector((0,0,-1)))
        if h[0]: r.append((round(h[0].z,3),n[:22]))
    return sorted(r,reverse=True)[:3]
for o in b.objects:
    if not o.name.startswith(('KX_drive','WS215')): continue
    me=o.data; mw=o.matrix_world; mats=[s.material.name if s.material else '' for s in o.material_slots]
    print('P302C',o.name,mats,len(me.polygons))
    for p in me.polygons:
        if 'yellow' not in mats[p.material_index].lower(): continue
        n=(mw.to_3x3()@p.normal).normalized()
        if abs(n.z)>0.5: continue
        ws=[mw@me.vertices[i].co for i in p.vertices]; c=sum(ws,Vector())/len(ws)
        top=max(ws,key=lambda w:w.z)
        q=top+Vector((n.x,n.y,0)).normalized()*0.08 if (n.x or n.y) else top
        print('P302C V',p.index,'n',(round(n.x,2),round(n.y,2)),'top',(round(top.x,2),round(top.y,2),round(top.z,3)),'zmin',round(min(w.z for w in ws),3),'outside',surf(q.x,q.y,o.name))
