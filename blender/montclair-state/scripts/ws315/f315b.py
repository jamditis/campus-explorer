# ws315 f315b (after f315a): remove the base terrain + grass points inside the walled Annex sunken walk footprint (stair + slab),
# as ws254 did under the Feliciano recess stair. The terrain (no 2023 LiDAR here; older DTM) rises toward the S wall and poked
# through the new stair treads and the slab's W end (ws315a test renders). The footprint is closed on every side by the S wall,
# the N return / L0_low facade, the W riser and the E riser, and covered by the stair solids and the slab, so no hole shows.
import bpy, bmesh
from mathutils import Vector
TAG='F315B'; OB=bpy.data.objects
P0=Vector((-12.0,266.0,0)); U=Vector((0.913,-0.409,0)); NN=Vector((0.409,0.913,0))
def SDw(w): q=Vector((w.x,w.y,0))-P0; return q.dot(U),q.dot(NN)
def dface(s): return 6.4 if s<8.0 else 6.4+0.0176*(s-8.0)
S0,S1,D0=1.15,27.1,0.9
def inside(s,d,m=0.003): return S0+m<s<S1-m and D0+m<d<dface(s)+0.1
for n in ('Terrain_LiDAR_DTM_1m','QW_DTM_north_edge_ramp_UNVERIFIED','QY_plaza_rim_band_313024781_UNVERIFIED'):
    print(TAG,n,'mods',[m.type+':'+m.name for m in OB[n].modifiers])
    o=OB[n]; aw=o.matrix_world; ai=aw.inverted(); bm=bmesh.new(); bm.from_mesh(o.data)
    def inz(f):
        s,d=SDw(aw@f.calc_center_median()); return S0-3<s<S1+3 and -2<d<10
    def bis(co,no):
        g=[f for f in bm.faces if inz(f)]; ge=list({e for f in g for e in f.edges}); gv=list({v for f in g for v in f.verts})
        bmesh.ops.bisect_plane(bm,geom=g+ge+gv,plane_co=ai@co,plane_no=(ai.to_3x3()@no).normalized())
    P=lambda s,d: P0+U*s+NN*d
    bis(P(S0,0),U); bis(P(S1,0),U); bis(P(0,D0),NN)
    dead=[f for f in bm.faces if inz(f) and inside(*SDw(aw@f.calc_center_median()))]
    zs=[(aw@f.calc_center_median()).z for f in dead]
    print(TAG,n,'faces deleted',len(dead),'z',round(min(zs),2) if zs else None,round(max(zs),2) if zs else None)
    bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update()
for o in list(OB):
    if o.type=='MESH' and 'grass_points' in o.name and len(o.data.polygons)==0:
        aw=o.matrix_world
        kill=[v.index for v in o.data.vertices if inside(*SDw(aw@v.co),0)]
        if kill:
            bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
            bmesh.ops.delete(bm,geom=[bm.verts[i] for i in kill],context='VERTS'); bm.to_mesh(o.data); bm.free()
            print(TAG,'grass points removed',o.name,len(kill))
