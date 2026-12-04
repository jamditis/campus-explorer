# ws311: tiny check render (appends only the ws310 slab + ws311 band, no terrain): plan view + low oblique of the band
import bpy, os, math
from mathutils import Vector
F='/workspace/nj-scenes/montclair-state/montclair_state_ws311e.blend'
N=['WS310_Kasser_E_plaza_paving_over_lawn_PH02_ORTHO_UNVERIFIED','WS311_Kasser_E_stair_foot_brick_band_straight_PH02_UNVERIFIED','WS311_Kasser_E_stair_foot_slab_hole_patch_UNVERIFIED','COLE_plaza_deck_bs']
with bpy.data.libraries.load(F) as (a,b): b.objects=N
for o in b.objects: bpy.context.scene.collection.objects.link(o)
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.render.resolution_x=900; sc.render.resolution_y=700
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sun.rotation_euler=(0.7,0.2,0.5); sc.collection.objects.link(sun)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=0.6
def shot(loc,tgt,lens,out):
    cd=bpy.data.cameras.new('c'); cd.lens=lens; c=bpy.data.objects.new('c',cd); sc.collection.objects.link(c)
    c.location=loc; c.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); sc.camera=c
    sc.render.filepath=out; bpy.ops.render.render(write_still=True)
shot((-175,-51,150),(-175,-51.01,130),35,'/workspace/nj-scenes/scratch_ws311/quick_plan.png')
shot((-166.5,-57.8,131.85),(-195.1,-52.0,133.6),24,'/workspace/nj-scenes/scratch_ws311/quick_eye.png')
