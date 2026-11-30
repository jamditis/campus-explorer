# ws292 probe (read only): every material whose Principled Alpha is linked to anything but an image texture, with its
# blend method and the meshes that use it (#242's class: the export draws such a material opaque). Kept with ws292 as
# the session's record of that inventory (coordinator, Nov 30, on the review's request to move it out); the class is its
# own issue.
import bpy
def src(sock, seen=0):
    if not sock.is_linked or seen > 6: return []
    n = sock.links[0].from_node; out = [n.type]
    for i in n.inputs: out += src(i, seen + 1)
    return out
users = {}
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    for s in o.material_slots:
        if s.material: users.setdefault(s.material.name, []).append(o.name)
for m in bpy.data.materials:
    if not (m.use_nodes and m.node_tree): continue
    for n in m.node_tree.nodes:
        if n.type != 'BSDF_PRINCIPLED': continue
        a = n.inputs['Alpha']
        if not a.is_linked: continue
        kinds = src(a)
        if 'TEX_IMAGE' in kinds: continue
        u = users.get(m.name, [])
        print('P292B', repr(m.name), getattr(m, 'blend_method', ''), sorted(set(kinds))[:6], len(u), u[:4], flush=True)
