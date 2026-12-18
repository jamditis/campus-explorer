# ws414 f414c (CHAIN):
# 1. Smooth corrugated Terrain_LiDAR_DTM_1m fan washboard ridges in the Speech/Memorial West Court
#    (x 50..88, y 106..136) via Geometry Nodes modifier WS414_west_court_terrain_smooth.
#    Samples Terrain Z onto a clean uniform 1 m Grid (48x40 m centered at (69, 121)), runs Blur Attribute
#    (25 iterations on uniform 1 m grid), and samples the smooth Z field back onto Terrain_LiDAR_DTM_1m
#    inside a 4 m smoothstep-feathered box. Preserves all materials/UVs/topology while eliminating fan ridges.
# 2. Remove remaining 51 floating undraped polygons (z > 136.5) from 'Footpath control + expansion joints (3h)'
#    in the West Court (x 50..90, y 105..140), where OZ_walk_joints_auto_GN_UNVERIFIED already draws draped joints.
import bpy, bmesh

to = bpy.data.objects['Terrain_LiDAR_DTM_1m']
for old_name in ('WS414_west_court_smooth', 'WS414_west_court_terrain_smooth'):
    m = to.modifiers.get(old_name)
    if m: to.modifiers.remove(m)
for old_ng in ('WS414_west_court_smooth_GN', 'WS414_west_court_terrain_smooth_GN'):
    ng0 = bpy.data.node_groups.get(old_ng)
    if ng0: bpy.data.node_groups.remove(ng0)

ng = bpy.data.node_groups.new('WS414_west_court_terrain_smooth_GN', 'GeometryNodeTree')
ng.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
nodes = ng.nodes; links = ng.links

gin = nodes.new('NodeGroupInput')
gout = nodes.new('NodeGroupOutput')

# --- Branch A: Create uniform 1m Grid over West Court (x 45..93, y 101..141), raycast down to sample Terrain Z ---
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

# Store hit Z on grid, blur 25 iterations on uniform 1 m grid
storeRaw = nodes.new('GeometryNodeStoreNamedAttribute')
storeRaw.data_type = 'FLOAT'; storeRaw.domain = 'POINT'
storeRaw.inputs['Name'].default_value = 'ws414_gz'
links.new(xform.outputs['Geometry'], storeRaw.inputs['Geometry'])
links.new(sepHit.outputs['Z'], storeRaw.inputs['Value'])

readRaw = nodes.new('GeometryNodeInputNamedAttribute')
readRaw.data_type = 'FLOAT'; readRaw.inputs['Name'].default_value = 'ws414_gz'

blur = nodes.new('GeometryNodeBlurAttribute')
blur.data_type = 'FLOAT'
blur.inputs['Iterations'].default_value = 25
blur.inputs['Weight'].default_value = 1.0
links.new(readRaw.outputs['Attribute'], blur.inputs['Value'])

storeSmooth = nodes.new('GeometryNodeStoreNamedAttribute')
storeSmooth.data_type = 'FLOAT'; storeSmooth.domain = 'POINT'
storeSmooth.inputs['Name'].default_value = 'ws414_sz'
links.new(storeRaw.outputs['Geometry'], storeSmooth.inputs['Geometry'])
links.new(blur.outputs['Value'], storeSmooth.inputs['Value'])

# --- Branch B: Sample smooth Z from 1m Grid back onto Terrain_LiDAR_DTM_1m at (X, Y, 0) ---
posB = nodes.new('GeometryNodeInputPosition')
sepB = nodes.new('ShaderNodeSeparateXYZ')
links.new(posB.outputs['Position'], sepB.inputs['Vector'])

combQuery = nodes.new('ShaderNodeCombineXYZ')
links.new(sepB.outputs['X'], combQuery.inputs['X'])
links.new(sepB.outputs['Y'], combQuery.inputs['Y'])
combQuery.inputs['Z'].default_value = 0.0

readSmooth = nodes.new('GeometryNodeInputNamedAttribute')
readSmooth.data_type = 'FLOAT'; readSmooth.inputs['Name'].default_value = 'ws414_sz'

samp = nodes.new('GeometryNodeSampleNearestSurface')
samp.data_type = 'FLOAT'
links.new(storeSmooth.outputs['Geometry'], samp.inputs['Mesh'])
links.new(readSmooth.outputs['Attribute'], samp.inputs['Value'])
links.new(combQuery.outputs['Vector'], samp.inputs['Sample Position'])

def ramp_1d(src_out, lo, hi, f=4.0):
    mr1 = nodes.new('ShaderNodeMapRange')
    mr1.interpolation_type = 'SMOOTHSTEP'; mr1.clamp = True
    mr1.inputs['From Min'].default_value = lo; mr1.inputs['From Max'].default_value = lo + f
    links.new(src_out, mr1.inputs['Value'])
    mr2 = nodes.new('ShaderNodeMapRange')
    mr2.interpolation_type = 'SMOOTHSTEP'; mr2.clamp = True
    mr2.inputs['From Min'].default_value = hi - f; mr2.inputs['From Max'].default_value = hi
    mr2.inputs['To Min'].default_value = 1.0; mr2.inputs['To Max'].default_value = 0.0
    links.new(src_out, mr2.inputs['Value'])
    mul = nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    links.new(mr1.outputs['Result'], mul.inputs[0]); links.new(mr2.outputs['Result'], mul.inputs[1])
    return mul.outputs['Value']

mx = ramp_1d(sepB.outputs['X'], 50.0, 88.0, 4.0)
my = ramp_1d(sepB.outputs['Y'], 106.0, 136.0, 4.0)
mask = nodes.new('ShaderNodeMath'); mask.operation = 'MULTIPLY'
links.new(mx, mask.inputs[0]); links.new(my, mask.inputs[1])

mixz = nodes.new('ShaderNodeMix'); mixz.data_type = 'FLOAT'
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

mod = to.modifiers.new('WS414_west_court_terrain_smooth', 'NODES')
mod.node_group = ng
to['mx_note_ws414c'] = 'ws414: added WS414_west_court_terrain_smooth GN modifier (uniform 1m grid raycast + Blur Z 25 iters, 4m feather in x 50..88, y 106..136) to remove corrugated fan washboard ridges in Speech/Memorial West Court (grade UNVERIFIED)'

# --- 2. Remove remaining floating Footpath control joints in West Court ---
fc = bpy.data.objects['Footpath control + expansion joints (3h)']
fme = fc.data; fmw = fc.matrix_world
assert fme.users == 1
bm = bmesh.new()
bm.from_mesh(fme)
to_del = []
for f in bm.faces:
    c = fmw @ f.calc_center_median()
    if 50.0 <= c.x <= 90.0 and 105.0 <= c.y <= 140.0 and c.z > 136.5:
        to_del.append(f)
n_del = len(to_del)
if to_del:
    bmesh.ops.delete(bm, geom=to_del, context='FACES')
bm.to_mesh(fme); bm.free(); fme.update()
fc['mx_note_ws414c'] = 'ws414: removed %d remaining floating footpath joint faces (z>136.5) in Speech/Memorial West Court' % n_del
print("F414C done: added WS414_west_court_terrain_smooth GN modifier, removed %d floating footpath joint faces" % n_del, flush=True)
assert n_del >= 20, n_del
