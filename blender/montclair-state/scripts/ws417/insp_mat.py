import bpy
import numpy as np

ob = bpy.data.objects["Schmitt Hall roof (LiDAR)"]
me = ob.data
print("Materials:", [m.name for m in me.materials])
print("Attributes:", [(a.name, a.domain, a.data_type) for a in me.attributes])
rc = me.attributes.get("roofc")
if rc:
    # sample red sloped faces (z between 149.3 and 151.0)
    vals = []
    for p in me.polygons:
        if p.material_index != 0: continue
        zs = [me.vertices[v].co.z for v in p.vertices]
        if min(zs) > 149.2 and max(zs) < 151.1:
            for v in p.vertices:
                c = rc.data[v].color
                if c[0] - c[2] > 0.1:
                    vals.append((c[0], c[1], c[2], c[3]))
    arr = np.array(vals)
    print(f"Red sloped roofc ({len(arr)} samples): median={np.median(arr, axis=0).round(4)}, p10={np.percentile(arr,10,axis=0).round(4)}, p90={np.percentile(arr,90,axis=0).round(4)}")

# Check how Roof_tile_or_membrane uses roofc / normal / attributes
mat = bpy.data.materials.get("Roof_tile_or_membrane")
if mat and mat.use_nodes:
    print("\nRoof_tile_or_membrane attribute/input nodes:")
    for n in mat.node_tree.nodes:
        if n.type in ('ATTRIBUTE', 'VERTEX_COLOR', 'NEW_GEOMETRY', 'TEX_IMAGE'):
            print(f"  {n.type}: name={n.name} attr={getattr(n, 'attribute_name', '')} img={getattr(n, 'image', None)}")

# Check OG_Schmitt_roof_membrane_deck & coping materials and transforms
for nm in ["OG_Schmitt_roof_membrane_deck", "OG_Schmitt_mansard_coping_cap"]:
    o = bpy.data.objects.get(nm)
    if o:
        print(f"\n{nm}: loc={tuple(round(x,4) for x in o.location)} rot={tuple(round(x,4) for x in o.rotation_euler)} scale={tuple(round(x,4) for x in o.scale)}")
        print("  attrs:", [(a.name, a.domain, a.data_type) for a in o.data.attributes])
