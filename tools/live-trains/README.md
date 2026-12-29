# Live train delays

A Cloudflare Worker that gives the viewer the delays of the NJ Transit trains at Montclair State University station (`stop_id` 38081), and at Bloomfield (`stop_id` 19) for the trains that do not stop at the campus. NJ Transit gives live data only for a login, and only to a server. A static site has no place for a login. The specification is [issue #711](https://github.com/jamditis/campus-explorer/issues/711).

| File | What it does |
|---|---|
| `worker.js` | The address `/msu.json`, and the Durable Object that asks NJ Transit |
| `njtransit.js` | Everything that touches NJ Transit's answers. If a name or a field is different after the first sign-in, change only this file |
| `schedule.js` | The time of each train number at the station, written by `build_schedule.py` from the open schedule |
| `wrangler.toml` | The Worker's settings, without secrets |

The tests are in `tests/live-trains.test.mjs`, the samples in `tests/live-trains/`. `node --test` runs them.

## How it asks NJ Transit

- One Durable Object serves all visitors. It asks for the trains at most once in two minutes, and never when nobody visits: the viewer shows whole minutes.
- That one request is either for a token or for the trains. After a new deploy, or after NJ Transit refuses the token, the first visit gets the token and a visit 30 seconds later gets the trains. Until then the answer is the last good one, or 503.
- The object keeps the token and makes a new one only after a refusal (`Invalid token.`, `Null` or status 401).
- After two failures in a row to get a token that works, it stops until the next full hour. It asks for at most 5 tokens in a New York day.
- When a request for the trains fails for another reason, the token stays and the next request comes two minutes later. The last good answer stays with its old `asOf`. When `asOf` is more than 10 minutes old, the answer is 503.
- It logs nothing. A visitor's address does not reach the object.

A train is in the answer when its scheduled time is at most 3 hours ahead and its expected time is at most 30 minutes ago. The service day ends at 04:00: no train stops at either station between 03:22 and 04:40.

`cancelled` is true when the trip is `CANCELED` or `DELETED`, or when this station and every stop after it are `SKIPPED`. Its `late` is then 0. A train that breaks down on its way stays `SCHEDULED` in the feed, and the stops it no longer reaches are `SKIPPED`. Stops that a train has passed are not. A train that skips only this station is left out.

## Why the GTFS-RT trip updates

NJ Transit has two live sources: the station's train list (`TrainData`) and the GTFS-RT trip updates (`GTFSRT`). The relay uses `getTripUpdates`:

- The [GTFS-RT specification](https://gtfs.org/documentation/realtime/reference/) gives the delay in seconds for one stop of one trip, and has a fixed value for a cancelled trip. In `TrainData` the delay `SEC_LATE` is for the train, and a cancelled train is words in a status text.
- [NJ Transit's manual](https://developer.njtransit.com/doc/NJTRANSIT_Rail_GTFSRT_V1.pdf) sets no daily limit on `getTripUpdates`.
- One request has all trains, with the time NJ Transit made the data.

What the public sources say, read on 27 December 2026:

| Fact | Source |
|---|---|
| Addresses, form fields, the answers of `getToken`, `Invalid token.` and `Null`; 10 tokens a day | NJ Transit's manual |
| 5 tokens a day | [jtarrio/raildata](https://pkg.go.dev/github.com/jtarrio/raildata). The relay keeps to this lower number |
| The refusal of a token comes with status 500 | [kamoras/hopline](https://github.com/kamoras/hopline) |
| On a snapshot of the test feed, 35 of 44 trips were `ADDED` without a `trip_id`, and the entity id was the train number, sometimes without its leading zero | [TracksideTransport/NJT-GTFS-RT-Enhanced](https://github.com/TracksideTransport/NJT-GTFS-RT-Enhanced) |
| Field numbers | [gtfs-realtime.proto](https://github.com/google/transit/blob/master/gtfs-realtime/proto/gtfs-realtime.proto) |

## Checked with a login

On Monday 28 December 2026, 17:12 to 17:15 in New York, with 117 trips in the feed:

1. Every entity id is the train number in four digits, and every trip has a `trip_id`.
2. The rows of the station have `stop_id` 38081.
3. All 1,575 rows have a `delay` in seconds.
4. A cancelled train is in the feed as `CANCELED`, also before it starts: train 262 was there 87 minutes before its time.
5. A train that runs on time appears only about when it starts. Until then the viewer has its schedule.
6. A train that has left the station stays in the feed: train 6246 was still there 55 minutes later.
7. The header's `timestamp` was at most a few seconds old.
8. Of 101 trips that were not cancelled, 8 had `SKIPPED` stops. NJ Transit's alerts say that one of them, train 1003, was cancelled on its way.
9. The refusal of a wrong login has status 500 and `errorMessage`.
10. The deployed relay agreed with NJ Transit's departure board (`TrainData`) for the three trains in both: 1079 (519 seconds late), 1055 (on time) and 262 (cancelled).

Not seen yet: `start_date` after midnight, `ADDED` trips, and the refusal of a token that ran out. The samples in `tests/live-trains/` are still made by hand.

## Limits of Cloudflare's free plan

From Cloudflare's pages on [Workers](https://developers.cloudflare.com/workers/platform/limits/) and [Durable Objects](https://developers.cloudflare.com/durable-objects/platform/pricing/), read on 27 December 2026. The days start at 00:00 UTC.

| Limit | Free plan | The relay at most |
|---|---|---|
| Worker requests | 100,000 a day | one for each visitor's request |
| Durable Object requests | 100,000 a day | one for each visitor's request |
| CPU time of a Worker request | 10 ms | a few milliseconds, UNVERIFIED on Cloudflare |
| Durable Object time | 13,000 GB-s a day | 10,800 GB-s (128 MB for 24 hours) |
| Rows written | 100,000 a day | 1,440 (two for each of 720 requests) |
| Rows read | 5,000,000 a day | one for each start of the object |
| Stored data | 5 GB | a few KB |

The free plan has only Durable Objects with SQLite storage (`new_sqlite_classes`). A viewer asks every minute, and only when a train comes within the hour. That is at most 60 requests an hour, so the limit is about 1,660 hours of open viewers a day. Above it visitors get an error, and the viewer goes back to the schedule. Workers KV allows 1,000 writes a day, which is too few.

## Deploy

The NJ Transit account, its terms and the Cloudflare account belong to the maintainer: do not make or accept them for them. In this folder:

```sh
npx wrangler@4 login
npx wrangler@4 deploy
npx wrangler@4 secret put NJT_USERNAME
npx wrangler@4 secret put NJT_PASSWORD
```

Paste each value at the prompt, not on the command line. Then open `/msu.json` at the address that `deploy` printed, and again after 30 seconds. Compare three trains with NJ Transit's departure board.

To try it on your machine, put the two values in `.dev.vars` (git ignores it), then run `npx wrangler@4 dev --ip 127.0.0.1 --var DEV:1`. `DEV` lets pages on `http://localhost` read the answer. Never set it on the deployed Worker. A local run counts against the same 5 tokens a day.

When NJ Transit changes the timetable, write `schedule.js` again:

```sh
curl -O https://content.njtransit.com/sites/default/files/developers-resources/rail_data.zip
python3 build_schedule.py rail_data.zip
```
