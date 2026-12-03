# ws299c: the sawtooth seen in the ws298/ws299 obliques along the S part of the Kasser lower plaza is not the deck outline (f299a straightened
# that and the render did not change) and not COLE_plaza_edge_bs. Test: is the berm lawn (terrain, evaluated) poking through the sloped deck
# on a 1 m grid? Run the f297b clamp + poke report over the whole S half of COLE_plaza_deck_bs (x -201..-164, y -100.5..-70). Saves ws299c.
src=open('/workspace/nj-scenes/montclair-state/scripts/ws297/f297b.py').read().replace('ws297b.blend','ws299c.blend').replace('F297B','F299C').replace('BOX=(-199,-175,-71.5,-60.6)','BOX=(-201,-164,-100.5,-70)')
assert 'BOX=(-201,-164,-100.5,-70)' in src
src=src.replace("if n: print('F297B POKE'","if n: print('F297B POKE'").replace("print('F299C POKE',ob.name,n,'of',tot)","print('F299C POKE',ob.name,n,'of',tot,[m.name for m in ob.modifiers][:8])")
exec(compile(src,'f297b','exec'))
