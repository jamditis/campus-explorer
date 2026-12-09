# ws340 f340b (merge208 CHAIN, on ws340a): court plants were smooth CG domes up close. Both plant materials get a fine leafy
# bump (noise ~35/m + voronoi ~60/m) and a per-point colour variation (darker hollows, lighter tips). Look only; UNVERIFIED species.
import bpy
TAG='F340B'
for nm in ('WS339_Court_low_plants','WS340_Court_low_plants_olive_UNVERIFIED'):
    m=[x for x in bpy.data.materials if x.name.startswith(nm)][0]; nt=m.node_tree; N=nt.nodes; Lk=nt.links
    bs=[n for n in N if n.type=='BSDF_PRINCIPLED'][0]
    if any(n.name.startswith('F340B') for n in N): continue
    tc=N.new('ShaderNodeTexCoord'); tc.name='F340B_tc'
    nz=N.new('ShaderNodeTexNoise'); nz.name='F340B_noise'; nz.inputs['Scale'].default_value=35; nz.inputs['Detail'].default_value=6; nz.inputs['Roughness'].default_value=0.65
    vo=N.new('ShaderNodeTexVoronoi'); vo.name='F340B_vor'; vo.inputs['Scale'].default_value=60
    mx=N.new('ShaderNodeMath'); mx.name='F340B_mix'; mx.operation='MULTIPLY'
    Lk.new(tc.outputs['Object'],nz.inputs['Vector']); Lk.new(tc.outputs['Object'],vo.inputs['Vector'])
    Lk.new(nz.outputs['Fac'],mx.inputs[0]); Lk.new(vo.outputs['Distance'],mx.inputs[1])
    bp=N.new('ShaderNodeBump'); bp.name='F340B_bump'; bp.inputs['Strength'].default_value=0.8; bp.inputs['Distance'].default_value=0.03
    Lk.new(mx.outputs['Value'],bp.inputs['Height']); Lk.new(bp.outputs['Normal'],bs.inputs['Normal'])
    base=tuple(bs.inputs['Base Color'].default_value)
    if bs.inputs['Base Color'].is_linked: base=(0.05,0.11,0.04,1)
    cr=N.new('ShaderNodeValToRGB'); cr.name='F340B_ramp'
    cr.color_ramp.elements[0].color=(base[0]*0.45,base[1]*0.45,base[2]*0.45,1)
    cr.color_ramp.elements[1].color=(min(base[0]*1.6,1),min(base[1]*1.5,1),min(base[2]*1.2,1),1)
    Lk.new(nz.outputs['Fac'],cr.inputs['Fac'])
    if not bs.inputs['Base Color'].is_linked: Lk.new(cr.outputs['Color'],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=0.85
    print(TAG,'material',m.name,'base',[round(c,3) for c in base],flush=True)
