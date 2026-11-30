# ws284 runbook (Sun Nov 29, 2026, ~2:40 PM → 4:30 PM ET): CCIS door 2 and CELS door 1 for the rough interiors

Session by lgn-cemain2 (Legion WSL). Main before: ws283a (sha256 da35688f…). Stacked on ws279 (#188): the cut is ws279's `f279a.py`
(doors279.json, IDS=ccis2,cels1); renders through blender/srun.sh (#190; a copy is passed as SRUN).

1. Ask: ofj-ceinteriors' door list, level 1 doors (campus accessibility map; CELS 3: OSM footway way/1132693552 ends on the
   south face): CCIS 2 (30.17, 241.50, facing 23, sill 138.60), CELS 1 (77.35, 189.20, facing 292) and CELS 3 (78.27, 162.33,
   facing 202), sill 137.40. The plans' linings lie 0.55 m in (wall 0.4 + lining 0.15). UNVERIFIED, as in the plans: positions
   and floor levels.
2. Positions kept as listed. CCIS 2 stands on plain wall. At CELS 1 the Blender renders show the cut through the edges of
   windows: they are the wall material's shader windows (North_wall_CELS_stucco_UNVERIFIED; no window geometry within 8 m,
   probe279e), which the tiles flatten, so in the viewer the door stands in plain wall.
   CELS door 3 is out (coordinator, Nov 29): the south walk meets the building at ~133.3, 4.1 m below the plan's level 1
   (137.40; probe279f), so a door there opens onto nothing. It returns when the plan has CELS's lower level.
3. `f279a.py` (run284.sh = merge208 CHAIN, on ws283a) → ws284a (sha256 ed14e82d…; rebuilt without CELS 3, as were ws285a and
   ws286a after it).
   - CCIS 2: walls, stucco skin and the window/spandrel object; DOUT 0.49, DIN 0.55; reveals in QE_CCIS_stucco_no_shader_windows.
   - CELS 1: L0_south_box; DOUT 0.66, DIN 0.55.
   - `probe279d.py`: both CLEAR. probe279f (ground 1.5 m out): CELS 1 stands 0.2..0.3 m over the lawn, a step up; the door
     landings (a later PR) take it.
4. Renders (`cams284.sh`): eye 12 m out and close-up 5 m out per door; before on ws283a, after on ws284a.
5. Tile: `SCENE=main SKIP_PLAN=1 ONLY=t_0_1 build_web.sh` on ws284a (labels/t_0_1.json ws284a).
   - t_0_1 3,658,932 → 3,629,812 B; 305,892 → 306,008 triangles; 123 materials same colour as published. The tile also carries
     the ws252…ws274 main work inside it.
