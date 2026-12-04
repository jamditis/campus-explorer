# ws314 f314a (merge208 CHAIN, on main ws311e): Kasser E-W ADA ramp detail from Joe's Dec 3 photo 01 (never committed).
# Facade frame as f309c: P0 (-187.0,-57.87), u east (s), n south (d). Ramp walls d 0.35..0.65 (N) and 2.45..2.75 (S), mouth s 12.5.
# Adds (all UNVERIFIED in size/position unless noted; names <=63 chars):
#  1 coping lip: 4 cm overhang, 7 cm thick cap on both ramp walls (photo 01: white cap projects past the wall face).
#  2 end piers at the mouth end of both walls (photo 01: the wall ends in a thicker block).
#  3 wall sconce on the east end face of the north pier (photo 01 shows a small lamp on that wall end).
#  4 brick band across the ramp mouth (s 12.5..12.94, d -1.4..4.0), same red paver as the stair-foot band, straight in plan.
#  5 drain grate moved off the lane to the south wall's foot (photo 01: grate sits in front of the south wall end, not across the
#    lane) and rebuilt with slots (frame + 20 bars over a dark pan).
#  6 (dropped) terrace scoring; the flat strip beside the ramp is the real stair-top terrace, now framed by the new coping lip.
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F314A'; OB=bpy.data.objects; MA=bpy.data.materials
P0=Vector((-187.0,-57.87,0)); U=Vector((0.9662,-0.2577,0)); NN=Vector((-0.2577,-0.9662,0))
def W(s,d,z): return P0+U*s+NN*d+Vector((0,0,z))
M_WALL=MA['Arcade_stucco_white_ck']; M_DARK=MA['Arcade_joint_dark_ck']; M_BR=MA['North_Feliciano_paver_brick_red']; M_STEP=MA['Kasser_step_concrete_cm']
if 'WS314_grate_steel' in MA: M_STEEL=MA['WS314_grate_steel']
else:
    M_STEEL=MA.new('WS314_grate_steel'); M_STEEL.use_nodes=True; bs=M_STEEL.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=(0.16,0.16,0.17,1); bs.inputs['Metallic'].default_value=0.8; bs.inputs['Roughness'].default_value=0.45
if 'WS314_sconce_lens' in MA: M_LENS=MA['WS314_sconce_lens']
else:
    M_LENS=MA.new('WS314_sconce_lens'); M_LENS.use_nodes=True; bs=M_LENS.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=(0.9,0.88,0.8,1); bs.inputs['Roughness'].default_value=0.3
col=bpy.data.collections.get('WS309_Kasser_ADA_ramp_EW_JOE20261203') or bpy.context.scene.collection
SRC='Joe photo 01 2026-12-03 (Kasser ramp from W) + ws309 ramp frame; ws314 f314a'
def mk(name,b,mats,src=SRC,c=None):
    assert len(name)<=63,name
    bmesh.ops.recalc_face_normals(b,faces=b.faces); me=bpy.data.meshes.new(name); b.to_mesh(me); b.free()
    for m in mats: me.materials.append(m)
    o=bpy.data.objects.new(name,me); (c or col).objects.link(o); o['source']=src; return o
def box(b,s0,s1,d0,d1,z0,z1,mi=0):
    vs=[b.verts.new(W(s,d,(z0 if k==0 else z1))) for k in (0,1) for d in (d0,d1) for s in (s0,s1)]
    for fi in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)): b.faces.new([vs[i] for i in fi]).material_index=mi
for n in [o.name for o in OB if o.name.startswith('WS314_')]:
    o=OB[n]; me=o.data; OB.remove(o,do_unlink=True); bpy.data.meshes.remove(me)
ZT=131.95  # wall top
# 1 coping
b=bmesh.new()
box(b,-1.55,12.56,2.40,2.80,ZT,ZT+0.07)
box(b,1.45,12.56,0.30,0.70,ZT,ZT+0.07)
mk('WS314_Kasser_ramp_wall_coping_PH01_UNVERIFIED',b,[M_WALL])
# 2 end piers (wider block at the mouth end; outside the lane so the lane width is unchanged)
b=bmesh.new()
box(b,11.85,12.62,2.45,3.05,129.95,ZT+0.11)   # S pier, grows outward (south)
box(b,11.85,12.62,-0.12,0.65,129.95,ZT+0.11)  # N pier, grows toward the stair side
mk('WS314_Kasser_ramp_mouth_end_piers_PH01_UNVERIFIED',b,[M_WALL])
# 3 sconce on the north pier's east end face (s 12.62), centred d 0.26, 1.4 m above the deck at the mouth
b=bmesh.new(); zs=131.55; ds=0.26
box(b,12.62,12.70,ds-0.07,ds+0.07,zs-0.16,zs+0.16,0)
mk('WS314_Kasser_ramp_N_pier_sconce_PH01_UNVERIFIED',b,[M_STEEL])
b=bmesh.new(); box(b,12.70,12.74,ds-0.045,ds+0.045,zs-0.10,zs+0.10,0)
mk('WS314_Kasser_ramp_N_pier_sconce_lens_PH01_UNVERIFIED',b,[M_LENS])
# deck / paving height sampler
dg=bpy.context.evaluated_depsgraph_get()
tr=[]
for nm in ('WS310_Kasser_E_plaza_paving_over_lawn_PH02_ORTHO_UNVERIFIED','WS311_Kasser_E_stair_foot_slab_hole_patch_UNVERIFIED','COLE_plaza_deck_bs'):
    o=OB.get(nm)
    if o: tr.append((o,BVHTree.FromObject(o,dg),o.matrix_world.inverted()))
