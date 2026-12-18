# ws415 f415a (CHAIN): Replace WS414_west_court_terrain_smooth with normalized weighted blur
# WS415_west_court_terrain_smooth on Terrain_LiDAR_DTM_1m.
# Fixes 8 single-vertex raycast misses on the 1m grid (where Hit Position Z = 0.0 bled into
# 1.5m-deep craters in ws414c, dragging Footpaths_OSM down with them).
# Computes blur(is_hit * hit_z) / max(blur(is_hit), 1e-4) over 25 iterations on a uniform 1m grid,
# guaranteeing a strict convex combination of valid terrain hits with zero 0.0 bleed (grade UNVERIFIED).
import bpy

to = bpy.data.objects['Terrain_LiDAR_DTM_1m']
for old_ng in ('WS415_west_court_terrain_smooth_GN',):
    ng0 = bpy.data.node_groups.get(old_ng)
    if ng0:
        bpy.data.node_groups.remove(ng0)

ng = bpy.data.node_groups.new('WS415_west_court_terrain_smooth_GN', 'GeometryNodeTree')
ng.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
nodes = ng.nodes
links = ng.links

gin = nodes.new('NodeGroupInput')
gout = nodes.new('NodeGroupOutput')

# --- Branch A: Uniform 1m Grid over West Court (x 45..93, y 101..141), raycast down onto Terrain ---
grid = nodes.new('GeometryNodeMeshGrid')
grid.inputs['Size X'].default_value = 48.0
grid.inputs['Size Y'].default_value = 40.0
grid.inputs['Vertices X'].default_value = 49
grid.inputs['Vertices Y'].default_value = 41

xform = nodes.new('GeometryNodeTransform')
xform.inputs['Translation'].default_value = (69.0, 121.0, 0.0)
links.new(grid.outputs['Mesh'], xform.inputs['Geometry'])

posG = nodes.new('GeometryNodeInputPosition')
sepG = nodes.new('ShaderNodeSeparateXYZ')
links.new(posG.outputs['Position'], sepG.inputs['Vector'])

combRay = nodes.new('ShaderNodeCombineXYZ')
links.new(sepG.outputs['X'], combRay.inputs['X'])
links.new(sepG.outputs['Y'], combRay.inputs['Y'])
combRay.inputs['Z'].default_value = 300.0

ray = nodes.new('GeometryNodeRaycast')
ray.data_type = 'FLOAT'
ray.inputs['Ray Direction'].default_value = (0.0, 0.0, -1.0)
ray.inputs['Ray Length'].default_value = 500.0
links.new(gin.outputs['Geometry'], ray.inputs['Target Geometry'])
links.new(combRay.outputs['Vector'], ray.inputs['Source Position'])

sepHit = nodes.new('ShaderNodeSeparateXYZ')
links.new(ray.outputs['Hit Position'], sepHit.inputs['Vector'])

# Normalized weighted blur: w = float(Is Hit), wz = w * Hit.Z
mulWZ = nodes.new('ShaderNodeMath')
mulWZ.operation = 'MULTIPLY'
links.new(ray.outputs['Is Hit'], mulWZ.inputs[0])
links.new(sepHit.outputs['Z'], mulWZ.inputs[1])

storeW = nodes.new('GeometryNodeStoreNamedAttribute')
storeW.data_type = 'FLOAT'
storeW.domain = 'POINT'
storeW.inputs['Name'].default_value = 'ws415_w'
links.new(xform.outputs['Geometry'], storeW.inputs['Geometry'])
links.new(ray.outputs['Is Hit'], storeW.inputs['Value'])

storeWZ = nodes.new('GeometryNodeStoreNamedAttribute')
storeWZ.data_type = 'FLOAT'
storeWZ.domain = 'POINT'
storeWZ.inputs['Name'].default_value = 'ws415_wz'
links.new(storeW.outputs['Geometry'], storeWZ.inputs['Geometry'])
links.new(mulWZ.outputs['Value'], storeWZ.inputs['Value'])

readW = nodes.new('GeometryNodeInputNamedAttribute')
readW.data_type = 'FLOAT'
readW.inputs['Name'].default_value = 'ws415_w'

readWZ = nodes.new('GeometryNodeInputNamedAttribute')
readWZ.data_type = 'FLOAT'
readWZ.inputs['Name'].default_value = 'ws415_wz'

blurW = nodes.new('GeometryNodeBlurAttribute')
blurW.data_type = 'FLOAT'
blurW.inputs['Iterations'].default_value = 25
blurW.inputs['Weight'].default_value = 1.0
links.new(readW.outputs['Attribute'], blurW.inputs['Value'])

blurWZ = nodes.new('GeometryNodeBlurAttribute')
blurWZ.data_type = 'FLOAT'
blurWZ.inputs['Iterations'].default_value = 25
blurWZ.inputs['Weight'].default_value = 1.0
links.new(readWZ.outputs['Attribute'], blurWZ.inputs['Value'])

safeW = nodes.new('ShaderNodeMath')
safeW.operation = 'MAXIMUM'
links.new(blurW.outputs['Value'], safeW.inputs[0])
safeW.inputs[1].default_value = 1e-4

