# redhawk.world

The built site (`tools/web-export/site.sh`) is at Cloudflare as Workers static assets.

| File | How long it is kept |
|---|---|
| `models/main/tex/`, `models/main/geo/`, and `models/bloomfield/`, `models/kit/` with `?v=HASH` | A year. The name holds the hash of the content, and with `?v=` the hash is checked first |
| The crest and the stills of the loading screen (`viewer/crest.svg`, `viewer/poster-*`, `viewer/place-*`) | A day |
| Everything else | A minute, so a release is at every visitor soon |

- **Files.** Cloudflare gives a file without starting any code, which is free. `_headers` says how long each is kept and has the models packed on the way (half the size).
- **Code.** `worker.js` runs for a model that is asked for with `?v=HASH`, to compare the hash before anybody keeps the file for a year, and for a file that is not there (404).
- **Limits.** Cloudflare takes files of up to 25 MiB (`site.sh` checks it) and 100,000 files; the site has about 2,450.
- **Parts of a file.** Cloudflare answers a `Range` request with the whole file. The site plays no sound or film from an address: `viewer/sound.js` loads each sound whole and decodes it.
- **One address.** A redirect rule of the zone sends `www` and `http` to `https://redhawk.world`, before any file is looked for: `redirect-rule.json`.

## Release

The `cloudflare` job of `.github/workflows/pages.yml` runs `publish.sh` on `main` after the build. Its environment `cloudflare` holds the secret `CLOUDFLARE_API_TOKEN` and the variable `CLOUDFLARE_ACCOUNT_ID`, and gives them to `main` alone. The key may change this Worker and nothing else: no address, no DNS.

A release goes out in two steps, so that a page finds its files at a place that is one step behind or ahead. First comes the site as it is, with the new files beside it: Cloudflare needs some seconds to reach every place, and a new page can ask a place that still has the old site. Then comes the new site, with the files beside it that the releases of the last 24 hours dropped, and the last ten releases at least, for pages that stay open. The files of earlier releases are in the Actions cache (`past-`). If GitHub has thrown that cache away, one release goes out in one step. Cloudflare does not say when a release has reached every place: a place two steps behind can miss a new file for some seconds, and the viewer loads that tile again.

**Back to the last site:** each release leaves a version named `COMMIT, step 1: the site before it`. It is the last site, and it has the files of the new one too.

```sh
cd tools/edge && npx wrangler versions list && npx wrangler rollback VERSION_ID
```

The next merge publishes `main` again, so revert the bad change as well.

**Order of releases:** the builds of several commits run side by side, and one release goes out at a time. Each release takes the newest site of `main` that is built (`newest.sh`), so a build that ends late, or an old run that is started again, never puts an older site over a newer one.

**To look at work before it goes live:** `CONFIG=preview.toml tools/edge/publish.sh _site`, by hand, puts a built site at `campus-explorer-preview.<account>.workers.dev`.

## The old address

`old-address/` is all that `jamditis.github.io/campus-explorer` holds: a page that forwards to the same path, query and `#` part here, and a service worker that removes the stored site of a visitor who was there before. The `old address` workflow publishes it by hand, when it changes. Settings that a visitor's browser kept at the old address do not come along.
