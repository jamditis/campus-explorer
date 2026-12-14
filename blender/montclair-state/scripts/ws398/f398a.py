# ws398 f398a: Memorial Auditorium clean massing. Direction (Joe, Dec 14 4:21 PM ET; source: coordinator log PARENT_NOTES.md on Void's box (not in the repo), entry "(parent Dec 14 4:21 PM ET) TOP RULE FROM JOE", which quotes Joe):
# replace ragged scan shapes with believable forms. The block outlines here are Void's inference (UNVERIFIED); heights are the scan's.
# The roof mesh was a raster drape: three flat levels (wings 145.57, house 150.32, stage tower 156.07) joined by stair-stepped
# outlines and ragged step walls, and it overhung outer walls that stopped at 137-141 (black voids under the roof edge).
# Now (outlines UNVERIFIED): same three levels, straight outlines on the building axes (stage tower = clean box, house = straight block that keeps the
# bowed north wall), outer walls raised/lowered to meet the roof they carry, coping rebuilt on the new edges.
# Geometry from scripts/ws398/geo398a.py (ma398a_geom.json). Objects keep their names (tile t_0_0 chunk plan unchanged).
import bpy, bmesh, json, math
from mathutils import Vector
G=json.load(open('/workspace/nj-scenes/montclair-state/scripts/ws398/ma398a_geom.json'))
R=bpy.data.objects['Memorial Auditorium roof (LiDAR)']; Wo=bpy.data.objects['Memorial Auditorium walls']
C=bpy.data.objects['el coping strips Memorial Auditorium (generic, UNVERIFIED profi']
for o in (R,Wo,C): assert o.data.users==1,(o.name,o.data.users)
def uvscale(me):
    if not me.uv_layers: return None,None
    uvl=me.uv_layers.active; rs=[]
    for p in me.polygons[:400]:
        if p.normal.z<0.9: continue
        l=list(p.loop_indices)
        for a,b in zip(l,l[1:]+l[:1]):
            va=me.vertices[me.loops[a].vertex_index].co; vb=me.vertices[me.loops[b].vertex_index].co
            dw=(va-vb).length; du=(uvl.data[a].uv-uvl.data[b].uv).length
            if dw>0.2: rs.append(du/dw)
    rs.sort(); return uvl.name,(rs[len(rs)//2] if rs else 1.0)
def build(o,vs,fs,mats_idx):
    me=o.data; name,sc=uvscale(me); print('F398 uv',o.name[:30],name,sc,flush=True)
    imw=o.matrix_world.inverted()
    bm=bmesh.new(); bv=[bm.verts.new(imw@Vector(p)) for p in vs]
    for f,mi in zip(fs,mats_idx):
        try: ff=bm.faces.new([bv[i] for i in f]); ff.material_index=mi
        except ValueError: pass
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=0.002)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4],quad_method='BEAUTY',ngon_method='BEAUTY')
    if name:
        uvl=bm.loops.layers.uv.new(name) if name not in bm.loops.layers.uv else bm.loops.layers.uv[name]
        mw=o.matrix_world
        for f in bm.faces:
            n=(mw.to_3x3()@f.normal).normalized()
            if abs(n.z)>0.5:
                for l in f.loops: w=mw@l.vert.co; l[uvl].uv=(w.x*sc,w.y*sc)
            else:
                t=Vector((-n.y,n.x,0)).normalized()
                for l in f.loops: w=mw@l.vert.co; l[uvl].uv=((w.x*t.x+w.y*t.y)*sc,w.z*sc)
    bm.to_mesh(me); bm.free(); me.update()
    print('F398',o.name[:40],'verts',len(me.vertices),'faces',len(me.polygons),flush=True)
print('F398 before roof',len(R.data.polygons),'coping',len(C.data.polygons),flush=True)
rf=G['roof']; build(R,rf['v'],[f for f,m in rf['f']],[0 if m==0 else 3 for f,m in rf['f']])
cp=G['coping']; build(C,cp['v'],cp['f'],[0]*len(cp['f']))
bm=bmesh.new(); bm.from_mesh(C.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(C.data); bm.free()
# walls: top vertices to the roof level they carry
imw=Wo.matrix_world.inverted(); mw=Wo.matrix_world; n=0
for i,z,zold in G['walls']:
    w=mw@Wo.data.vertices[i].co; assert abs(w.z-zold)<0.02,(i,w.z,zold)
    w.z=z; Wo.data.vertices[i].co=imw@w; n+=1
Wo.data.update(); print('F398 wall tops moved',n,flush=True)