divZ = nodes.new('ShaderNodeMath')
divZ.operation = 'DIVIDE'
links.new(blurWZ.outputs['Value'], divZ.inputs[0])
links.new(safeW.outputs['Value'], divZ.inputs[1])

storeSmooth = nodes.new('GeometryNodeStoreNamedAttribute')
storeSmooth.data_type = 'FLOAT'
storeSmooth.domain = 'POINT'
storeSmooth.inputs['Name'].default_value = 'ws415_sz'
links.new(storeWZ.outputs['Geometry'], storeSmooth.inputs['Geometry'])
links.new(divZ.outputs['Value'], storeSmooth.inputs['Value'])

# --- Branch B: Sample smooth Z from 1m Grid back onto Terrain_LiDAR_DTM_1m at (X, Y, 0) ---
posB = nodes.new('GeometryNodeInputPosition')
sepB = nodes.new('ShaderNodeSeparateXYZ')
links.new(posB.outputs['Position'], sepB.inputs['Vector'])

combQuery = nodes.new('ShaderNodeCombineXYZ')
links.new(sepB.outputs['X'], combQuery.inputs['X'])
links.new(sepB.outputs['Y'], combQuery.inputs['Y'])
combQuery.inputs['Z'].default_value = 0.0

readSmooth = nodes.new('GeometryNodeInputNamedAttribute')
readSmooth.data_type = 'FLOAT'
readSmooth.inputs['Name'].default_value = 'ws415_sz'

samp = nodes.new('GeometryNodeSampleNearestSurface')
samp.data_type = 'FLOAT'
links.new(storeSmooth.outputs['Geometry'], samp.inputs['Mesh'])
links.new(readSmooth.outputs['Attribute'], samp.inputs['Value'])
links.new(combQuery.outputs['Vector'], samp.inputs['Sample Position'])

def ramp_1d(src_out, lo, hi, f=4.0):
    mr1 = nodes.new('ShaderNodeMapRange')
    mr1.interpolation_type = 'SMOOTHSTEP'
    mr1.clamp = True
    mr1.inputs['From Min'].default_value = lo
    mr1.inputs['From Max'].default_value = lo + f
    links.new(src_out, mr1.inputs['Value'])
    mr2 = nodes.new('ShaderNodeMapRange')
    mr2.interpolation_type = 'SMOOTHSTEP'
    mr2.clamp = True
    mr2.inputs['From Min'].default_value = hi - f
    mr2.inputs['From Max'].default_value = hi
    mr2.inputs['To Min'].default_value = 1.0
    mr2.inputs['To Max'].default_value = 0.0
    links.new(src_out, mr2.inputs['Value'])
    mul = nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    links.new(mr1.outputs['Result'], mul.inputs[0])
    links.new(mr2.outputs['Result'], mul.inputs[1])
    return mul.outputs['Value']

mx = ramp_1d(sepB.outputs['X'], 50.0, 88.0, 4.0)
my = ramp_1d(sepB.outputs['Y'], 106.0, 136.0, 4.0)
mask = nodes.new('ShaderNodeMath')
mask.operation = 'MULTIPLY'
links.new(mx, mask.inputs[0])
links.new(my, mask.inputs[1])

mixz = nodes.new('ShaderNodeMix')
mixz.data_type = 'FLOAT'
links.new(mask.outputs['Value'], mixz.inputs['Factor'])
links.new(sepB.outputs['Z'], mixz.inputs['A'])
links.new(samp.outputs['Value'], mixz.inputs['B'])

combOut = nodes.new('ShaderNodeCombineXYZ')
links.new(sepB.outputs['X'], combOut.inputs['X'])
links.new(sepB.outputs['Y'], combOut.inputs['Y'])
links.new(mixz.outputs['Result'], combOut.inputs['Z'])

setp = nodes.new('GeometryNodeSetPosition')
links.new(gin.outputs['Geometry'], setp.inputs['Geometry'])
links.new(combOut.outputs['Vector'], setp.inputs['Position'])

sm = nodes.new('GeometryNodeSetShadeSmooth')
sm.inputs['Shade Smooth'].default_value = True
links.new(setp.outputs['Geometry'], sm.inputs['Geometry'])
links.new(sm.outputs['Geometry'], gout.inputs['Geometry'])

mod = to.modifiers.get('WS414_west_court_terrain_smooth')
if mod is None:
    mod = to.modifiers.new('WS414_west_court_terrain_smooth', 'NODES')
old_ng = mod.node_group
mod.node_group = ng
if old_ng and old_ng.users == 0:
    bpy.data.node_groups.remove(old_ng)
to['mx_note_ws415a'] = 'ws415: replaced WS414_west_court_terrain_smooth with normalized weighted-blur GN modifier WS415_west_court_terrain_smooth (blur(is_hit*z)/blur(is_hit), 25 iters on 1m grid, 4m feather in x 50..88, y 106..136) eliminating 0.0 raycast-miss crater bleed (grade UNVERIFIED)'
print("F415A done: replaced WS414_west_court_terrain_smooth with normalized WS415_west_court_terrain_smooth", flush=True)
