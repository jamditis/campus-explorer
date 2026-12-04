# ws314: tiny check render (appends only the Kasser ramp area objects, no terrain). env F, OUT prefix, EXTRA (comma names)
import bpy, os, math, json
from mathutils import Vector
F=os.environ['F']; OUT=os.environ['OUT']
P0=Vector((-187.0,-57.87,0)); U=Vector((0.9662,-0.2577,0)); NN=Vector((-0.2577,-0.9662,0))
def W(s,d,z): return P0+U*s+NN*d+Vector((0,0,z))
with bpy.data.libraries.load(F) as (a,b):
    names=[n for n in a.objects if n.startswith(('WS309','WS310','WS311','WS314')) or n in ('COLE_plaza_deck_bs','Alexander Kasser Theater roof (LiDAR)','Alexander Kasser Theater walls','Alexander Kasser Theater eave soffit + fascia + rafter tails')]
    names+= [n for n in os.environ.get('EXTRA','').split(',') if n]
    b.objects=names
for o in b.objects:
    if o: bpy.context.scene.collection.objects.link(o)
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.render.resolution_x=1000; sc.render.resolution_y=750
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sun.data.energy=4; sun.rotation_euler=(1.0,0.2,0.9); sc.collection.objects.link(sun)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=0.7
# ground stand-in
bpy.ops.mesh.primitive_plane_add(size=300,location=(W(8,2,0).x,W(8,2,0).y,130.0)); g=bpy.context.object; 
gm=bpy.data.materials.new('g'); gm.diffuse_color=(0.4,0.4,0.38,1); g.data.materials.append(gm)
def shot(loc,tgt,lens,out):
    cd=bpy.data.cameras.new('c'); cd.lens=lens; c=bpy.data.objects.new('c',cd); sc.collection.objects.link(c)
    c.location=loc; c.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); sc.camera=c
    sc.render.filepath=out; bpy.ops.render.render(write_still=True)
for nm,(l,t,ln) in json.loads(os.environ['CAMS']).items():
    shot(W(*l),W(*t),ln,OUT+'_'+nm+'.png')
