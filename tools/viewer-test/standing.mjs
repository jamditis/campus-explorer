// Where a walker can stand at the start of a path edge (routecheck.mjs). Pure, tested in tests/standing.test.mjs.

/** The heights to try, best first, from the surfaces under a point, highest first ([{ y, name }]). The top one, since a
 * lower one can be ground buried under the paving; and under a bridge, each lower one with headroom, since the path
 * may be the road below it (US 46 over Valley Road); the same under the roof of an open arcade (the Kasser Theater's). */
export function standing(surfaces) {
  // (in here, since routecheck.mjs sends this function's text to the page) metres; a bridge, its barriers and an arcade by object name
  const HEADROOM = 1.8, BRIDGE = /bridge|^SW_barriers_|_arcades_/i;
  const out = surfaces.slice(0, 1).map(s => s.y);
  let under = false;
  surfaces.forEach((s, i) => {
    if (under && surfaces[i - 1].y - s.y >= HEADROOM) out.push(s.y);
    under ||= BRIDGE.test(s.name);
  });
  return out;
}
