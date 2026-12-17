# ws406 f406f (CHAIN for run406.sh): Life Hall north pavilion, north eave. The tile face stops at the pavilion square's north edge
# (z 145.37) while the eave box (soffit at 144.98, fascia top 145.30) runs ~0.8 m further out, so from above and from the NW one
# looked down into a dark open slot between the tile and the barrel course (ray406d.py hit the inside of the wall there). Close it with
# a tile-material strip from the square's north edge out 0.80 m to the fascia top (z 145.37 -> 145.29), copying the neighbouring tile
# face's attributes; north tile mask half-plane moved out to 1.0 m so the strip takes the tile colour. Then the barrel pieces over the
# north eave are seated on the roof as on the west side in f406e. Strip width matches the soffit depth in sec405 (UNVERIFIED otherwise).
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
U=Vector((0.9777832367586061,-0.20961856290382183,0)); V=Vector((0.20961856290382183,0.9777832367586061,0))
NW=U*-7.92+V*106.88; NE=U*11.21+V*106.02
t=(NW-NE).normalized(); nin=Vector((-t.y,t.x,0))   # edge NE->NW (f405a edge k=2), inward normal
out=-nin; Z0=145.37396240234375; W=0.80; ZO=145.29
ob=bpy.data.objects['Life Hall roof (LiDAR)']; me=ob.data; assert me.users==1 and ob.matrix_world.is_identity
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
tile=None
for f in bm.faces:
    c=f.calc_center_median()
    if f.material_index==0 and 0.3<(c-NE).dot(nin)<3.0 and f.normal.z>0.6 and f.normal.dot(out)>0.3 and 1<(c-NE).dot(t)<18: tile=f; break
assert tile is not None
FL=[]
for coll in (bm.faces.layers.float,bm.faces.layers.int,bm.faces.layers.float_color,bm.faces.layers.color):
    for lay in coll.values(): FL.append((lay,tile[lay]))
a=bm.verts.new((NE.x,NE.y,Z0)); b=bm.verts.new((NW.x,NW.y,Z0))
b2=bm.verts.new(tuple(NW+out*W+Vector((0,0,ZO)))); a2=bm.verts.new(tuple(NE+out*W+Vector((0,0,ZO))))
for v in (a,b,a2,b2):
    for coll in (bm.verts.layers.float_color,bm.verts.layers.color,bm.verts.layers.float,bm.verts.layers.int,bm.verts.layers.float_vector):
        for lay in coll.values():
            try: v[lay]=tile.verts[0][lay]
            except Exception: pass
f=bm.faces.new((a,a2,b2,b)); f.material_index=0; f.smooth=False
for lay,val in FL: f[lay]=val
bm.normal_update()
if f.normal.z<0: f.normal_flip()
bm.to_mesh(me); bm.free(); me.update()
nt=bpy.data.materials['Roof_tile_or_membrane__life_ws401'].node_tree
g=nt.nodes['LH405_e2_gt']; old=g.inputs[1].default_value; g.inputs[1].default_value=old-0.6
print('F406F strip added; north half-plane',round(old,3),'->',round(g.inputs[1].default_value,3),flush=True)
# seat north barrel pieces
R=ob; T=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[p.vertices[:] for p in me.polygons])
o=bpy.data.objects['Life Hall barrel tile eave course']; bme=o.data; M=o.matrix_world; Mi=M.inverted()
bm=bmesh.new(); bm.from_mesh(bme); bm.verts.ensure_lookup_table()
seen=set(); moved=0; gaps=[]
for v0 in bm.verts:
    if v0.index in seen: continue
    comp=[]; st=[v0]; seen.add(v0.index)
    while st:
        x=st.pop(); comp.append(x)
        for e in x.link_edges:
            y=e.other_vert(x)
            if y.index not in seen: seen.add(y.index); st.append(y)
    Wp=[M@x.co for x in comp]; c=sum(Wp,Vector())/len(Wp); dd=(c-NE).dot(nin); along=(c-NE).dot(t)
    if not (-1.2<dd<0.3 and 0.3<along<(NW-NE).length-0.3): continue
    gap=None
    for w in Wp:
        h=T.ray_cast(Vector((w.x,w.y,w.z+3.0)),Vector((0,0,-1)))
        if h[0] is None: continue
        gg=w.z-h[0].z; gap=gg if gap is None else min(gap,gg)
    if gap is None: continue
    gaps.append(gap)
    if gap>-0.01:
        dz=-(gap+0.02)
        for x in comp: w=M@x.co; w.z+=dz; x.co=Mi@w
        moved+=1
bm.to_mesh(bme); bm.free(); bme.update(); gaps.sort()
print('F406F north barrel pieces',len(gaps),'moved',moved,'gap min/med/max %.2f %.2f %.2f'%(gaps[0],gaps[len(gaps)//2],gaps[-1]) if gaps else '',flush=True)
ob['mx_note_ws406f']='ws406: N pavilion north eave slot closed with a tile strip 0.80 m (UNVERIFIED), mask north edge 1.0 m out'
