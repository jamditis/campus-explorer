# ws407 f407b (CHAIN for run407.sh): Life Hall north pavilion, SW valley. Where the pavilion's south face meets the west band, a strip
# of flat main-roof faces at ZT (147.74) is left between the band crest (u ~ -1.35) and the line where the south face rises out of the
# flat roof (v ~ 90.84). From above it read as a pale grey wedge between two tile slopes. The tile mask skips flat faces, so those faces
# (flat, z > 147.70, inside the pavilion square, west of the band crest) now count as tile: the tile runs straight into the valley.
# Geometry unchanged. Face list from insp407b.py.
import bpy
nt=bpy.data.materials['Roof_tile_or_membrane__life_ws401'].node_tree; N=nt.nodes; L=nt.links
def m(name,op,a,b):
    n=N.new('ShaderNodeMath'); n.name=name; n.label=name; n.operation=op
    for i,x in enumerate((a,b)):
        if isinstance(x,(int,float)): n.inputs[i].default_value=x
        else: L.new(x,n.inputs[i])
    return n
u=N['LH401_u'].outputs[0]; v=N['LH401_v'].outputs[0]; z=N['LH401_pos'].outputs['Z']; nz=N['LH401_nrm'].outputs['Z']
a=m('LH407_zhi','GREATER_THAN',z,147.70)
b=m('LH407_flat','GREATER_THAN',nz,0.97)
c=m('LH407_uW','LESS_THAN',u,-1.30)
d=m('LH407_uE','GREATER_THAN',u,-6.0)
e=m('LH407_vN','LESS_THAN',v,91.8)
p=m('LH407_m1','MULTIPLY',a.outputs[0],b.outputs[0])
p=m('LH407_m2','MULTIPLY',p.outputs[0],c.outputs[0])
p=m('LH407_m3','MULTIPLY',p.outputs[0],d.outputs[0])
p=m('LH407_m4','MULTIPLY',p.outputs[0],e.outputs[0])
p=m('LH407_wedge','MULTIPLY',p.outputs[0],N['LH405_boxN'].outputs[0])
t=N['LH401_tile']; inv=N['EM_inv']
for l in list(L):
    if l.from_node==t and l.to_node==inv: L.remove(l)
mx=m('LH407_tile','MAXIMUM',t.outputs[0],p.outputs[0])
L.new(mx.outputs[0],inv.inputs[1])
print('F407B wedge term added; EM_inv input from',inv.inputs[1].links[0].from_node.name,flush=True)
bpy.data.objects['Life Hall roof (LiDAR)']['mx_note_ws407']='ws407: flat faces in the N pavilion SW valley (west of band crest) take the tile mask'
print('F407B done',flush=True)
