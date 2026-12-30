# redhawk.world

`worker.js` runs at Cloudflare for `redhawk.world` and `www.redhawk.world`. It takes each file from GitHub Pages and keeps it near the visitor:

| File | How long it is kept |
|---|---|
| `models/main/tex/`, `models/main/geo/`, and `models/...?v=HASH` | A year. The name holds the hash of the content, and with `?v=` the hash is checked before the file is kept |
| Everything else | A minute, so a release is at every visitor soon |

The site at `jamditis.github.io/campus-explorer` stays as it is. A release needs nothing here: it goes to GitHub Pages, and the worker finds it there.

Each request runs the worker. The free plan of Cloudflare stops at 100,000 a day for the whole account, a few hundred first visits; the maintainer's account is on the paid plan (10 million a month).

## Deploy

Only when `worker.js` changes, from a machine of the maintainer with his token in `CLOUDFLARE_API_TOKEN`:

```sh
cd tools/edge && npx wrangler deploy
```