def zat(s,d):
    best=None
    for o,t,wi in tr:
        h=t.ray_cast(wi@W(s,d,140),(wi.to_3x3()@Vector((0,0,-1))).normalized())
        if h[0] is not None:
            z=(o.matrix_world@h[0]).z
            if best is None or z>best: best=z
    return best
# 4 brick band across the mouth
SA=[12.5,12.72,12.94]; DS=[-1.4+0.25*i for i in range(int((4.0+1.4)/0.25)+1)]
b=bmesh.new(); uv=b.loops.layers.uv.new('UVMap'); rows=[]
for d in DS:
    r=[]
    for s in SA:
        z=zat(s,d)
        if z is None: z=zat(12.94,d) or 130.2
        r.append(b.verts.new(W(s,d,z+0.008)))
    rows.append(r)
nq=0
for i,(r0,r1) in enumerate(zip(rows,rows[1:])):
    for q in range(2):
        f=b.faces.new((r0[q],r0[q+1],r1[q+1],r1[q]))
        if f.normal.z<0: f.normal_flip()
        for lp in f.loops:
            for rr,dd in ((r0,DS[i]),(r1,DS[i+1])):
                for k,v in enumerate(rr):
                    if lp.vert is v: lp[uv].uv=(dd+1.4,SA[k]-12.5+0.3)
        nq+=1
for r0,r1 in zip(rows,rows[1:]):
    a0,a1=r0[-1],r1[-1]; c0=b.verts.new(a0.co-Vector((0,0,0.15))); c1=b.verts.new(a1.co-Vector((0,0,0.15))); b.faces.new((a0,a1,c1,c0))
mk('WS314_Kasser_ramp_mouth_brick_band_PH01_UNVERIFIED',b,[M_BR])
print(TAG,'band quads',nq)
# 5 grate: remove the ws309 one, rebuild with slots at the south wall foot
old=OB.get('WS309_Kasser_ADA_ramp_EW_mouth_drain_grate_PH01_UNVERIFIED')
if old: me=old.data; OB.remove(old,do_unlink=True); bpy.data.meshes.remove(me)
GS0,GS1,GD0,GD1=13.0,13.5,2.1,3.3
zg=max(zat(s,d) or 0 for s in (GS0,GS1) for d in (GD0,GD1))
b=bmesh.new(); box(b,GS0,GS1,GD0,GD1,zg-0.05,zg-0.02,0)  # pan, 2 cm below the paving face
mk('WS314_Kasser_ramp_foot_grate_pan_PH01_UNVERIFIED',b,[M_DARK])
b=bmesh.new()
box(b,GS0,GS1,GD0,GD0+0.04,zg-0.02,zg+0.012); box(b,GS0,GS1,GD1-0.04,GD1,zg-0.02,zg+0.012)
box(b,GS0,GS0+0.04,GD0,GD1,zg-0.02,zg+0.012); box(b,GS1-0.04,GS1,GD0,GD1,zg-0.02,zg+0.012)
n=20; pitch=(GS1-GS0-0.08)/n
for k in range(n): s0=GS0+0.04+k*pitch+pitch*0.25; box(b,s0,s0+pitch*0.5,GD0+0.04,GD1-0.04,zg-0.02,zg+0.012)
mk('WS314_Kasser_ramp_foot_grate_bars_PH01_UNVERIFIED',b,[M_STEEL])
print(TAG,'grate z',round(zg,3))
# 6 (dropped in review: scored joints on the terrace strip clashed with the neighbouring paving pattern; photo 01 shows that terrace flat)
# checks: no new object below ground handled by construction (all boxes stand on / above slabs)
print(TAG,'objects',[o.name for o in OB if o.name.startswith('WS314_')])
