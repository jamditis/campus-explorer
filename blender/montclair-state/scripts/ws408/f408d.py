# ws408 f408d (CHAIN for run408.sh): Dickson Hall wing step wall. ray408b (horizontal rays at 147-152.7 m on ws408c): north of y ~100
# the raster drape's step wall has holes and set-backs up to 1.25 m in its upper part (y ~107-112, ~147), so you look into the
# brick DSM box behind it; the wall reads ragged from the SE. Replace that stretch with one clean straight wall: a box on the line
# x = -169.37 + 0.07 y, outer face 2 cm proud of it (covers the old drape faces), 1.9 m deep into the wing, from the low roof
# (145.24) to 152.53 (2 cm over the wing roof, so its top hides the ragged drape edge behind the wall line), y 99.5 to 158.3. Sides buff brick (same material as the
# parapet raise), top roof membrane. The short north stretch of parapet (PY/PX/PZ, set back 0.36 m at y > 146.5) moves out
# onto the new wall face (x-only). South of y 99.5 the parapet already sits on the line and is left alone.
import bpy, bmesh
K=0.07; S0=-169.37; Y0=99.5; Y1=158.3; D0=0.02; D1=-1.90; Z0=145.24; Z1=152.53
R=bpy.data.objects['Dickson Hall roof (LiDAR)']
mb=bpy.data.materials['PE_Dickson_brick_buff_no_red_spandrel_UNVERIFIED']; mt=bpy.data.materials['Roof_tile_or_membrane']
X=lambda y,d: S0+K*y+d
V=[(X(Y0,D0),Y0,Z0),(X(Y1,D0),Y1,Z0),(X(Y1,D1),Y1,Z0),(X(Y0,D1),Y0,Z0),(X(Y0,D0),Y0,Z1),(X(Y1,D0),Y1,Z1),(X(Y1,D1),Y1,Z1),(X(Y0,D1),Y0,Z1)]
F=[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)]
me=bpy.data.meshes.new('WS408_Dickson_wing_east_step_wall'); me.from_pydata(V,[],F); me.update()
me.materials.append(mb); me.materials.append(mt)
for p in me.polygons: p.material_index=1 if p.index==4 else 0
# box UVs: planar per face at the parapet raise's UV density (measured from its largest face) so the brick scale matches
pr=bpy.data.objects['PY_Dickson_wing_parapet_raise_UNVERIFIED'].data; pf=max(pr.polygons,key=lambda q:q.area); ul=pr.uv_layers.active.data
l0,l1=list(pf.loop_indices)[:2]; a=pr.vertices[pr.loops[l0].vertex_index].co; b=pr.vertices[pr.loops[l1].vertex_index].co
DEN=(ul[l1].uv-ul[l0].uv).length/max((b-a).length,1e-6); print('F408d UV density per m %.4f'%DEN,flush=True)
uv=me.uv_layers.new(name=pr.uv_layers.active.name)
for p in me.polygons:
    for li in p.loop_indices:
        co=me.vertices[me.loops[li].vertex_index].co
        uv.data[li].uv=((co.y if abs(p.normal.y)<0.5 else co.x)*DEN,(co.z if abs(p.normal.z)<0.5 else co.x)*DEN)
ob=bpy.data.objects.new('WS408_Dickson_wing_east_step_wall_UNVERIFIED',me)
for c in R.users_collection: c.objects.link(ob)
ob['mx_note_ws408']='ws408: clean straight step wall replacing the ragged raster drape wall (y 99.5-158.3); brick/thickness UNVERIFIED'
print('F408d wall object',ob.name,'collections',[c.name for c in R.users_collection],flush=True)
tot=0
for nm in ['PY_Dickson_wing_parapet_raise_UNVERIFIED','PY_Dickson_wing_parapet_coping_UNVERIFIED','PY_Dickson_wing_parapet_back_roofstrip_UNVERIFIED','PX_Dickson_wing_parapet_infill_UNVERIFIED','PZ_Dickson_wing_coping_drip_stain_UNVERIFIED','PZ_Dickson_wing_coping_joints_corners_UNVERIFIED','PZ_Dickson_wing_infill_seam_bridges_UNVERIFIED']:
    o=bpy.data.objects[nm]; m=o.data; mw=o.matrix_world; mi=mw.inverted(); n=0
    assert m.users==1
    for v in m.vertices:
        p=mw@v.co; ds=p.x-K*p.y-S0
        if p.y>146.5 and p.y<160.5 and -0.75<ds<0.2 and p.z>148:
            p.x+=0.36; v.co=mi@p; n+=1
    m.update(); tot+=n
    if n: o['mx_note_ws408']='ws408: north stretch of the east parapet moved out 0.36 m onto the straight step wall'
    print('F408d moved',n,'verts in',nm,flush=True)
print('F408d parapet verts moved',tot,flush=True)
# generic el coping strips under the new wall top (152.47-152.56 would poke 3 cm through it): drop faces inside the wall's plan
el=bpy.data.objects['el coping strips Dickson Hall (generic, UNVERIFIED profile)']; em=el.data; ew=el.matrix_world
assert em.users==1
bm=bmesh.new(); bm.from_mesh(em)
def inz(p): ds=p.x-K*p.y-S0; return Y0-0.05<p.y<Y1+0.05 and D1-0.05<ds<D0+0.4 and p.z>152.2
kill=[f for f in bm.faces if all(inz(ew@v.co) for v in f.verts)]
bmesh.ops.delete(bm,geom=kill,context='FACES'); bm.to_mesh(em); bm.free(); em.update()
print('F408d el coping faces removed under the new wall top',len(kill),flush=True)
print('F408d done',flush=True)
