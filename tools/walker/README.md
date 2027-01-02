# The walkers

The characters of third person: `models/walkers/hawk.glb`, `hawkette.glb` and `screech.glb`, each one skinned mesh with one material,
colours on its points and its clips. The viewer shows them with `viewer/avatar.js`.

| File | What it does |
|---|---|
| `rig.py` | The hawks' skeleton; brings the library's clips onto it; a clip's stride |
| `hawk.py` | Hawk, a dark red-tailed hawk, from simple shapes and feathers |
| `hawkette.py` | Hawkette, a pale one: her own feathers, wings and tail, with Hawk's shapes, head and legs |
| `screech.py` | Screech, the cyclops: shapes that flow into each other, with a skeleton and clips of their own (`stop` and `fidget` too), no download needed |
| `glide.py` | The hawks on open wings: `glide`, `beat` and `flare`. `FEATHERS` of `rig.py` are the bones that only these clips move |
| `build.py` | Bodies, colours, normals, shade in the folds, clips: one raw file for each character |
| `../web-export/walker_pack.mjs` | The raw files as the `.glb` that the viewer loads |
| `portraits.mjs`, `portraits.html` | The round pictures of the menu (`viewer/walker-*.webp`), all under the same lens and light: one row for each character |

```sh
blender --background --python tools/walker/build.py -- ASSETS /tmp/walkers     # ASSETS: the download of CREDITS.md
node tools/web-export/walker_pack.mjs /tmp/walkers models/walkers
```

The pack prints a version for each file. Put it in `FILES` of `viewer/avatar-math.js`: the viewer asks for the file under it, so that the service worker never gives an older one.

All loops begin with the left foot farthest ahead, so that they mix in step. A loop's stride is measured from how fast the foot
that carries runs back under the body; the viewer runs the loops by it, so a change of a clip needs no number changed by hand.
A new character: its body as a list of faces with weights on the bones of `rig.py`, an entry in `bodies` of `build.py`, its id in
`viewer/avatar-math.js`, a row in `portraits.mjs` and a button in `index.html`. Screech is not in `bodies`: `main` writes them from `screech.py`. What only they do while
the page runs (eye, lid, mouth, when they wobble or fidget) is in `viewer/screech.js`.
