"""Exports named objects of a campus model as the source of lines.mjs: thin long parts with the exact
points that the compression of a tile rounded away.
    blender --background MODEL.blend --python line_source.py -- OUT.glb NAME [NAME ...]
"""

import sys

import bpy

out, *names = sys.argv[sys.argv.index("--") + 1 :]
missing = [n for n in names if n not in bpy.data.objects]
if missing or not names:
    sys.exit(f"line_source: no object {missing or '(none named)'}")
scene = bpy.data.scenes.new("lines")
for name in names:
    scene.collection.objects.link(bpy.data.objects[name])
bpy.context.window.scene = scene
bpy.ops.export_scene.gltf(
    filepath=out,
    export_format="GLB",
    use_active_scene=True,
    export_apply=True,
    export_yup=True,
    export_texcoords=False,
    export_tangents=False,
    export_image_format="NONE",
    export_cameras=False,
    export_lights=False,
    export_animations=False,
)
print(f"line_source: {len(names)} objects in {out}")
