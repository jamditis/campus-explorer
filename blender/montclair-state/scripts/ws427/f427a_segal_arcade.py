"""sbx-cesouth S01: the Segal plaza arcade and its pavilion in smooth white stucco.

Joe's photo of December 1, 2026 (Segal figures in front of the curved arcade, joe-20261201-pm-segal-statues-arcade-plaza)
shows the arcade as smooth white stucco. Its material was named Plaza_cast_stone_*, so the exporter put it in the pavers
category and the viewer drew a tan block-paver texture on the arches. Both objects get one white stucco material (plaster
category), a shade below the Kasser walls; the shadow faces get a slightly darker stucco. Colours UNVERIFIED (by eye
from the photo).
"""
import bpy

TAG = "FSOUTH01"
NAMES = [
    "Plaza long arched wall ARC_ws88_JOE20261112_quartercircle_UNVER",
    "Cole Hall plaza pavilion (LiDAR footprint/top MEASURED; form UN",
]
SWAP = {
    "Plaza_cast_stone_cr": ("Segal_arcade_stucco_white_UNVERIFIED", (0.80, 0.79, 0.76)),
    "Plaza_cast_stone_shadow_cs": ("Segal_arcade_stucco_shade_UNVERIFIED", (0.66, 0.65, 0.62)),
}


def stucco(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = (*rgb, 1.0)
    bs.inputs["Roughness"].default_value = 0.85
    nt.links.new(bs.outputs[0], out.inputs[0])
    m.diffuse_color = (*rgb, 1.0)
    return m


objs = []
for n in NAMES:
    o = bpy.data.objects.get(n)
    if o is None:
        raise SystemExit(f"{TAG} missing object: {n}")
    objs.append(o)
for old in SWAP:
    if bpy.data.materials.get(old) is None:
        raise SystemExit(f"{TAG} missing material: {old}")
new = {old: stucco(nn, rgb) for old, (nn, rgb) in SWAP.items()}
swapped = 0
for o in objs:
    for s in o.material_slots:
        if s.material and s.material.name in new:
            s.material = new[s.material.name]
            swapped += 1
print(f"{TAG} arcade+pavilion: {swapped} material slots now white stucco")
