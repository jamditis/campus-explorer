# redhawk.world

`worker.js` runs at Cloudflare for `redhawk.world` and `www.redhawk.world`. It takes each file from GitHub Pages and keeps it near the visitor:

| File | How long it is kept |
|---|---|
| `models/main/tex/`, `models/main/geo/`, and `models/...?v=HASH` | A year. The name holds the hash of the content, and with `?v=` the hash is checked before the file is kept |
| Everything else | A minute, so a release is at every visitor soon |

The site at `jamditis.github.io/campus-explorer` stays as it is. A release needs nothing here: it goes to GitHub Pages, and the worker finds it there.

## Deploy

Only when `worker.js` changes, from a machine of the maintainer with his token in `CLOUDFLARE_API_TOKEN`:

```sh
cd tools/edge && npx wrangler deploy
```
