// What stands on the view of a phone, all of it out at once: no box may cross another or leave the screen. gate.mjs calls it in both places.
const SIZES = [[390, 844], [844, 390]]; // upright and sideways
const BOXES = ['#menu-call', '#credit', '#sky', '#card-near', '.touch-btn', '.hud-map', '.hud-map-close', '.hud-compass', '.nav', '.route-card'];

/** In the page: the faults of what is out now, with "Pick up" and the credit shown for as long as it measures. */
async function crossings(boxes) {
  const [credit, near] = ['credit', 'card-near'].map(id => document.getElementById(id)), was = [credit.hidden, near.hidden];
  credit.hidden = !document.getElementById('sky').hidden; // what is at the top makes room for it. The menu, which opens the bar for sun and weather, puts it away
  const moving = () => document.getAnimations().filter(a => a.playState === 'running' && Number.isFinite(a.effect.getComputedTiming().endTime));
  let turns = 0; do { // what glides or fades in is measured where it comes to rest
    for (const a of moving()) a.finish();
    await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))); // viewer/out.js tells the map and the bar their place a frame after the cards over them have changed
  } while (moving().length && ++turns < 20);
  near.hidden = false; // only now: the cards put it away in the next frame
  const all = boxes.flatMap(q => [...document.querySelectorAll(q)].filter(el => el.checkVisibility({ visibilityProperty: true })).map(el => [q, el.getBoundingClientRect()])).filter(([, r]) => r.width && r.height);
  [credit.hidden, near.hidden] = was;
  const cross = ([a, r], [b, q]) => !(a === '.hud-map' && b === '.hud-map-close') && r.left < q.right - 0.5 && q.left < r.right - 0.5 && r.top < q.bottom - 0.5 && q.top < r.bottom - 0.5;
  return { seen: all.map(([q]) => q), faults: [
    ...all.flatMap((a, i) => all.slice(i + 1).filter(b => cross(a, b)).map(b => `${a[0]} on ${b[0]}`)),
    ...all.filter(([, r]) => r.left < -0.5 || r.top < -0.5 || r.right > innerWidth + 0.5 || r.bottom > innerHeight + 0.5).map(([q]) => `${q} leaves the screen`)] };
}

/** On a phone page whose walker stands on the ground, the menu shut and the touch controls out. Gives the faults and every box it has seen. */
export async function phoneBoxes(p) {
  const back = p.viewportSize(), faults = [], seen = new Set(), click = q => p.evaluate(q => document.querySelector(q).click(), q);
  const look = async what => { const r = await p.evaluate(crossings, BOXES); for (const q of r.seen) seen.add(q); faults.push(...r.faults.map(f => `${what}: ${f}`)); };
  await p.waitForFunction(() => document.getElementById('card-near'));
  const map = await p.evaluate(() => { const { app } = window.__campus, was = !document.querySelector('.hud-map').hidden; app.tools.hud.setMap(true); app.out.show('compass', true); return was; });
  for (const [width, height] of SIZES) {
    await p.setViewportSize({ width, height }); await p.waitForFunction(w => innerWidth === w, width);
    const at = `${width} by ${height}`; await look(`${at}, the map`);
    await p.evaluate(() => { const { app } = window.__campus; app.walkTo(app.places.find(x => x.kind === 'building')); });
    await p.waitForFunction(() => window.__campus.app.route.current && document.querySelector('.nav:not([hidden])')); await look(`${at}, directions`);
    await click('.nav'); await look(`${at}, the route card`);
    await click('#do-weather'); await look(`${at}, the route card with sun and weather`);
    await click('#sky-close'); await click('.nav'); await click('.route-clear');
  }
  await p.evaluate(map => { const { app } = window.__campus; app.tools.hud.setMap(map); app.out.show('compass', false); }, map); await p.setViewportSize(back);
  return { faults, seen: [...seen].sort() };
}
