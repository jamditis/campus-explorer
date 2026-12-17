# ws401 f401h (run after f401a-f, instead of f401g): per-face em_ringforce leaves a ragged, triangle-stepped edge where the
# tile pavilions meet the pale band. In Roof_tile_or_membrane__life_ws401 the tile mask now comes from world position:
# tile = sloped (0.3 < normal z < 0.97) AND inside the two tile pavilions of the 2020 ortho (keep_tile boxes from f401a in
# the building's u/v axes), so the tile/membrane split is a straight line. Feeds EM_inv in place of the em_ringforce attribute.
import bpy
Ux,Uy=0.9777832367586061,-0.20961856290382183; Vx,Vy=0.20961856290382183,0.9777832367586061
m=bpy.data.materials['Roof_tile_or_membrane__life_ws401']; nt=m.node_tree; N=nt.nodes; L=nt.links
def node(t,name,op=None,a=None,b=None):
    n=N.get(name) or N.new(t); n.name=name
    if op: n.operation=op
    if a is not None: n.inputs[0].default_value=a
    if b is not None: n.inputs[1].default_value=b
    return n
def link(o,i): L.new(o,i)
geo=node('ShaderNodeNewGeometry','LH401_geo'); sp=node('ShaderNodeSeparateXYZ','LH401_pos'); link(geo.outputs['Position'],sp.inputs[0])
sn=node('ShaderNodeSeparateXYZ','LH401_nrm'); link(geo.outputs['Normal'],sn.inputs[0])
def lin(name,cx,cy):
    a=node('ShaderNodeMath',name+'_x','MULTIPLY',b=cx); link(sp.outputs['X'],a.inputs[0])
    s=node('ShaderNodeMath',name,'MULTIPLY_ADD'); link(sp.outputs['Y'],s.inputs[0]); s.inputs[1].default_value=cy; link(a.outputs[0],s.inputs[2])
    return s
u=lin('LH401_u',Ux,Uy); v=lin('LH401_v',Vx,Vy)
def cmp(name,src,op,t):
    c=node('ShaderNodeMath',name,op,b=t); link(src.outputs[0],c.inputs[0]); return c
def mul(name,a,b):
    c=node('ShaderNodeMath',name,'MULTIPLY'); link(a.outputs[0],c.inputs[0]); link(b.outputs[0],c.inputs[1]); return c
nA=mul('LH401_boxN',cmp('LH401_vN','v' and v,'GREATER_THAN',87.3),cmp('LH401_uN',u,'LESS_THAN',13.8))
w1=mul('LH401_w1',cmp('LH401_uW',u,'LESS_THAN',-5.6),cmp('LH401_vW0',v,'GREATER_THAN',61.5))
nB=mul('LH401_boxW',w1,cmp('LH401_vW1',v,'LESS_THAN',75.3))
box=node('ShaderNodeMath','LH401_box','MAXIMUM'); link(nA.outputs[0],box.inputs[0]); link(nB.outputs[0],box.inputs[1])
z0=node('ShaderNodeMath','LH401_nz0','GREATER_THAN',b=0.3); link(sn.outputs['Z'],z0.inputs[0])
z1=node('ShaderNodeMath','LH401_nz1','LESS_THAN',b=0.97); link(sn.outputs['Z'],z1.inputs[0])
tile=mul('LH401_tile',mul('LH401_slope',z0,z1),box)
inv=N['EM_inv']; done=0
for s in inv.inputs:
    for l in list(s.links):
        if l.from_node.name=='EM_ringforce': L.remove(l); link(tile.outputs[0],s); done+=1
assert done==1, done
print('F401H tile mask wired; EM_ringforce users left',sum(1 for l in L if l.from_node.name=='EM_ringforce'),flush=True)
