# Samples of NJ Transit's trip updates

From public sources, not yet checked with a login. No sample is a recording: the trains and times are from the open schedule of 28 December 2026, the delays are invented, and the form follows the sources in [tools/live-trains/README.md](../../tools/live-trains/README.md).

The `.txtpb` files are the text. Google's own compiler wrote the `.pb` files from them with [gtfs-realtime.proto](https://github.com/google/transit/blob/master/gtfs-realtime/proto/gtfs-realtime.proto):

```sh
protoc --encode=transit_realtime.FeedMessage gtfs-realtime.proto < morning.txtpb > morning.pb
```
