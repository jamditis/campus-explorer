import bpy
for o in bpy.data.objects:
    if 'ouvre' in o.name or 'service' in o.name.lower():
        me=o.data if o.type=='MESH' else None
        print('O',o.name,o.type,'v',len(me.vertices) if me else 0,'loc',tuple(round(c,2) for c in o.matrix_world.translation),'dim',tuple(round(c,3) for c in o.dimensions),'mats',[m.name for m in me.materials] if me else None,'mods',[m.type for m in o.modifiers])
