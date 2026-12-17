# ws400 resume f400x (ws400x copies): ws400b hip roof + outer eave lip, see geo400x.py. Based on f400a: Morehead Hall roof rebuilt as a clean cross-hipped tile roof with a flat top (geometry: geo400a.py,
# mh400a_geom.json; outlines from the wall lines, heights/pitch from LiDAR + 2020 ortho; overhang, eave height, caps UNVERIFIED).
# Direction: Joe Dec 14 4:21 PM ET top rule (coordinator log PARENT_NOTES.md on Void's box, not in the repo).
# Objects keep their names (tile chunk plan unchanged); their meshes are replaced:
#   roof (LiDAR) -> hip faces + flat top + flat lower east wing / north block roofs
#   eave soffit + fascia + rafter tails -> straight fascia band + soffit on the new eave line
#   barrel tile eave course -> one row of eave tiles along the new eave
#   hip + ridge cap tiles -> caps on the new hips/ridges
#   WS18 west eave tile skirt -> hidden stub (its job is done by the new eave)
import bpy, bmesh, json
from mathutils import Vector
G=json.load(open('/workspace/nj-scenes/montclair-state/scripts/ws400/mh400x_geom.json'))
M={'roof':'Morehead Hall roof (LiDAR)','fascia':'Morehead Hall eave soffit + fascia + rafter tails',
   'barrel':'Morehead Hall barrel tile eave course','caps':'Morehead Hall hip + ridge cap tiles',
   'skirt':'WS18_Morehead_W_eave_tile_skirt_UNVERIFIED'}
def uvscale(me):
    if not me.uv_layers: return None,None
    uvl=me.uv_layers.active; rs=[]
    for p in me.polygons[:2000]:
        l=list(p.loop_indices)
        for a,b in zip(l,l[1:]+l[:1]):
            va=me.vertices[me.loops[a].vertex_index].co; vb=me.vertices[me.loops[b].vertex_index].co
            dw=(va-vb).length; du=(uvl.data[a].uv-uvl.data[b].uv).length
            if dw>0.05 and du>0: rs.append(du/dw)
    rs.sort(); return uvl.name,(rs[len(rs)//2] if rs else 1.0)
def attr_medians(me):
    out=[]
    for a in me.attributes:
        if a.name.startswith('.') or a.name in ('position','sharp_face','material_index') or a.is_internal: continue
        if a.domain not in ('POINT','FACE','CORNER') : continue
        if me.uv_layers.get(a.name): continue
        try:
            vals=[d.value for d in a.data] if hasattr(a.data[0],'value') else ([tuple(d.color) for d in a.data] if hasattr(a.data[0],'color') else ([tuple(d.vector) for d in a.data] if hasattr(a.data[0],'vector') else None))
        except Exception: vals=None
        if not vals: continue
        if isinstance(vals[0],tuple):
            med=tuple(sorted(v[k] for v in vals)[len(vals)//2] for k in range(len(vals[0])))
        else:
            med=sorted(vals)[len(vals)//2]
        out.append((a.name,a.domain,a.data_type,med))
    return out
def build(o,G1):
    me=o.data; assert me.users==1,(o.name,me.users)
    name,sc=uvscale(me); meds=attr_medians(me)
    print('F400X',o.name[:40],'old v',len(me.vertices),'uv',name,round(sc or 0,4),'attrs',[(n,d,t) for n,d,t,_ in meds],flush=True)
    imw=o.matrix_world.inverted(); mw=o.matrix_world
    bm=bmesh.new(); bv=[bm.verts.new(imw@Vector(p)) for p in G1['v']]
    bad=0
    for f,mi in G1['f']:
        try: ff=bm.faces.new([bv[i] for i in f]); ff.material_index=mi
        except ValueError: bad+=1
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=0.002)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4],quad_method='BEAUTY',ngon_method='BEAUTY')
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces) if o.name.startswith(('Morehead Hall barrel','Morehead Hall hip')) else None
    if name:
        uvl=bm.loops.layers.uv.new(name)
        for f in bm.faces:
            n=(mw.to_3x3()@f.normal).normalized()
            if abs(n.z)>0.5:
                for l in f.loops: w=mw@l.vert.co; l[uvl].uv=(w.x*sc,w.y*sc)
            else:
                t=Vector((-n.y,n.x,0)).normalized()
                for l in f.loops: w=mw@l.vert.co; l[uvl].uv=((w.x*t.x+w.y*t.y)*sc,w.z*sc)
    bm.to_mesh(me); bm.free(); me.update()
    for n,d,t,med in meds:
        a=me.attributes.get(n) or me.attributes.new(n,t,d)
        for e in a.data:
            if hasattr(e,'value'): e.value=med
            elif hasattr(e,'color'): e.color=med
            elif hasattr(e,'vector'): e.vector=med
    print('F400X',o.name[:40],'new v',len(me.vertices),'f',len(me.polygons),'bad',bad,flush=True)
for k,n in M.items(): build(bpy.data.objects[n],G[k])
R=bpy.data.objects[M['roof']]
R['mx_note']='ws400: clean cross-hipped tile roof with flat top; outlines on wall lines, heights/pitch from LiDAR + 2020 ortho; overhang, eave height UNVERIFIED'
print('F400X done',flush=True)
