# Live train delays

A Cloudflare Worker that gives the viewer the delays of the NJ Transit trains at Montclair State University station (`stop_id` 38081). NJ Transit gives live data only for a login, and only to a server. A static site has no place for a login. The specification is [issue #711](https://github.com/jamditis/campus-explorer/issues/711).

| File | What it does |
|---|---|
| `worker.js` | The address `/msu.json`, and the Durable Object that asks NJ Transit |
| `njtransit.js` | Everything that touches NJ Transit's answers. If a name or a field is different after the first sign-in, change only this file |
| `schedule.js` | The time of each train number at the station, written by `build_schedule.py` from the open schedule |
| `wrangler.toml` | The Worker's settings, without secrets |

The tests are in `tests/live-trains.test.mjs`, the samples in `tests/live-trains/`. `node --test` runs them.

## How it asks NJ Transit

- One Durable Object serves all visitors. It makes at most one request in 30 seconds, and none when nobody visits.
- That one request is either for a token or for the trains. After a new deploy, or after NJ Transit refuses the token, the first visit gets the token and a visit 30 seconds later gets the trains. Until then the answer is the last good one, or 503.
- The object keeps the token and makes a new one only after a refusal (`Invalid token.`, `Null` or status 401).
- After two failures in a row to get a token that works, it stops until the next full hour. It asks for at most 5 tokens in a New York day.
- When a request for the trains fails for another reason, the token stays and the next request comes 30 seconds later. The last good answer stays with its old `asOf`. When `asOf` is more than 10 minutes old, the answer is 503.
- It logs nothing. A visitor's address does not reach the object.

A train is in the answer when its scheduled time is at most 3 hours ahead and its expected time is at most 30 minutes ago. The service day ends at 03:00: no train stops here between 01:24 and 04:40.

`cancelled` is true when the trip is `CANCELED` or `DELETED`. Its `late` is then 0. A train with `SKIPPED` at this station is left out: the feed may give only some of a trip's stops, so skipped stops do not prove that the train does not run.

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

## Check after the first sign-in

No part of the relay has seen a real answer from NJ Transit. Check on a weekday:

1. The entity id is the train number (`block_id`) for every trip, also for those with a `trip_id`.
2. The rows of the station have `stop_id` 38081.
3. The rows have a `delay` in seconds, and it agrees with `time`. Without a `delay` the relay takes `time` minus the schedule in `schedule.js`.
4. A cancelled train is in the feed as `CANCELED`, not only with `SKIPPED` at its stops. The manual says that the feed is "not for scheduled trips that have not left their origin", so a train cancelled before it starts may be missing. If it is, read the cancellation from `getAlerts` or from the station's train list.
5. For the same reason, see how long before its start a train from this station is in the feed. Until then the viewer has only its schedule.
6. A train that has left the station stays in the feed for 30 minutes. If its row disappears earlier, it also disappears from the answer earlier.
7. `start_date` after midnight is the service day. If it is the calendar's day, a cancelled train after midnight is left out.
8. The header's `timestamp` is UTC and close to the present. The relay refuses data without a time or from the future, and data older than 10 minutes gives 503.
9. A train that stops at the station has no `SKIPPED` or `NO_DATA` on its row there.
10. A refused token gives one of the three refusals above.

Then replace the samples in `tests/live-trains/` with real ones. They hold no token.

## Limits of Cloudflare's free plan

From Cloudflare's pages on [Workers](https://developers.cloudflare.com/workers/platform/limits/) and [Durable Objects](https://developers.cloudflare.com/durable-objects/platform/pricing/), read on 27 December 2026. The days start at 00:00 UTC.

| Limit | Free plan | The relay at most |
|---|---|---|
| Worker requests | 100,000 a day | one for each visitor's request |
| Durable Object requests | 100,000 a day | one for each visitor's request |
| CPU time of a Worker request | 10 ms | a few milliseconds, UNVERIFIED on Cloudflare |
| Durable Object time | 13,000 GB-s a day | 10,800 GB-s (128 MB for 24 hours) |
| Rows written | 100,000 a day | 5,760 (two for each of 2,880 requests) |
| Rows read | 5,000,000 a day | one for each start of the object |
| Stored data | 5 GB | a few KB |

The free plan has only Durable Objects with SQLite storage (`new_sqlite_classes`). A viewer that asks every 30 seconds makes 120 requests an hour, so the limit is about 830 hours of open viewers a day. Above it visitors get an error, and the viewer goes back to the schedule. Workers KV allows 1,000 writes a day, which is too few.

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
curl -O https://www.njtransit.com/rail_data.zip
python3 build_schedule.py rail_data.zip
```
