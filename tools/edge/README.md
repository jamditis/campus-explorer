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

## The site as files of Cloudflare

`site.toml` puts the built site itself at Cloudflare, on the test address `campus-explorer-preview.<account>.workers.dev`. redhawk.world does not use it.

- **Files.** Cloudflare gives a file without starting any code, which is free. `_headers` says how long each is kept, as in the table above, and has the models packed on the way (half the size).
- **Code.** `site.js` runs for a model that is asked for with `?v=HASH`, to compare the hash before anybody keeps the file for a year, and for a file that is not there (404).
- **Limits.** Cloudflare takes files of up to 25 MiB (`site.sh` checks it) and 100,000 files; the site has about 1,500.
- **Parts of a file.** Cloudflare answers a `Range` request with the whole file. The site plays no sound or film from an address: `viewer/` loads each sound whole and decodes it.

### Publish

The `cloudflare` job of `.github/workflows/pages.yml` runs `publish.sh` on `main` after the four required checks. Its environment `cloudflare` holds the secret `CLOUDFLARE_API_TOKEN` and the variable `CLOUDFLARE_ACCOUNT_ID`, and gives them to `main` alone.

A release goes out in two steps, so that a page never asks for a file that is not there. First comes the site as it is, with the new files beside it: Cloudflare needs some seconds to reach every place, and a new page can ask a place that still has the old site. Then comes the new site, with the files beside it that the last ten releases dropped, for pages that stay open. The files of earlier releases are in the Actions cache (`past-`). If GitHub has thrown that cache away, one release goes out in one step.
