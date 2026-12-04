import bpy,os,json
from mathutils import Vector
F=os.environ['F']; OUT=os.environ['OUT']
with bpy.data.libraries.load(F) as (a,b):
    nm=['WS60_terrain_edge_apron_LiDAR_to_skirt','QXP_pedestrian_area_313024781_paving_UNVERIFIED','QW_DTM_north_edge_ramp']
    nm+=[n for n in a.objects if n.startswith(('StudentCenter L0_low','StudentCenter L1_high','StudentCenterAnnex','QY_plaza_rim','QXP_footway','StudentCenter court','WS314'))]
    b.objects=nm; b.materials=[m for m in a.materials if m in ('Arcade_stucco_white_ck','WS23_Annex_coping_white_JoePhoto','Arcade_joint_dark_ck','WS6_Glass_dark_reflective_UNVERIFIED','WS161_window_frame_aluminium_clear','WS152_Freeman_fascia_white_metal_UNVERIFIED','Sign_letters_black_matte_er','WS169_galvanised_steel')]
for o in b.objects:
    if o: bpy.context.scene.collection.objects.link(o)
for s in os.environ.get('CH','').split(','):
    if s: exec(open(s).read())
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.render.resolution_x=1000; sc.render.resolution_y=750
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sun.data.energy=4; sun.rotation_euler=(0.9,0.2,0.4); sc.collection.objects.link(sun)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=0.7
P0=Vector((-12.0,266.0,0)); U=Vector((0.913,-0.409,0)); NN=Vector((0.409,0.913,0))
def W(s,d,z): return P0+U*s+NN*d+Vector((0,0,z))
for nm,(l,t,ln) in json.loads(os.environ['CAMS']).items():
    cd=bpy.data.cameras.new('c'); cd.lens=ln; c=bpy.data.objects.new('c',cd); sc.collection.objects.link(c)
    c.location=W(*l); c.rotation_euler=(W(*t)-W(*l)).to_track_quat('-Z','Y').to_euler(); sc.camera=c
    sc.render.filepath=OUT+'_'+nm+'.png'; bpy.ops.render.render(write_still=True)
