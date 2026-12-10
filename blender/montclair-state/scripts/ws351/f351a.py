# ws351 f351a: Schmitt-CCIS link / CCIS tan block base tone from Joe's photo 09 (Dec 3).
# Photo 09 sunlit pier base median sRGB (194,177,145), CCIS base (213,198,163): warmer and more saturated than the flat
# (0.50,0.46,0.38) linear = sRGB ~(188,180,166) the model had ("reads pale", ws328 self-review). New base tone linear
# (0.55,0.45,0.29) ~ sRGB (194,179,147), same luminance band. Adds block coursing (0.30 m courses, 0.60 m blocks,
# thin darker joints) in the link frame (U=(0.9188,-0.3947)) so piers read as ashlar like the photo. Course size UNVERIFIED.
import bpy
m=bpy.data.materials['QF_CCIS_plinth_tan_ashlar_photo']
nt=m.node_tree; N=nt.nodes; Lk=nt.links
bs=next(n for n in N if n.type=='BSDF_PRINCIPLED')
for n in list(N):
    if n.name.startswith('F351'): N.remove(n)
def nn(t,name,loc):
    n=N.new(t); n.name='F351_'+name; n.label=n.name; n.location=loc; return n
g=nn('ShaderNodeNewGeometry','geo',(-1400,0))
dU=nn('ShaderNodeVectorMath','dotU',(-1200,100)); dU.operation='DOT_PRODUCT'; dU.inputs[1].default_value=(0.9188,-0.3947,0)
dV=nn('ShaderNodeVectorMath','dotV',(-1200,-50)); dV.operation='DOT_PRODUCT'; dV.inputs[1].default_value=(0.3947,0.9188,0)
nU=nn('ShaderNodeVectorMath','nU',(-1200,-200)); nU.operation='DOT_PRODUCT'; nU.inputs[1].default_value=(0.9188,-0.3947,0)
ab=nn('ShaderNodeMath','absnU',(-1000,-200)); ab.operation='ABSOLUTE'
mx=nn('ShaderNodeMix','h',(-800,50)); mx.data_type='FLOAT'
sz=nn('ShaderNodeSeparateXYZ','sep',(-1000,-350))
cb=nn('ShaderNodeCombineXYZ','comb',(-600,0))
br=nn('ShaderNodeTexBrick','brick',(-400,0))
br.inputs['Color1'].default_value=(0.55,0.45,0.29,1); br.inputs['Color2'].default_value=(0.585,0.48,0.315,1)
br.inputs['Mortar'].default_value=(0.40,0.34,0.24,1); br.inputs['Scale'].default_value=1.0
br.inputs['Mortar Size'].default_value=0.007; br.inputs['Mortar Smooth'].default_value=0.2
br.inputs['Brick Width'].default_value=0.60; br.inputs['Row Height'].default_value=0.30
br.offset=0.5; br.squash=1.0
bp=nn('ShaderNodeBump','bump',(-150,-250)); bp.inputs['Strength'].default_value=0.15; bp.inputs['Distance'].default_value=0.01
Lk.new(g.outputs['Position'],dU.inputs[0]); Lk.new(g.outputs['Position'],dV.inputs[0]); Lk.new(g.outputs['Normal'],nU.inputs[0])
Lk.new(nU.outputs['Value'],ab.inputs[0])
Lk.new(ab.outputs[0],mx.inputs['Factor']); Lk.new(dU.outputs['Value'],mx.inputs['A']); Lk.new(dV.outputs['Value'],mx.inputs['B'])
Lk.new(g.outputs['Position'],sz.inputs[0])
Lk.new(mx.outputs['Result'],cb.inputs['X']); Lk.new(sz.outputs['Z'],cb.inputs['Y'])
Lk.new(cb.outputs[0],br.inputs['Vector'])
Lk.new(br.outputs['Color'],bs.inputs['Base Color'])
Lk.new(br.outputs['Fac'],bp.inputs['Height']); Lk.new(bp.outputs['Normal'],bs.inputs['Normal'])
bs.inputs['Base Color'].default_value=(0.55,0.45,0.29,1)  # stand-in tone for flat exporters
m.diffuse_color=(0.55,0.45,0.29,1)
print('F351A material',m.name,'users',m.users)
