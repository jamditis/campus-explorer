# ws292 probe (read only): Calcia Hall's walls, copings and roof pieces (#246); the Cole Hall beds (#245); the
# QY wear decal material (#242)
import bpy
from mathutils import Vector
OB = bpy.data.objects
def box(o):
    ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [round(min(v[i] for v in ws), 2) for i in range(3)] + [round(max(v[i] for v in ws), 2) for i in range(3)]
def meets(b, x0, x1, y0, y1):
    return not (b[3] < x0 or b[0] > x1 or b[4] < y0 or b[1] > y1)
print('P292 objects in Calcia box (x -105..-75, y 120..170):')
for o in OB:
    if o.type != 'MESH': continue
    b = box(o)
    if meets(b, -105, -75, 120, 170) and b[5] > 145:
        mats = sorted({s.material.name for s in o.material_slots if s.material})[:4]
        print('P292', repr(o.name), b, len(o.data.polygons), [m.type for m in o.modifiers][:3], mats)
for n in ('Calcia Hall walls', 'Calcia_coping.001', 'Calcia Hall roof (LiDAR)', 'Roof_coping'):
    o = OB.get(n)
    if not o: print('P292 missing', n); continue
    me = o.data; mw = o.matrix_world
    zs = sorted({round((mw @ v.co).z, 2) for v in me.vertices if -105 < (mw @ v.co).x < -75 and 120 < (mw @ v.co).y < 170})
    print('P292 z-levels', n, zs[:12], '...', zs[-8:], 'n', len(zs))
print('P292 Cole bed objects:')
for o in OB:
    if o.type == 'MESH' and ('COLE' in o.name.upper() and ('BED' in o.name.upper() or 'MULCH' in o.name.upper())):
        print('P292', repr(o.name), box(o), len(o.data.polygons), [m.type for m in o.modifiers][:3])
m = bpy.data.materials.get('QY_walk_junction_wear_UNVERIFIED')
if m and m.node_tree:
    for nd in m.node_tree.nodes:
        print('P292 QYnode', nd.type, nd.name, [(i.name, i.is_linked) for i in nd.inputs if i.name in ('Alpha', 'Fac', 'Base Color')])
    for l in m.node_tree.links:
        print('P292 QYlink', l.from_node.name, l.from_socket.name, '->', l.to_node.name, l.to_socket.name)
    print('P292 QYblend', getattr(m, 'blend_method', None), getattr(m, 'surface_render_method', None))
