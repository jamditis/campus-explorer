# ws357: release check: open with modifiers off (ver244_lowmem), run ver215, then list strip candidates.
import os, re
exec(open('/workspace/nj-scenes/montclair-state/scripts/ws244/ver244_lowmem.py').read())
import bpy
PAT=re.compile(r'ortho|naip|aerial|/refs/|refphoto|photo_ref|lidar|dtm|dem_|3dep|hillshade|_he\.exr|/he/|\.tif', re.I)
hits=[(i.name,i.filepath,bool(i.packed_file)) for i in bpy.data.images if PAT.search(i.name) or PAT.search(i.filepath or '')]
print('VER packed',sum(1 for i in bpy.data.images if i.packed_file),'of',len(bpy.data.images))
print('VER strip_hits',hits)
print('VER image_names',sorted(i.name for i in bpy.data.images))
