import bpy
SRC='/workspace/nj-scenes/montclair-state/montclair_state_ws299b.blend'
with bpy.data.libraries.load(SRC, link=False) as (fr,to): to.objects=['COLE_plaza_edge_bs']
C=to.objects[0]; m=C.matrix_world; me=C.data
print('C',len(me.vertices),len(me.polygons),'mods',[x.type for x in C.modifiers],'loose parts?')
fs=[p for p in me.polygons if (lambda c:c.x<-193.9 and -83<c.y<-71)(m@p.center)]
print('CF',len(fs))
vs=sorted({tuple(round(c,2) for c in (m@me.vertices[i].co)) for p in fs for i in p.vertices},key=lambda t:(-t[1],t[0],t[2]))
print('CV',vs)
