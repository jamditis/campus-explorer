# ws350 f350c: the island's N half (WS113 fan fill, x -238.8..-228.6, y -249.05..-246.3) used Ground_ortho_grass, whose 2020 ortho
# pixels carry the white pine's crown/shadow, so from the SE the island N edge read as a dark band next to the COLE lawn
# around it (probe350g). Base faces in that box -> the COLE_lawn_post2020_bs slot already on the object. UNVERIFIED (ground under the pine
# might be needles/mulch; no photo).
import bpy, numpy as np
o=next(o for o in bpy.data.objects if o.name.startswith('WS113_terrain_fan_fill'))
names=[s.material.name if s.material else None for s in o.material_slots]; k=names.index('COLE_lawn_post2020_bs')
mw=o.matrix_world; n=0; was={}
for p in o.data.polygons:
    c=mw@p.center
    if -238.8<c.x<-228.6 and -249.05<c.y<-246.3 and p.material_index!=k:
        was[names[p.material_index]]=was.get(names[p.material_index],0)+1; p.material_index=k; n+=1
o.data.update()
print('F350C faces to COLE lawn',n,'from',was,flush=True)
