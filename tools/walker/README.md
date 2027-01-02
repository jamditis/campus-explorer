# The walkers

The characters of third person: `models/walkers/hawk.glb` and `screech.glb`, each one skinned mesh with one material,
colours on its points and its clips. The viewer shows them with `viewer/avatar.js`.

| File | What it does |
|---|---|
| `rig.py` | The hawk's skeleton; brings the library's clips onto it; a clip's stride |
| `hawk.py` | The red hawk, from simple shapes and feathers |
| `screech.py` | Screech, the cyclops: shapes that flow into each other, with a skeleton and clips of their own (`stop` and `fidget` too), no download needed |
| `build.py` | Bodies, colours, normals, shade in the folds, clips: one raw file for each character |
| `../web-export/walker_pack.mjs` | The raw files as the `.glb` that the viewer loads |

```sh
blender --background --python tools/walker/build.py -- ASSETS /tmp/walkers     # ASSETS: the download of CREDITS.md
node tools/web-export/walker_pack.mjs /tmp/walkers models/walkers
```

All loops begin with the left foot farthest ahead, so that they mix in step. A loop's stride is measured from how fast the foot
that carries runs back under the body; the viewer runs the loops by it, so a change of a clip needs no number changed by hand.
A new character: its body as a list of faces with weights on the bones of `rig.py`, an entry in `bodies` of `build.py`, its id in
`viewer/avatar-math.js` and a button in `index.html`. Screech is not in `bodies`: `main` writes them from `screech.py`. What only they do while
the page runs (eye, lid, mouth, when they wobble or fidget) is in `viewer/screech.js`.
