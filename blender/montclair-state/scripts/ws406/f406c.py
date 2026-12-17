# ws406 f406c (CHAIN for run406.sh): Life Hall north pavilion, west eave. Between the tile field and the barrel eave course ran a
# smooth plain strip (roof material 1, 'Eave_tile_top_soffit_under', ~0.65-0.9 m wide, same pitch as the tile) that read as a dark
# band from the NW and W (ws405 probes sec405/ray405). Run the tile out to the barrel course: those strip faces get the tile material
# (index 0) and the face attributes of the neighbouring tile face; the tile mask's west half-plane moves from 0.4 m to 1.0 m outside
# the pavilion's west edge so the tile colour covers the strip. The north side has no such strip (tile already reaches the wall line).
import bpy, bmesh
from mathutils import Vector
U=Vector((0.9777832367586061,-0.20961856290382183,0)); V=Vector((0.20961856290382183,0.9777832367586061,0))
NW=U*-7.92+V*106.88; SW=U*-8.4+V*88.35
t=(SW-NW).normalized(); n=Vector((-t.y,t.x,0))  # same convention as f405a edge NW->SW: n points inward (east)
ob=bpy.data.objects['Life Hall roof (LiDAR)']; me=ob.data; assert me.users==1 and ob.matrix_world.is_identity
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
def uv(p): return p.dot(U),p.dot(V)
def d(p): return (p-NW).dot(n)   # >0 inside the square
strip=[]; tile=None
for f in bm.faces:
    c=f.calc_center_median(); u,v=uv(c)
    if not (88.6<v<106.6): continue
    if f.material_index==1 and -1.05<d(c)<0.15 and 144.5<c.z<145.45 and f.normal.z>0.6 and f.normal.dot(U)<-0.3: strip.append(f)
    if f.material_index==0 and 0.2<d(c)<3.0 and f.normal.z>0.6 and f.normal.dot(U)<-0.3 and tile is None: tile=f
print('F406C strip faces',len(strip),'tile template',tile.index if tile else None,'d range',(round(min(d(f.calc_center_median()) for f in strip),2),round(max(d(f.calc_center_median()) for f in strip),2)) if strip else None,flush=True)
FL=[]
for coll in (bm.faces.layers.float,bm.faces.layers.int,bm.faces.layers.float_color,bm.faces.layers.color):
    for lay in coll.values(): FL.append((lay,tile[lay]))
for f in strip:
    f.material_index=0
    for lay,val in FL: f[lay]=val
bm.to_mesh(me); bm.free(); me.update()
nt=bpy.data.materials['Roof_tile_or_membrane__life_ws401'].node_tree
g=nt.nodes['LH405_e3_gt']; old=g.inputs[1].default_value; g.inputs[1].default_value=old-0.6
print('F406C west half-plane',round(old,3),'->',round(g.inputs[1].default_value,3),flush=True)
ob['mx_note_ws406']='ws406: N pavilion west eave strip (%d faces) now tile, mask west edge 1.0 m out'%len(strip)
print('F406C done',flush=True)
