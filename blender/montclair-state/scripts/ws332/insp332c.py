import bpy, math, re
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy.app.handlers import persistent
@persistent
def _off(*a):
    for o in bpy.data.objects:
        for m in o.modifiers: m.show_viewport=False
bpy.app.handlers.load_post.append(_off)
bpy.ops.wm.open_mainfile(filepath='/workspace/nj-scenes/montclair-state/montclair_state.blend')
dg=bpy.context.evaluated_depsgraph_get()
NAMES=['T_LondonPlane_L1_0619','T_LondonPlane_L1_0632','T_LondonPlane_L1_0635','T_PinOak_L1_0028','T_RedMaple_L1_0023','T_RedMaple_L1_0166','T_RedMaple_L1_0435','T_RedMaple_L1_0513','T_RedMaple_L1_0534','T_RedMaple_L1_0611','T_RedMaple_L1_0614','T_RedMaple_L1_0617','T_RedMaple_L1_0625','T_RedMaple_L1_0629','T_SugarMaple_L1_0440','T_SugarMaple_L1_0493','T_SugarMaple_L1_0621','WS143_forecourt_tree_small_ornamental_LiDAR2023_h4m_UNVERIFIEDs','TL_tree_131_UNVERIFIED']
SKIP=re.compile(r'Tree|^T_|TL_tree|grass|Lawn|terrain|ground|Ground|patch|Footpath|footway|Road|skirt|bed|mulch|Mulch|Lamp|apron|fan|band_|DTM|underlay|backing|walk|Walk|plaza|paving|lot|Lot',re.I)
objs=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and o.data.vertices and not SKIP.search(o.name)]
bbs={o.name:[o.matrix_world@Vector(c) for c in o.bound_box] for o in objs}
cache={}
def bvh(o):
    if o.name not in cache:
        me=o.data; M=o.matrix_world
        cache[o.name]=BVHTree.FromPolygons([M@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons])
    return cache[o.name]
for n in [x for x in NAMES if x in bpy.data.objects]:
    t=bpy.data.objects[n]; loc=t.matrix_world.translation; tb=[t.matrix_world@Vector(c) for c in t.bound_box]
    base=min(p.z for p in tb); top=max(p.z for p in tb); cr=max(max(p.x for p in tb)-min(p.x for p in tb),max(p.y for p in tb)-min(p.y for p in tb))/2
    near=[o for o in objs if min(p.x for p in bbs[o.name])-cr<=loc.x<=max(p.x for p in bbs[o.name])+cr and min(p.y for p in bbs[o.name])-cr<=loc.y<=max(p.y for p in bbs[o.name])+cr and max(p.z for p in bbs[o.name])>base+1]
    best=(99,None); up=None
    for h in (1.5,4.0,7.0):
        if base+h>top: continue
        o0=Vector((loc.x,loc.y,base+h))
        for k in range(36):
            a=k*math.pi/18; d=Vector((math.cos(a),math.sin(a),0))
            for o in near:
                r=bvh(o).ray_cast(o0,d,cr)
                if r[0] and r[3]<best[0]: best=(r[3],o.name,h,k*10)
    o0=Vector((loc.x,loc.y,base+0.3))
    for o in near:
        r=bvh(o).ray_cast(o0,Vector((0,0,1)),top-base)
        if r[0] and (up is None or r[3]<up[0]): up=(r[3],o.name)
    print('RES %-28s loc(%.1f,%.1f) base %.1f h %.1f crownR %.1f | wall %.2f m %s | up %s'%(n,loc.x,loc.y,base,top-base,cr,best[0],best[1:],up),flush=True)
