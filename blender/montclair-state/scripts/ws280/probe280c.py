# ws280 probe280c (no save): node trees of the materials named in MATS (comma list): every node, its inputs' values and links.
import bpy, os
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
for name in os.environ['MATS'].split(','):
    m = bpy.data.materials.get(name)
    if not m: print('P280C missing', name); continue
    for n in m.node_tree.nodes:
        ins = []
        for i in n.inputs:
            if i.is_linked: ins.append(f"{i.name}<-{i.links[0].from_node.name}")
            elif hasattr(i, 'default_value'):
                v = i.default_value
                try: v = [round(x, 3) for x in v]
                except TypeError: v = round(v, 3) if isinstance(v, float) else v
                ins.append(f"{i.name}={v}")
        extra = [round(x, 4) for x in n.outputs[0].default_value] if n.type == 'RGB' else ''
        print('P280C', name, n.type, n.name, extra, ins[:8], flush=True)
