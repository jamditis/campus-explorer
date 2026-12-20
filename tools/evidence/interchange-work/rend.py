import bpy,sys,json,math
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=12;sc.cycles.use_denoising=True;sc.render.threads_mode='FIXED';sc.render.threads=10
sc.render.resolution_x,sc.render.resolution_y=1000,620
s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN'));s.data.energy=3;s.rotation_euler=(math.radians(45),0,math.radians(200));sc.collection.objects.link(s)
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.75,.85,1,1)
for n,p,t in json.load(open(a[0])):
    c=bpy.data.objects.new(n,bpy.data.cameras.new(n));sc.collection.objects.link(c);c.location=p;c.data.lens=26;c.data.clip_end=4000
    c.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler();sc.camera=c;sc.render.filepath=f'{a[1]}/{n}.png';bpy.ops.render.render(write_still=True)
