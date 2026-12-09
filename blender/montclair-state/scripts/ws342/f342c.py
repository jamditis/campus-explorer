# ws342 f342c (Codex P2 on PR #392): the web exporter's sock_col() follows the first linked input of a HUE_SAT node, so f342a's
# Hue/Value-driven node made the exported plants grey. Rebuild the variation as Mix(Fac=plant_rand, A=darker/cooler HueSat(ramp),
# B=lighter/warmer HueSat(ramp)) with constant Hue/Value: renders the same per-plant spread, exports as the ramp's green.
import bpy
TAG='F342C'
for nm in ('WS339_Court_low_plants_dark_green_UNVERIFIED','WS340_Court_low_plants_olive_UNVERIFIED'):
    m=bpy.data.materials[nm]; N=m.node_tree.nodes; L=m.node_tree.links
    bs=[n for n in N if n.type=='BSDF_PRINCIPLED'][0]
    hs=N['F342A_hsv']; src=hs.inputs['Color'].links[0].from_socket
    for k in ('F342A_hsv','F342A_hue','F342A_val'): N.remove(N[k])
    at=N['F342A_attr']
    def hsn(name,h,v):
        n=N.new('ShaderNodeHueSaturation'); n.name=name; n.inputs['Hue'].default_value=h; n.inputs['Value'].default_value=v; L.new(src,n.inputs['Color']); return n
    a=hsn('F342C_dark',0.475,0.7); b=hsn('F342C_light',0.535,1.45)
    mx=N.new('ShaderNodeMix'); mx.name='F342C_mix'; mx.data_type='RGBA'
    ins=[i for i in mx.inputs if i.enabled]
    L.new(at.outputs['Fac'],ins[0]); L.new(a.outputs['Color'],ins[1]); L.new(b.outputs['Color'],ins[2])
    L.new([o for o in mx.outputs if o.enabled][0],bs.inputs['Base Color'])
    print(TAG,'material',nm,'rebuilt from',src.node.name,flush=True)
