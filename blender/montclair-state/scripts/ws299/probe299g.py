import bpy
SRC='/workspace/nj-scenes/montclair-state/montclair_state_ws299c.blend'
with bpy.data.libraries.load(SRC, link=False) as (fr,to): to.objects=['WS40_Cole_deck_cut_fascia_concrete_UNVERIFIED']
C=to.objects[0]; m=C.matrix_world; me=C.data
print('C',len(me.vertices),len(me.polygons),'mods',[x.type for x in C.modifiers],[x.name for x in me.materials])
fs=[p for p in me.polygons if (lambda c:c.x<-194.0 and -83<c.y<-72.6)(m@p.center)]
print('CF',len(fs))
for p in fs[:40]: print('F',[tuple(round(c,2) for c in (m@me.vertices[i].co)) for i in p.vertices])
