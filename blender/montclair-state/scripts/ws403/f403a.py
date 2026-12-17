# ws403 f403a: (1) apply geo403 (clean hip roof + straight valleys on Life Hall's west tile pavilion) and flat-shade those faces;
# (2) clip Life Hall window reveal verts above 145.0 (head pieces poked up through the eave as white bars on the tile);
# (3) Life Hall roof shader: west pavilion tile mask follows the valleys (u + 6.5 < min(v - 62.44, 73.42 - v)) instead of the
# straight box cut at u = -5.6.
import bpy, json
from mathutils import Vector
S='/workspace/nj-scenes/montclair-state/scripts/ws403/'
P={int(k):x for k,x in json.load(open(S+'lh403_xyz.json')).items()}
ob=bpy.data.objects['Life Hall roof (LiDAR)']; me=ob.data; assert me.users==1
M=ob.matrix_world; Mi=M.inverted()
for i,w in P.items(): me.vertices[i].co=Mi@Vector(w)
ps=set(P); f=0
for p in me.polygons:
    if p.material_index==0 and any(i in ps for i in p.vertices): p.use_smooth=False; f+=1
me.update()
rv=bpy.data.objects['Life Hall window reveals + sills']; rm=rv.data; assert rm.users==1
RM=rv.matrix_world; RMi=RM.inverted(); c=0
for vx in rm.vertices:
    w=RM@vx.co
    if w.z>145.0: w.z=145.0; vx.co=RMi@w; c+=1
rm.update()
nt=bpy.data.materials['Roof_tile_or_membrane__life_ws401'].node_tree; N=nt.nodes; L=nt.links
def math(name,op,a=None,b=None,loc=(0,0)):
    n=N.new('ShaderNodeMath'); n.name=name; n.operation=op; n.location=loc
    for k,x in enumerate((a,b)):
        if isinstance(x,(int,float)): n.inputs[k].default_value=x
        elif x is not None: L.new(x,n.inputs[k])
    return n
vo=N['LH401_v'].outputs[0]; uo=N['LH401_u'].outputs[0]
a=math('LH403_a','SUBTRACT',vo,62.44); b=math('LH403_b','SUBTRACT',73.42,vo)
mn=math('LH403_min','MINIMUM',a.outputs[0],b.outputs[0]); t=math('LH403_t','ADD',uo,6.5)
lt=math('LH403_uW','LESS_THAN',t.outputs[0],mn.outputs[0])
w1=N['LH401_w1']; s=[x for x in w1.inputs if x.is_linked and x.links[0].from_node.name=='LH401_uW'][0]
L.new(lt.outputs[0],s)
ob['mx_note_ws403']='W pavilion clean hips (%d verts, %d flat faces); reveals clipped at 145.0 (%d verts); W tile mask follows valleys'%(len(P),f,c)
print('F401 ws403a',ob['mx_note_ws403'])
