// Headless smoke test of the viewer: loads a few tiles, exercises every mode and tool, and fails on
// any console error, page error or failed request.
//   node tools/viewer-test/smoke.mjs [--tiles N] [--url URL] [--part 1 to 8]
// --part runs the steps of one part (beginPart), each part on a page of its own; CI runs the eight at the same time. Without it
// every step runs on one page.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { phoneBoxes } from './boxes.mjs';
import { cardBacks } from './card-backs.mjs';
import { comes, drawNothing, hides, open as openPage, serve, shows, taps, viewTools, waitFor } from './lib.mjs';

const args = process.argv.slice(2), flag = (n, d) => { const i = args.indexOf(n); return i < 0 ? d : args[i + 1]; };
const part = flag('--part') ? +flag('--part') : null;
assert.ok(part === null || [1, 2, 3, 4, 5, 6, 7, 8].includes(part), `--part ${flag('--part')}: 1 to 8`);
const server = flag('--url') ? null : await serve();
const base = flag('--url') ?? server.url;
// --tiles keeps the N tiles nearest the view. The link aims the view at the heart of the campus
// (Kasser Theater, Cole Hall), where the steps below search, walk and measure.
const START = '#v=1&m=orbit&c=-120.0,260.0,140.0&t=-200.0,130.0,80.0';
const NO_TRAINS = '2026-12-20T12:00'; // a Sunday on the trains' clock, so a train passing by does not draw while a step waits for a still view
// A wait with no limit of its own ends here, well before CI ends the part (30 minutes) without a word. The longest whole step took 514 s on CI.
const open = (url, options) => openPage(url, { minutes: 10, ...options });
const { browser, page, problems } = await open(`${base}?tiles=${flag('--tiles', 3)}&lite=0&quality=low&trainclock=${NO_TRAINS}${START}`);
let at = 0; // the part the steps below belong to: 0, the page arriving, runs in every part
const step = async (name, fn) => {
  if (part && at && at !== part) return;
  const t = Date.now();
  try { await fn(); } catch (e) { console.error(`FAIL in the step: ${name}`); throw e; }
  console.log(`ok   ${name} (${((Date.now() - t) / 1000).toFixed(1)} s)`);
};
const app = (fn, arg) => page.evaluate(fn, arg);
const settle = (ms = 600) => page.waitForTimeout(ms);
// Every limit below is in seconds in which the page answers (lib.mjs `comes`): in software one picture can hold the page's thread for a minute
// or more (50 to 110 s measured on a Pi 5), and a limit on the wall clock then fails a page that does all it should.
// The loader has the whole first view (every square in view, in full or in one of its levels) soon after `ready`; the time taken is printed. The overlay of a
// shared view on foot does not wait for it: it uncovers on the first frame after `ready` (the first batch).
const VIEW_S = 30;
const viewReady = async pg => {
  await waitFor(pg, 'ready');
  const t = Date.now();
  // the tiles that still hold it, so a failure names its cause (#620)
  await comes(pg, VIEW_S, async () => assert.fail(`the first view was not in: ${await pg.evaluate(() => { const { world } = window.__campus.app; return JSON.stringify([world.viewState(), world.viewWaiting()]); })}`),
    () => window.__campus.app.world.viewState().ready);
  console.log(`     first view in ${((Date.now() - t) / 1000).toFixed(1)} s after ready`);
  await pg.waitForSelector('#load', { state: 'hidden' });
};
// The main page draws everything once (the second step); after that each page draws what the steps use. In software a
// frame costs by its triangles: the far layers below are 0.4 of the 2.1 million of the opening view and more of one near
// the ground, and the idle sway redraws them without a stop, so the steps would wait behind the queue of sent frames.
// Collision, picking and loading do not change.
const FAR = { full: ['context', 'skirt', 'far_trees_cells'], lite: ['context'] };
const lighten = (pg, names) => pg.evaluate(names => {
  const { app: a } = window.__campus, hide = () => a.world.group.parent.traverse(o => { if (names.includes(o.name)) o.visible = false; });
  a.look.swayUniforms.k.value = 0; a.on('tile', hide); hide(); a.invalidate();
}, names);
/**
 * A ?film= link starts the film at the first picture drawn with the cover lifted and the film's tool there (viewer/ui.js). So this waits for that state, for as
 * long as more of the view comes in, and then for the film within 5 pictures. A limit ends each wait when nothing comes for it any more.
 */
const filmStarts = async pg => {
  const QUIET_S = 180;
  await pg.evaluate(() => {
    const { app } = window.__campus, w = app.world, most = []; let drawn = 0, open = null; // `open`: the pictures drawn before the film could start
    app.on('drawn', () => { drawn++; });
    window.__film = {
      state() { const { cinema } = window.__campus.tools, v = w.viewState(); return { tiles: w.progress.tiles, of: w.progress.count, bytes: w.progress.loaded, view: v.loaded, viewOf: v.total, trees: app.treesIn(), covered: app.covered, cinema: !!cinema, phase: cinema?.phase, drawn, open }; },
      /** 'open' once the film can start, 'more' when something came in that was not in before. */
      step() {
        const s = this.state(); if (s.cinema && (s.phase !== 'off' || !s.covered)) { open = drawn; return 'open'; }
        const now = [s.tiles, s.bytes, s.view, +s.trees, +s.cinema, +!s.covered], more = now.some((n, i) => n > (most[i] ?? -1));
        now.forEach((n, i) => { most[i] = Math.max(most[i] ?? -1, n); }); return more && 'more';
      },
      started() { const { phase } = this.state(); return phase !== 'off' ? 'on' : drawn - open >= 5 && 'late'; },
    };
  });
  const fails = why => async () => assert.fail(`?film= did not start the film: ${why}: ${await pg.evaluate(() => JSON.stringify(window.__film.state()))}`);
  while (await comes(pg, QUIET_S, fails(`nothing more came in for ${QUIET_S} s and the view is not open`), () => window.__film.step()) !== 'open');
  if (await comes(pg, QUIET_S, fails(`no 5 pictures in ${QUIET_S} s with the view open`), () => window.__film.started()) === 'late') await fails('5 pictures drawn with the view open')();
};
/** The tour of the place on screen goes to its first two stops, and ends after the last over the same place (`place`: null for the campus). */
const tourStays = async (pg, place) => {
  await pg.evaluate(() => { const { app, tools } = window.__campus; window.__stops = []; app.on('tour', e => { if (e.place) window.__stops.push(e.place); }); tools.tour.start(); });
  for (const n of [1, 2]) {
    await comes(pg, 60, `the tour did not come to stop ${n}`, k => { const { app: a, controls: { target: t }, tools } = window.__campus, s = window.__stops[k - 1]; return tools.tour.running && s && a.camera.position.distanceTo(t) < 200 && Math.hypot(t.x - s.x, t.z - s.z) < 1; }, n);
    await pg.evaluate(() => window.__campus.tools.tour.next());
  }
  const end = await pg.evaluate(() => { const { app: a, tools } = window.__campus; while (tools.tour.running) tools.tour.next(); return { away: a.away ?? null, owner: a.view.owner, travelling: !!a.travelling, names: new Set(window.__stops.map(s => s.name)).size }; });
  assert.deepEqual({ ...end, names: end.names > 2 }, { away: place, owner: null, travelling: false, names: true }, 'the tour left its place');
};
/** The steps after this belong to part `n`. A part that starts its own page skips the full draw, so it lightens the page here. */
const beginPart = async n => {
  at = n;
  if (n > 1 && part === n) { await waitFor(page, 'loaded'); await lighten(page, FAR.full); }
};
/** Opens the menu when it is shut, and presses the control `id` (viewer/controls.js) in it. */
const press = async (p, id) => { if (!await p.isVisible('#menu:not([hidden])')) await p.click('#menu-call'); await p.click(`#do-${id}`); };
const MOVE_S = 180; // longest wait for a held key to move the view
let failed = false;
try {
  await step('first tiles arrive and the view is usable', async () => {
    await viewReady(page);
    await page.evaluate(viewTools);
  });
  await beginPart(1);
  await step('every tile loads and draws', async () => {
    await waitFor(page, 'loaded');
    await app(() => window.__view.settle(1500));
    // counted by a picture with a far layer and one without: each is in the frame, though only its pieces in view are (land_split.mjs)
    const draw = () => app(() => { // the second picture of two: the first can draw the shadow map too. Read a pixel: the frames sent so far are done
      const { renderer: r, look } = window.__campus.app; look.render(false); look.render(false);
      const g = r.getContext(); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, new Uint8Array(4)); return r.info.render.triangles;
    });
    const gone = await app(names => names.filter(n => !window.__campus.app.world.group.parent.getObjectByName(n)), FAR.full);
    assert.deepEqual(gone, [], 'the far layers have other names now');
    let tris = await draw();
    for (const name of FAR.full) { await lighten(page, [name]); const left = await draw(); assert.ok(tris > left, `${tris} triangles drawn, ${left} without ${name}: it is not in the frame`); tris = left; }
  });
  await step('tools start', async () => {
    await page.waitForSelector('.hud-compass', { state: 'attached' });
    for (const id of ['do-names', 'do-map', 'do-measure', 'do-tour', 'do-film']) assert.equal(await page.isDisabled(`#${id}`), false, `${id} is disabled: its module failed to start`);
    assert.deepEqual(await app(() => [...document.querySelectorAll('#menu-place [aria-pressed=true]')].map(b => b.id)), ['do-montclair'], 'the place one is in');
    // the overlay ignores pointer events; what comes out in it (viewer/out.js) still takes a click, and goes when its tool is off
    await press(page, 'measure'); await comes(page, 30, 'the bar of the measure tool did not come out', shows, '.msr-done');
    await page.click('.msr-done'); await comes(page, 30, 'the bar of the measure tool did not go', hides, '.msr-bar');
  });
  await step('ambient sound: off until tapped, then follows the sun, the street and the tab', async () => {
    assert.equal(await app(() => window.__campus.app.sound.state), 'off');
    await page.click('#menu-call'); await page.click('#sound');
    await page.waitForFunction(() => window.__campus.app.sound.state === 'playing');
    // stand the camera at a pose and time, let the gains glide (time constant 0.8 s), read the mix
    const mix = async (name, [x, z, dx, dz], time) => {
      const before = await app(() => window.__campus.app.sound.readout().road);
      await app(async ([x, z, dx, dz, time]) => {
        const c = window.__campus, y = await window.__view.groundAt(x, z) + 1.7;
        c.app.setTime(new Date(time)); c.goto(x, y, z, x + dx, y, z + dz);
      }, [x, z, dx, dz, time]);
      // the mix takes the new place with the first frame drawn there, which a busy machine draws late; the glide starts then
      await comes(page, 120, 'the mix did not take the new place', road => window.__campus.app.sound.readout().road !== road, before);
      await settle(5000);
      const r = await app(() => window.__campus.app.sound.readout());
      console.log(`     ${name}: ${JSON.stringify(r)}`);
      return r;
    };
    // 6 m off the street east of Kasser Theater, 1 pm; a lawn in the same tile square (?tiles=3 loads only that one), 11 pm
    const day = await mix('day by a street', [-230.5, 56.7, 5, 1.4], '2026-05-22T13:00:00-04:00');
    assert.equal(day.context, 'running');
    // `target` is the mix of the place and the hour; `gains` swell and fall round it (`breath`), by 5 dB at most here
    assert.ok(day.target.birds > 0.25 && !(day.target.insects > 0.01) && day.target.traffic > 0.2, 'day mix in May');
    assert.ok(day.gains.birds > 0.12 && !(day.gains.insects > 0.01) && day.gains.traffic > 0.1, 'and it is heard');
    const night = await mix('night on a lawn', [-190, 110, 0, -5], '2026-09-22T23:00:00-04:00');
    await comes(page, 60, 'no insects and crickets at night', () => { const { insects, crickets } = window.__campus.app.sound.readout().gains; return insects > 0.25 && crickets > 0.05; }); // the night's loops load when night comes, each by itself
    const late = await app(() => window.__campus.app.sound.readout().gains);
    assert.ok(late.crickets > 0.05 && !(late.birds > 0.02) && night.target.traffic < day.target.traffic, `September night mix: ${JSON.stringify(late)}`);
    await app(() => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }); document.dispatchEvent(new Event('visibilitychange')); });
    await page.waitForFunction(() => window.__campus.app.sound.readout().context === 'suspended');
    console.log(`     hidden tab: ${JSON.stringify(await app(() => window.__campus.app.sound.readout()))}`);
    await app(() => { delete document.hidden; document.dispatchEvent(new Event('visibilitychange')); });
    await page.waitForFunction(() => window.__campus.app.sound.readout().context === 'running');
    await page.click('#sound');
    assert.equal(await app(() => window.__campus.app.sound.state), 'off');
    await app(() => window.__campus.app.resetTime());
  });
  await beginPart(4);
  await step('sunlight follows the real sun', async () => {
    const day = await app(() => window.__campus.app.sun);
    assert.ok(day.elevation > 30 && day.azimuth > 180 && day.azimuth < 260, `default light should be an afternoon sun in the south-west: ${JSON.stringify(day)}`);
    // the controls' events run one after the other in the page with no frame between them: each light is checked, not
    // drawn (a change between day and night compiles every shader again; the sound step draws both)
    const { noon, night } = await app(() => {
      const c = window.__campus, $ = id => document.getElementById(id), set = (el, v, type) => { el.value = v; el.dispatchEvent(new Event(type, { bubbles: true })); };
      set($('sun-date'), '2026-12-21', 'change'); set($('sun-time'), 12 * 60, 'input');
      const noon = { ...c.app.sun };
      set($('sun-time'), 23 * 60, 'input');
      const night = c.app.look.night;
      set($('sun-time'), 12 * 60, 'input');
      return { noon, night };
    });
    await app(() => window.__campus.app.resetTime());
    assert.ok(Math.abs(noon.elevation - 25.7) < 1, `winter solstice noon elevation ${noon.elevation}`);
    assert.ok(night > 0.9, 'night');
    assert.equal(await app(() => Math.round(window.__campus.app.sun.elevation)), Math.round(day.elevation), 'the default light comes back');
  });
  await beginPart(7);
  await step('the trees follow the date and the season button, or stand in summer green for a link', async () => {
    const down = until => comes(page, 60, `the leaves are not ${until ? 'down' : 'on the trees'}`, k => { const d = window.__campus.trees.stats.down; return k ? d > 0.6 : d === 0; }, until);
    const date = v => app(d => { const e = document.getElementById('sun-date'); e.value = d; e.dispatchEvent(new Event('change', { bubbles: true })); }, v);
    assert.equal(await app(() => window.__campus.app.season), true, 'by the date as the page opens');
    await down(false); await date('2026-12-21'); await down(true);
    await app(() => { location.hash = `${location.hash.replace(/&s=1/, '')}&s=1`; }); await down(false); // a link of before, with summer trees in December
    const shown = () => app(() => ['sky-season-name', 'sky-weather-name'].map(id => document.getElementById(id).textContent)), pick = name => page.click(`.sky-drawer [data-name=${name}]`);
    assert.equal(await page.isVisible('#sky'), false, 'the link opened the bar');
    await press(page, 'weather'); assert.deepEqual(await shown(), ['Summer', 'Clear']);
    await page.click('#sky-season-open'); await pick('winter'); await down(true); assert.deepEqual(await shown(), ['Winter', 'Clear']);
    await pick('summer'); await down(false); assert.equal(await app(() => document.getElementById('sun-date').value.slice(5)), '07-01');
    // snow makes winter of a summer day on every control, and a season with leaves ends it
    await page.click('#sky-weather-open'); await pick('snow'); assert.deepEqual(await shown(), ['Winter', 'Snow']);
    await page.click('#sky-season-open'); await pick('summer'); assert.deepEqual(await shown(), ['Summer', 'Clear']);
    await page.keyboard.press('Escape'); assert.equal(await page.isVisible('#sky'), false, 'Escape left the bar open');
    await app(() => window.__campus.app.resetTime()); await down(false);
  });
  await beginPart(2); // alone: 4 to 9 minutes by the runner's speed
  await step('weather and hours: every kind draws, and none compiles the campus again', async () => {
    const r = await app(async () => {
      const a = window.__campus.app, w = a.weather, draw = () => {
        a.look.update(a.controls.target, true); a.look.render(false); const all = a.renderer.info.programs;
        return { all: all.length, lit: all.filter(p => /^Mesh(Standard|Physical)Material$/.test(p.type)).length }; // lit: the campus's own, not the drops and the height map
      };
      const gl = a.renderer.getContext(), drain = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)), grown = () => window.__campus.trees.stats.grown;
      const programs = [draw()], waits = {}; // seconds until each kind was ready, the longest of the two rounds
      for (let round = 0; round < 2; round++) {
        for (const name of w.names) {
          if (!w.set(name, { seconds: 0 })) return { bad: name };
          w.hold(5);
          // precip.js is in and compiled; before the first snow the trees' winter pictures are drawn and the bare trees in reach grow, which takes a software renderer minutes
          // the pictures sent before stand in front of the compile, and trees grow one after the other: a slow renderer takes minutes for them, so the wait
          // fails when nothing new comes for four minutes, not after a fixed time. No drain here: it would hold the page while the trees want to grow
          const from = window.__answered(); let was = '', step = from;
          while (!w.ready) {
            const g = grown(), is = `${g?.sets} ${g?.waiting}`, now = window.__answered(); if (is !== was) { was = is; step = now; }
            if (now - step > 240000 || now - from > 600000) return { late: name, seconds: Math.round((now - from) / 1000), still: Math.round((now - step) / 1000), grown: g };
            await new Promise(f => setTimeout(f, 200));
          }
          waits[name] = Math.max(waits[name] ?? 0, Math.round((window.__answered() - from) / 1000));
          draw();
        }
        programs.push(draw());
      }
      // rain with its clock held asks for no frame. What the rounds asked for ends first: pictures that a slow renderer has not drawn yet, and trees that still
      // grow. Each of these comes in with a new picture, which stands behind the ones already sent: so the wait fails when
      // nothing moves on over ten new pictures, not after a fixed time: a tree takes three or four to come in, and each can take the renderer half a minute
      w.set('rain', { seconds: 0 }); w.hold(5); drain();
      const began = window.__answered(); let was = '', step = began, pictures = 0; const count = a.on('drawn', () => { pictures++; });
      while (grown()?.waiting) {
        const { sets, waiting } = grown(), is = `${sets} ${waiting}`, now = window.__answered(); if (is !== was) { was = is; step = now; pictures = 0; }
        if ((now - step > 120000 && pictures > 10) || now - began > 480000) return { growing: grown(), pictures, seconds: Math.round((now - began) / 1000) };
        await new Promise(f => setTimeout(f, 200)); drain();
      }
      count();
      let last = window.__answered(); const off = a.on('drawn', () => { last = window.__answered(); });
      for (const end = last + 60000; window.__answered() - last < 3000;) { if (window.__answered() > end) return { restless: 'rain' }; await new Promise(f => setTimeout(f, 100)); }
      off(); w.set('clear', { seconds: 0 }); w.hold(null);
      // sunset, dusk and night: one key light and one map of the lamps serve every hour
      for (const t of ['T21:30', 'T21:40', 'T22:00', 'T23:30']) { a.setTime(new Date(`2026-12-22${t}:00Z`)); draw(); }
      programs.push(draw());
      const { unpackLamps } = await import('./viewer/lamp-math.js'), all = unpackLamps(a.manifest.lamps ?? {}).glows, heads = all.length, fields = all.filter(l => l.kind.field).length, drawn = name => { const o = a.scene.getObjectByName(name); return o.visible ? o.geometry.attributes.position.count : 0; }, red = drawn('beacon_glow'), shown = drawn('lamp_glow') + red; // the towers' red lamps are points of their own (viewer/beacons.js)
      a.look.setFloods(true); draw(); const lit = drawn('lamp_glow') + red; a.look.setFloods(false);
      a.resetTime();
      return { programs, waits, wet: w.state.wet, name: w.name, heads, fields, shown, lit, red };
    });
    assert.ok(r.programs, `not drawn: ${JSON.stringify(r)}`);
    console.log(`     programs: ${JSON.stringify(r.programs)}, waits in s: ${JSON.stringify(r.waits)}`);
    // three keeps every variant it compiled, so a weather that changes a light, a define or castShadow shows in the first round
    const [before, one, two, dark] = r.programs; assert.ok(before.lit > 20 && one.lit - before.lit <= 8, `the first round compiled ${one.lit - before.lit} of the campus's ${before.lit} materials again`);
    assert.equal(two.all, one.all, 'the weather compiled shaders again in its second round');
    assert.ok(dark.lit - two.lit <= 8, `nightfall compiled ${dark.lit - two.lit} of the campus's materials again`);
    assert.deepEqual([r.name, r.wet], ['clear', 0]);
    assert.ok(r.heads > 200, `the site lists ${r.heads} lamps`); assert.equal(r.shown, r.heads - r.fields, 'after dark every lamp of the campus shines, not only those of the tiles near the eye; the floodlights wait for a film or a walker');
    assert.ok(r.fields > 0); assert.equal(r.lit, r.heads, 'the floodlights are on when they are asked for'); assert.ok(r.red > 0, 'the red lamps of the TV tower are dark at night');
    await page.keyboard.press('KeyU');
    assert.equal(await app(() => window.__campus.app.weather.name), 'cloudy');
    await page.keyboard.press('Shift+KeyU');
    assert.equal(await app(() => window.__campus.app.weather.name), 'clear', 'Shift+U goes back in orbit');
    await app(() => window.__campus.app.weather.set('clear', { seconds: 0 }));
  });
  await beginPart(6);
  await step('search flies to a place', async () => {
    await page.fill('#search', 'kasser');
    await page.waitForSelector('#search-results li');
    await page.keyboard.press('Enter');
    await page.waitForFunction(() => { const t = window.__campus.controls.target; return Math.hypot(t.x + 216, t.z - 30) < 15; });
  });
  await step('walk mode stands on the ground and moves', async () => {
    await app(() => window.__campus.app.setMode('walk', { at: new window.__campus.THREE.Vector3(-203, 200, 92) }));
    const a = await app(() => window.__campus.app.player.position.toArray());
    assert.ok(a[1] > 100 && a[1] < 170, `feet at ${a[1]}`);
    // hold the key until the player has moved: software rendering can take seconds per frame
    await page.keyboard.down('KeyW');
    await comes(page, MOVE_S, 'the player did not move', ([x, z]) => { const p = window.__campus.app.player.position; return Math.hypot(p.x - x, p.z - z) > 0.5; }, [a[0], a[2]])
      .finally(() => page.keyboard.up('KeyW'));
    const b = await app(() => window.__campus.app.player.position.toArray());
    assert.ok(Math.abs(b[1] - a[1]) < 6, 'the player left the ground');
    // V goes through one's own eyes and the characters; the button of each says so
    const worn = []; for (let i = 0; i < 5; i++) { await page.keyboard.press('KeyV'); worn.push(await app(() => [...document.querySelectorAll('#menu-figure [aria-pressed=true]')].map(b => b.id).join())); }
    assert.deepEqual(worn.map(id => id.slice(3)).sort(), ['eyes', 'hawk', 'hawkette', 'screech', worn[0].slice(3)].sort()); assert.equal(worn[4], worn[0]);
    assert.equal(await app(() => window.__campus.app.state.view), 'third');
  });
  await step('directions: a pick while walking leads there, the banner tells the way, and its button ends them', async () => {
    // the arrows step through the list of places and do not walk
    await press(page, 'way'); await page.fill('.route-search', 'hall'); await page.keyboard.press('ArrowDown');
    const from = await app(() => window.__campus.app.player.position.toArray());
    await page.keyboard.down('ArrowDown');
    await app(() => new Promise(done => { let n = 0; const { app: a } = window.__campus, off = a.on('frame', () => { if (++n > 3) { off?.(); done(); } a.invalidate(); }); a.invalidate(); }));
    await page.keyboard.up('ArrowDown');
    const [at, stayed] = await app(from => [document.activeElement.closest('.route-pick li') ? 'list' : document.activeElement.className, window.__campus.app.player.position.toArray().every((v, i) => Math.abs(v - from[i]) < 0.02)], from);
    assert.deepEqual([at, stayed], ['list', true], 'an arrow key in the list of places walks');
    await page.keyboard.press('Escape');
    await page.fill('#search', 'cole hall');
    await page.click('#search-results li');
    await comes(page, MOVE_S, 'the banner does not tell the way', () => / · /.test(document.querySelector('.nav-left')?.textContent ?? ''));
    const told = await app(() => ({ mode: window.__campus.app.state.mode, left: document.querySelector('.nav-left').textContent, step: document.querySelector('.nav-step').textContent,
      ribbon: !!window.__campus.app.scene.getObjectByName('route-ribbon'), way: window.__campus.app.nav.ahead?.length ?? 0 }));
    assert.equal(told.mode, 'walk'); assert.match(told.left, /^(\d+ ft|\d\.\d mi) · \d+ min · Susan A\. Cole Hall$/); assert.ok(told.step.length > 5, told.step);
    assert.ok(told.ribbon && told.way > 1, JSON.stringify(told));
    await page.click('.nav-end');
    assert.deepEqual(await app(() => [document.querySelector('.nav').hidden, document.querySelector('.nav-marker').hidden, !!window.__campus.app.scene.getObjectByName('route-ribbon')]), [true, true, false]);
  });
  await step('a walker gets through every passage under a building, both ways', async () => {
    const { passages } = JSON.parse(readFileSync(new URL('passages.json', import.meta.url), 'utf8'));
    // a page of its own with the phone's loader, which brings in the tiles at each passage; this page has only the few of --tiles
    const own = await open(`${base}?lite=1&quality=low`, { width: 390, height: 844, touch: true, init: drawNothing });
    try {
      // the context tile comes last, and it fills narrow gaps in the tiles' ground (#595) that stop a walker
      await waitFor(own.page, 'loaded'); await lighten(own.page, FAR.lite);
      const closed = await own.page.evaluate(async passages => {
        const { app } = window.__campus, p = app.player, out = [];
        await app.setMode('walk');
        const ahead = { lookX: 0, lookY: 0, moveX: 0, moveZ: 1, rise: 0, zoom: 0, run: false, jump: false };
        for (const { name, points } of passages) for (const way of [points, [...points].reverse()]) {
          let placed = true;
          for (const at of [...way].reverse()) placed = await p.teleport(...at) && placed; // loads the tiles along the way, and ends at its start
          if (!placed) { out.push(`${name}: no ground to stand on`); continue; }
          for (const [x, z] of way.slice(1)) {
            const left = () => Math.hypot(x - p.position.x, z - p.position.z);
            let best = left(), idle = 0;
            while (best > 0.8 && idle < 60) { // 3 seconds of walking that bring the walker no nearer: closed
              p.faceToward(x, z); p.step(0.05, ahead);
              if (left() < best - 0.02) { best = left(); idle = 0; } else idle++;
            }
            if (best > 0.8) { out.push(`${name}: stopped at ${p.position.x.toFixed(1)}, ${p.position.z.toFixed(1)} on the way to ${x}, ${z}`); break; }
          }
        }
        return out;
      }, passages);
      assert.deepEqual(closed, []);
      assert.deepEqual(own.problems, [], 'the page of the passage check reported problems');
    } finally { await own.browser.close(); }
  });
  await step('fly mode moves the camera', async () => {
    await page.keyboard.press('Digit2');
    const a = await app(() => window.__campus.camera.position.toArray());
    await page.keyboard.down('KeyW');
    await comes(page, MOVE_S, 'the camera did not move', ([x, y, z]) => { const p = window.__campus.camera.position; return Math.hypot(p.x - x, p.y - y, p.z - z) > 2; }, a)
      .finally(() => page.keyboard.up('KeyW'));
    await page.keyboard.press('Digit1');
    assert.equal(await app(() => window.__campus.app.state.mode), 'orbit');
  });
  await step('tools toggle', async () => {
    for (const [key, id] of [['KeyL', 'do-names'], ['KeyM', 'do-map'], ['KeyR', 'do-measure']]) {
      // the button has its new state when the press returns, so it is read at once, however long the next picture takes
      const pressed = () => page.getAttribute(`#${id}`, 'aria-pressed'), before = await pressed();
      await page.keyboard.press(key); assert.notEqual(await pressed(), before, `${id} did not toggle`);
      await page.keyboard.press(key); assert.equal(await pressed(), before, `${id} did not toggle back`);
    }
  });
  await step('cancelling a walk leaves the camera where it was', async () => {
    await app(() => window.__campus.goto(-120, 260, 140, -180, 130, 60));
    const before = await app(() => window.__campus.camera.position.toArray());
    await app(() => { const a = window.__campus.app; a.setMode('walk'); a.setMode('orbit'); });
    await settle(2500);
    const after = await app(() => window.__campus.camera.position.toArray());
    assert.ok(Math.hypot(after[0] - before[0], after[1] - before[1], after[2] - before[2]) < 0.01, `camera moved from ${before} to ${after}`);
  });
  await step('a share link applies from fly mode too', async () => {
    await page.keyboard.press('Digit2');
    await app(() => { location.hash = '#v=1&m=orbit&c=10.0,300.0,200.0&t=-50.0,130.0,0.0'; });
    await page.waitForFunction(() => window.__campus.app.state.mode === 'orbit' && Math.abs(window.__campus.camera.position.x - 10) < 0.2);
  });
  await step('the share link restores the view', async () => {
    await app(() => window.__campus.goto(-120, 260, 140, -180, 130, 60));
    // the link is written a moment after the view stops changing
    await comes(page, MOVE_S, 'the address bar did not get the view', () => /c=-120\.0,260\.0,140\.0/.test(location.hash));
    const hash = await app(() => location.hash);
    await app(() => window.__campus.goto(0, 500, 0, 0, 120, -1));
    await app(h => { location.hash = '#x'; location.hash = h; }, hash);
    await page.waitForFunction(() => Math.abs(window.__campus.camera.position.x + 120) < 0.2);
  });
  await step('a fly link keeps an upward look and its label setting', async () => {
    const before = await page.getAttribute('#do-names', 'aria-pressed');
    const want = before === 'true' ? '0' : '1';
    await app(l => { location.hash = `#v=1&m=fly&c=-120.0,140.0,140.0&t=-120.0,150.0,120.0&l=${l}`; }, want);
    await page.waitForFunction(() => window.__campus.app.state.mode === 'fly');
    const [y, dy] = await app(() => [window.__campus.camera.position.y, window.__campus.camera.getWorldDirection(new window.__campus.THREE.Vector3()).y]);
    assert.ok(Math.abs(y - 140) < 0.2, `camera moved to y ${y}`);
    assert.ok(dy > 0.2, `the view looks ${dy > 0 ? 'too flat' : 'down'} (${dy})`);
    assert.equal(await page.getAttribute('#do-names', 'aria-pressed'), want === '1' ? 'true' : 'false', 'the link label setting was not applied');
    await page.keyboard.press('Digit1');
  });
  await step('clicking a search result flies there', async () => {
    await app(() => window.__campus.goto(0, 500, 0, 0, 120, -1));
    await page.fill('#search', 'kasser');
    await page.click('#search-results li');
    await page.waitForFunction(() => { const t = window.__campus.controls.target; return Math.hypot(t.x + 216, t.z - 30) < 15; });
  });
  await beginPart(7);
  await step('Bloomfield: a link opens the view that made it, a reload and Back too; the search answers; no walk to a place begins on a roof', async () => {
    const own = await open(`${base}?lite=0&quality=low&tiles=2#v=1&p=bloomfield&m=orbit&c=-34.7,90.4,6988.3&t=-60.5,48.4,7038.0&w=clear`, { width: 1000, height: 700, init: drawNothing, minutes: 3 }); // the whole step takes 146 s on CI
    try {
      const p = own.page, at = place => p.waitForFunction(w => { const a = window.__campus?.app; return a?.state.ready && !a.travelling && (a.away ?? null) === w && document.getElementById('load').hidden; }, place);
      const view = () => p.evaluate(() => { const { app: { state, away }, camera, controls } = window.__campus; return { away, mode: state.mode, at: [...camera.position.toArray(), ...controls.target.toArray()].map(v => Math.round(v * 10) / 10) }; });
      const LINKED = { away: 'bloomfield', mode: 'orbit', at: [-34.7, 90.4, 6988.3, -60.5, 48.4, 7038] };
      await at('bloomfield'); assert.deepEqual(await view(), LINKED);
      await p.evaluate(() => { document.activeElement?.blur?.(); Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async t => { window.__copied = t; } } }); });
      await p.keyboard.press('k'); await p.waitForFunction(() => document.getElementById('toast').textContent === 'Link copied'); assert.match(await p.evaluate(() => window.__copied), /p=bloomfield&m=orbit&c=-34\.7,90\.4,6988\.3/);
      await p.reload(); await at('bloomfield'); assert.deepEqual(await view(), LINKED, 'after a reload');
      // K at once: the page writes its address before the `hashchange` event has come, and must leave the new link there
      await p.evaluate(() => { location.hash = '#v=1&m=orbit&c=-120.0,260.0,140.0&t=-200.0,130.0,80.0'; document.body.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyK', key: 'k', bubbles: true })); }); await at(null); assert.deepEqual((await view()).at, [-120, 260, 140, -200, 130, 80], 'a link to Montclair from there');
      await p.goBack(); await at('bloomfield'); assert.deepEqual(await view(), LINKED, 'after Back');
      await p.fill('#search', 'fraklin hall'); await p.waitForSelector('.search-note'); assert.match(await p.textContent('#search-results'), /Not on the map.*“fraklin hall”.*Franklin Street Residence Hall/);
      await p.waitForFunction(() => window.__campus.app.scene.getObjectByName('away')?.children.filter(o => /^bloomfield_-?\d/.test(o.name)).length > 70); // every square
      const high = await p.evaluate(async () => {
        const { app: a } = window.__campus, out = [];
        for (const q of a.places) {
          await a.goToPlace(q, { duration: 0 }); await a.setMode('walk'); const { x, y, z } = a.player.position;
          if (!a.player.placed || y - q.floor > 2.5 || Math.hypot(x - q.x, z - q.z) > q.r + 60) out.push(`${q.name}: ${[x, y, z].map(Math.round)}, its floor at ${q.floor}`);
        }
        return out;
      });
      assert.deepEqual(high, [], 'a walk begins on a roof or far off');
      await tourStays(p, 'bloomfield');
      // the switch plays the station's scenes each way; "Skip" shows once the place is ready, on the way back at once
      const back = async () => { await press(p, 'montclair'); await p.click('.ride-skip'); await at(null); };
      await back(); assert.equal(await p.inputValue('#search'), '', 'the text of the other place stays in the search');
      await press(p, 'bloomfield'); await at('bloomfield'); await back();
      // an address of the town, typed on the campus by a walker (the way back ends on foot): there, before the house, and no request carries what was typed
      const asked = []; p.on('request', r => asked.push(r.url() + (r.postData() ?? '')));
      await p.evaluate(() => window.__campus.app.finder.load()); await p.fill('#search', '55 park ave'); await p.waitForFunction(() => /^55 Park Avenue/.test(document.querySelector('#search-results li')?.textContent));
      await p.click('#search-results li'); await at('bloomfield'); await p.waitForFunction(() => window.__campus.app.state.mode === 'walk' && window.__campus.app.player.placed);
      assert.deepEqual(asked.filter(u => /55.?park/i.test(decodeURIComponent(u))), []);
      await p.waitForFunction(() => window.__campus.app.scene.getObjectByName('away')?.children.filter(o => /^bloomfield_-?\d/.test(o.name)).length > 70);
      const lost = await p.evaluate(async () => { // one address in twelve: on foot on the ground, at most 25 m from the wall, looking at it, or on a narrow walk along the front of the first house on the line to it
        const { app: a, THREE } = window.__campus, all = await (await fetch('./viewer/search.json')).json(), out = [], look = new THREE.Vector3(), { ringGap } = await import('./viewer/rooms-math.js');
        const houses = (await (await fetch('./viewer/map-bloomfield.json')).json()).buildings.map(([, , [x, z, ...steps]]) => { const ring = [[x / 4, z / 4]]; for (let i = 0; i < steps.length; i += 2) ring.push([(x += steps[i]) / 4, (z += steps[i + 1]) / 4]); return ring; }); // as viewer/map-draw.js reads them
        const front = (p, to) => { const hit = way => a.world.raycast(new THREE.Vector3(p.x, p.y + 2.2, p.z), way, 25, { glass: true }), wall = hit(to)?.point, seen = hit(look)?.point; return !!wall && !!seen && houses.some(r => ringGap(r, wall.x, wall.z) < 1.5 && ringGap(r, seen.x, seen.z) < 1.5); };
        const asks = all.streets.filter(s => s.map === 1).flatMap(s => s.numbers.map(r => `${r[0]} ${s.name}, ${all.towns[r[1]]}`)).filter((_, i) => i % 12 === 0);
        for (const ask of asks) {
          const [{ place, map }] = a.finder.find(ask).results; await a.goToFound(place, { map, walk: true });
          const p = a.player.position, to = new THREE.Vector3(place.x - p.x, 0, place.z - p.z), far = to.length(), wall = a.world.raycast(new THREE.Vector3(p.x, p.y + 2.2, p.z), to.normalize(), far)?.distance ?? far;
          a.camera.getWorldDirection(look).setY(0).normalize();
          if (`${place.name}, ${place.where}` !== ask || !a.player.placed || p.y - a.world.groundsAt(p.x, p.z).at(-1) > 2.5 || wall > 25 || (look.dot(to) < 0.9 && !front(p, to))) out.push(`${ask}: ${[p.x, p.y, p.z, wall].map(Math.round)}`);
        }
        return asks.length > 90 ? out : ['too few addresses'];
      });
      assert.deepEqual(lost, [], 'an address leads to a spot that is not before its house');
      // the directions there: from the picker, on the ground all the way, to the walk before the place
      await press(p, 'way'); await p.fill('.route-search', 'six points'); await p.click('.route-results button'); await p.waitForFunction(() => window.__campus.app.route.current);
      const way = await p.evaluate(() => {
        const { app: a } = window.__campus, { route: r, place } = a.route.current, end = r.points.at(-1), at = a.scene.getObjectByName('route-ribbon').geometry.getAttribute('position'), off = [];
        for (let i = 0; i < at.count; i += 2) { const x = (at.getX(i) + at.getX(i + 1)) / 2, z = (at.getZ(i) + at.getZ(i + 1)) / 2, y = a.world.groundAt(x, z, at.getY(i) + 1); if (y === null || Math.abs(at.getY(i) - y) > 0.5) off.push([x, at.getY(i), z].map(Math.round).join(' ')); }
        return { to: place.name, far: Math.hypot(end[0] - place.x, end[1] - place.z), off, mine: [getComputedStyle(document.getElementById('do-locate')).display !== 'none', document.querySelector('.follow-go').hidden] };
      });
      assert.ok(way.to === 'Six Points' && way.far < 20, JSON.stringify(way)); assert.deepEqual(way.mine, [true, true], 'Follow me is for a visitor in the town too, and offers no other place before a fix'); assert.deepEqual(way.off, [], 'the ribbon does not lie on the ground');
      // the tour and the film are in the menu there too, and none runs by itself
      assert.deepEqual(await p.evaluate(() => ({ seen: ['do-tour', 'do-film', 'do-measure'].map(id => !document.getElementById(id).hidden), place: window.__campus.app.away, goes: !!window.__campus.app.travelling, runs: ['do-tour', 'do-film'].some(id => document.getElementById(id).getAttribute('aria-pressed') === 'true') })), { seen: [true, true, true], place: 'bloomfield', goes: false, runs: false });
      assert.deepEqual(own.problems, []);
    } finally { await own.browser.close(); }
  });
  await step('a walker keeps the keys after a click on any button, the view has no ring, and Tab still reaches and presses each control', async () => {
    for (const [place, at] of [['montclair', 'm=orbit&c=-120.0,260.0,140.0&t=-200.0,130.0,80.0'], ['bloomfield', 'p=bloomfield&m=orbit&c=-34.7,90.4,6988.3&t=-60.5,48.4,7038.0']]) {
      const own = await open(`${base}?lite=1&quality=low&tiles=2#v=1&${at}&w=clear`, { width: 1000, height: 700, init: drawNothing, minutes: 2 });
      try {
        const p = own.page; await p.waitForFunction(w => { const a = window.__campus?.app; return a?.state.ready && !a.travelling && (a.away ?? 'montclair') === w && document.getElementById('load').hidden && !document.getElementById('do-trains').disabled; }, place);
        await p.evaluate(() => window.__campus.app.setMode('walk')); await comes(p, 60, `${place}: no walker on a loaded square`, () => { const { player: { placed, busy, position: { x, z } }, world } = window.__campus.app; return placed && !busy && world.isLoaded(x, z); });
        // the phone is where the walker stands: this light page has no ground elsewhere
        const spot = await p.evaluate(async () => { const { x, z } = window.__campus.app.player.position, g = (await import('./viewer/geo.js')).localToLatLon(x, z); return { latitude: g.lat, longitude: g.lon, accuracy: 8 }; });
        await p.context().grantPermissions(['geolocation']); await p.context().setGeolocation(spot);
        await p.evaluate(() => { window.__jumps = 0; window.__campus.app.on('jump', () => { window.__jumps++; }); });
        const now = () => p.evaluate(() => { const a = document.activeElement, { app } = window.__campus, line = getComputedStyle(a); return { focus: a.id, ring: line.outlineStyle === 'none' ? '0px' : line.outlineWidth, names: document.getElementById('do-names').ariaPressed, menu: !document.getElementById('menu').hidden, follow: app.follow.active }; });
        /** Walks a step with W and jumps with Space; gives what the page holds then. */
        const walks = async what => {
          await p.keyboard.press('KeyW', { delay: 300 }); await comes(p, 10, `${place}: the walker does not stand`, () => { const { grounded, busy } = window.__campus.app.player; return grounded && !busy; }); // busy: a square came in under them, and they are put on its ground
          const before = await p.evaluate(() => window.__jumps);
          await p.keyboard.press('Space', { delay: 60 }); await comes(p, 10, `${place}: no jump after ${what}`, n => window.__jumps > n, before);
          const s = await now(); assert.deepEqual([s.focus, s.ring], ['canvas', '0px'], `${place}: after ${what}`); return s;
        };
        await p.mouse.click(500, 200); await walks('a click on the view'); await p.evaluate(() => document.exitPointerLock()); await p.waitForFunction(() => !document.pointerLockElement);
        await p.click('#menu-call'); await p.click('#do-names'); const was = await now(); let s = await walks('a click on Names'); assert.equal(s.names, was.names, `${place}: Space pressed Names`);
        await p.click('#do-locate'); await comes(p, 30, `${place}: My location did not start`, () => window.__campus.app.follow.active); await p.click('#menu-call'); await p.click('#do-locate');
        s = await walks('My location on and off'); assert.equal(s.follow, false, `${place}: Space started My location`);
        // Tab: the control has a ring and takes Space; a key that walks gives the keys back to the walker
        const tab = async id => { for (let i = 0; i < 80; i++) { await p.keyboard.press('Tab'); const n = await now(); if (n.focus === 'canvas') assert.equal(n.ring, '0px', `${place}: a ring round the view after Tab`); if (n.focus === id) return n; } assert.fail(`${place}: Tab does not reach ${id}`); };
        assert.equal((await tab('menu-call')).ring, '2px'); await p.keyboard.press('Space'); assert.equal((await now()).menu, true, `${place}: Space did not press the menu's button`);
        const names = (await tab('do-names')).names; await p.keyboard.press('Space'); s = await now(); assert.deepEqual([s.focus, s.names === names], ['do-names', false], `${place}: Space did not press Names`);
        s = await walks('Tab to Names'); assert.notEqual(s.names, names, `${place}: Space pressed Names on foot`);
        assert.deepEqual(own.problems, [], `${place}: the page reported problems`);
      } finally { await own.browser.close(); }
    }
  });
  await step('nothing is drawn while the view is still', async () => {
    // the sway is off (lighten), so only stray draws are left. In software the GPU process can still work through frames
    // already sent, and the frame loop does not tick until it is done. A window counts only once the loop runs freely
    // (20 ticks in 3 s: while nothing is due it looks about 15 times a second), so a stalled loop cannot pass.
    const window3s = () => app(() => new Promise(done => {
      const a = window.__campus.app; let drawn = 0, ticks = 0;
      const offs = [a.on('drawn', () => drawn++), a.on('frame', () => ticks++)];
      setTimeout(() => { offs.forEach(off => off()); done({ drawn, ticks }); }, 3000);
    }));
    let w = { ticks: 0 };
    for (let i = 0; i < 70 && w.ticks < 20; i++) w = await window3s();
    assert.ok(w.ticks >= 20, `the frame loop ticked ${w.ticks} times in 3 s after 210 s: it never ran freely`);
    w = await window3s(); // a whole window after the loop is free, so no frame from before is counted
    assert.equal(w.drawn, 0, `${w.drawn} frames drawn in 3 s while idle (${w.ticks} loop ticks)`);
  });
  await step('My location on, then W: the walker moves, stays where it went, and the button shows that it is off', async () => {
    for (const [place, at] of [['montclair', 'm=orbit&c=-120.0,260.0,140.0&t=-200.0,130.0,80.0'], ['bloomfield', 'p=bloomfield&m=orbit&c=-34.7,90.4,6988.3&t=-60.5,48.4,7038.0']]) {
      const own = await open(`${base}?lite=1&quality=low&tiles=2#v=1&${at}&w=clear`, { width: 1000, height: 700, init: drawNothing, minutes: 2 });
      try {
        const p = own.page; await p.waitForFunction(w => { const a = window.__campus?.app; return a?.state.ready && !a.travelling && (a.away ?? 'montclair') === w && document.getElementById('load').hidden && !document.getElementById('do-trains').disabled; }, place);
        await p.evaluate(() => window.__campus.app.setMode('walk')); await comes(p, 60, `${place}: no walker`, () => window.__campus.app.player.placed && !window.__campus.app.player.busy);
        // the phone is where the walker stands: this light page has no ground elsewhere
        const phone = await p.evaluate(async () => { const { x, z } = window.__campus.app.player.position, g = (await import('./viewer/geo.js')).localToLatLon(x, z); return { latitude: g.lat, longitude: g.lon, accuracy: 8 }; });
        const context = p.context(); await context.grantPermissions(['geolocation']); await context.setGeolocation(phone);
        const now = () => p.evaluate(() => { const { app } = window.__campus, { x, z } = app.player.position; return { x, z, on: app.follow.active, pressed: document.getElementById('do-locate').ariaPressed }; });
        const far = (a, b) => Math.hypot(a.x - b.x, a.z - b.z), follows = () => comes(p, 30, `${place}: My location does not lead the walker`, () => window.__campus.app.player.guide && !window.__campus.app.player.busy);
        await p.click('#menu-call'); await p.click('#do-locate'); await follows(); const from = await now(); assert.deepEqual([from.on, from.pressed], [true, 'true'], place);
        await p.mouse.move(700, 250); await p.mouse.down(); await p.mouse.move(760, 250, { steps: 4 }); await p.mouse.up(); assert.ok((await now()).on, `${place}: a look around ended My location`);
        await p.evaluate(() => document.exitPointerLock()); await p.waitForFunction(() => !document.pointerLockElement);
        await p.keyboard.down('KeyW'); await comes(p, 20, `${place}: W does not move the walker`, f => Math.hypot(window.__campus.app.player.position.x - f.x, window.__campus.app.player.position.z - f.z) > 1, from); await p.keyboard.up('KeyW');
        await comes(p, 10, `${place}: the walker does not stop`, () => !window.__campus.app.player.moving); const went = await now(); assert.deepEqual([went.on, went.pressed], [false, 'false'], `${place}: My location after W`);
        await context.setGeolocation({ ...phone, accuracy: 9 }); await p.evaluate(() => window.__within(2, () => false, null)); // a new fix, and two seconds of the page to bring the walker back
        const then = await now(); assert.ok(far(then, went) < 0.05 && far(then, from) > 0.9, `${place}: the walker went from ${JSON.stringify(from)} to ${JSON.stringify(went)} and then to ${JSON.stringify(then)}`);
        await p.click('#menu-call'); await p.click('#do-locate'); await follows(); await comes(p, 20, `${place}: one press does not follow again`, f => Math.hypot(window.__campus.app.player.position.x - f.x, window.__campus.app.player.position.z - f.z) < 0.6, from);
        assert.deepEqual(own.problems, [], `${place}: the page reported problems`);
      } finally { await own.browser.close(); }
    }
  });
  await step('a train stops at the campus by the timetable, and Watch flies there', async () => {
    await comes(page, 60, 'the trains did not load', () => !!window.__campus.app.trains);
    await app(() => window.__campus.app.trains.setClock('2026-12-22T16:18:05')); // train 1003 from New York stands from 4:18 PM
    await comes(page, 60, 'no train stands at the station', () => window.__campus.app.trains.now.some(t => t.train === 1003 && t.at === 'msu'));
    const watch = async (stop, x, z) => { await press(page, 'trains'); await page.click(`#trains-watch [data-stop=${stop}]`); await page.waitForFunction(([x, z]) => { const t = window.__campus.controls.target; return Math.hypot(t.x - x, t.z - z) < 15; }, [x, z]); };
    await watch('heights', -450, 286); await watch('msu', -25, -1075);
    await app(() => window.__campus.app.trains.setClock('2026-12-22T16:18:05')); // it stands for 45 s, and in software the two flights can take longer
    await comes(page, 60, 'the watched train does not offer the ride to Bloomfield', () => document.getElementById('ride-board')?.hidden === false);
    // the relay's news (viewer/service.js readLive): six minutes late, it is still on its way, and the menu, whose line names it, says so
    await app(() => {
      const { trains } = window.__campus.app; trains.setClock('2026-12-22T16:18:05');
      trains.setLive({ asOf: new Date().toISOString(), trains: [{ train: '1003', day: '20261222', late: 360, cancelled: false }] });
    });
    await comes(page, 60, 'the late train stands at the station', () => !window.__campus.app.trains.now.some(t => t.train === 1003 && t.at === 'msu'));
    const said = await app(() => document.getElementById('trains-next').textContent);
    assert.match(said, /^Train from New York in \d min, 6 min late/);
    await app(t => window.__campus.app.trains.setClock(t), NO_TRAINS);
    await page.waitForFunction(() => window.__campus.app.trains.now.length === 0);
    assert.match(await app(() => document.getElementById('trains-next').textContent), /^Train to New York tomorrow 4:40 AM$/);
    // the film's own train (viewer/cinema.js), whatever the clock says: held 5 s after its stop its doors stand open
    await app(async () => {
      const { trains } = window.__campus.app, { railFor } = await import('./viewer/cinema-math.js'), { MONTCLAIR } = await import('./viewer/film-shots.js');
      trains.film(railFor(trains.plan, 19 * 3600, MONTCLAIR.rail).at + 5, { held: true });
    });
    await comes(page, 60, 'the film holds no train at the station', () => window.__campus.app.trains.now.some(t => t.dir === 'west' && t.at === 'msu' && t.doors?.open === 1));
    await app(() => window.__campus.app.trains.film(null));
    await comes(page, 60, 'the film’s train stayed after the film', () => window.__campus.app.trains.now.length === 0);
  });
  await beginPart(3); // alone: 3 to 8 minutes
  await step('one owner of the view: the tour stops the film, input stops a landing, follow me and the tour hand over', async () => {
    const state = () => app(() => { const { app: a, tools: t } = window.__campus; return { owner: a.view.owner, film: t.cinema.phase, tour: t.tour.running, follow: a.follow.active, mode: a.state.mode }; });
    await page.keyboard.press('KeyN');
    await page.waitForFunction(() => window.__campus.app.view.owner === 'film', null, { polling: 200 });
    await app(() => window.__campus.tools.tour.start()); // the Tour button
    let s = await state();
    assert.deepEqual([s.owner, s.film, s.tour], ['tour', 'off', true], 'the tour takes the view from the film');
    await app(() => window.__campus.tools.tour.stop());
    await tourStays(page, null);
    // input during a landing: a lite page (the tiles near the view in memory) flies to the place farthest from its view with every
    // tile download held 5 s, so once the camera is there the landing waits for its tiles
    // In software a desktop visit without an override should start lite.
    const lite = await open(base, { width: 800, height: 500, gpu: null });
    try {
      const lp = lite.page;
      await viewReady(lp);
      assert.equal(await lp.evaluate(() => window.__campus.app.world.profile), 'lite', 'software WebGL uses lite on desktop');
      const initial = await lp.evaluate(() => window.__campus.camera.position.toArray());
      const view = await lp.locator('#canvas').boundingBox();
      assert.ok(view, 'the campus canvas has a visible area');
      const x = view.x + view.width / 2, y = view.y + view.height / 5; // over the welcome card
      await lp.mouse.move(x, y);
      await lp.mouse.down();
      await lp.mouse.move(x + 72, y + 18, { steps: 3 });
      await lp.mouse.up();
      await comes(lp, 30, 'the view did not answer an orbit drag', position => {
        const { app: a, camera } = window.__campus;
        return !a.renderer.getContext().isContextLost()
          && camera.position.toArray().some((value, i) => Math.abs(value - position[i]) > .05);
      }, initial);
      console.log('     plain desktop view selected lite and responded to an orbit drag');
      await lighten(lp, FAR.lite);
      await lp.route(/\.glb(\?|$)/, async r => { await new Promise(t => setTimeout(t, 5000)); await r.continue().catch(() => {}); });
      await lp.evaluate(() => {
        const { app: a, controls } = window.__campus, t = controls.target, d = p => Math.hypot(p.x - t.x, p.z - t.z);
        const far = a.places.reduce((best, p) => (d(p) > d(best) ? p : best));
        window.__moved = 'pending'; a.goToPlace(far).then(r => { window.__moved = r; });
      });
      await lp.waitForFunction(async () => {
        const at = () => window.__campus.camera.position.toArray().join();
        const a = at(); await new Promise(r => setTimeout(r, 1000)); return a === at();
      }, null, { polling: 100 });
      assert.equal(await lp.evaluate(() => window.__moved), 'pending', 'the move has arrived and is landing');
      const box = await lp.locator('#canvas').boundingBox();
      await lp.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
      // no time limit: the landing sees the stop at its next check, which in software can come after a long warm()
      // (collision near the target); a landing that ignores the input ends true once its tiles arrive, and fails below
      await lp.waitForFunction(() => window.__moved !== 'pending', null, { polling: 100 });
      assert.equal(await lp.evaluate(() => window.__moved), false, 'input on the view stops the landing');
    } finally { await lite.browser.close(); }
    // follow me: the tour, then walk mode, then follow me, then the tour again
    await page.context().grantPermissions(['geolocation']);
    await page.context().setGeolocation({ latitude: 40.8617, longitude: -74.1985, accuracy: 8 });
    await app(() => window.__campus.tools.tour.start());
    await page.keyboard.press('Digit3');
    await page.waitForFunction(() => window.__campus.app.state.mode === 'walk', null, { polling: 200 });
    s = await state();
    assert.deepEqual([s.owner, s.tour], [null, false], 'leaving orbit gives the view back from the tour');
    await app(() => window.__campus.app.follow.start());
    await comes(page, 30, 'follow me did not start', () => window.__campus.app.follow.active);
    assert.equal((await state()).owner, 'follow');
    await app(() => window.__campus.tools.tour.start());
    s = await state();
    assert.deepEqual([s.owner, s.tour, s.follow, s.mode], ['tour', true, false, 'orbit'], 'the tour takes the view from follow me');
    await app(() => window.__campus.tools.tour.stop());
  });
  await beginPart(4);
  await step('a stopped film gives back the view, the lens, the light, the weather and the trains', async () => {
    const state = () => app(() => {
      const { app: a, camera: c, controls: o } = window.__campus, r = (v, k = 100) => Math.round(v * k) / k;
      // whole degrees: a lens on its way back to the mode's (app.js loop) rests anywhere within 0.05 of it
      return { mode: a.state.mode, position: c.position.toArray().map(v => r(v)), target: o.target.toArray().map(v => r(v)), fov: Math.round(c.fov), near: c.near, polar: r(o.maxPolarAngle),
        time: +a.time.date, preset: a.time.preset, weather: [a.weather.name, a.weather.by], trains: a.trains.now.length, covered: a.covered };
    });
    // a user's own view, time and weather. The rain asks for a film with rain in it, whose first shot, drawn anew each time, has a light and a sky of its own
    await app(() => { const { app: a, goto } = window.__campus; goto(-120, 260, 140, -200, 130, 80); a.setTime(new Date('2026-10-05T10:00:00-04:00')); a.weather.set('rain', { seconds: 0, by: 'user' });
      // the lens at once: from walk mode's (the step before) it comes back over about ten frames, and in software a frame takes seconds
      a.setLens(50); a.setLens(null); });
    await comes(page, 180, async () => assert.fail(`the view did not come to rest: ${await app(() => { const { app: a, camera: c } = window.__campus; return JSON.stringify({ trains: !!a.trains, rain: a.weather.ready, fov: c.fov, draws: a.renderer.info.render.frame }); })}`),
      () => { const { app: a, camera: c } = window.__campus; return !!a.trains && a.weather.ready && Math.abs(c.fov - 50) < 0.06; });
    const before = await state();
    await app(() => window.__campus.tools.cinema.start());
    await comes(page, 180, 'no shot of the film played', () => window.__campus.tools.cinema.phase === 'playing');
    const film = await state(), row = await app(() => { const { row: r } = window.__campus.tools.cinema; return { shot: r.shot.id ?? r.shot.caption, weather: [...r.weather], rain: window.__campus.tools.cinema.rows.some(q => q.weather.includes('rain')) }; });
    assert.deepEqual([film.weather[1], row.rain], ['film', true], `the user’s rain begins a film with rain in it: ${JSON.stringify(row)}`);
    // of two weathers the second begins after two seconds, which a slow machine is past when it is asked
    assert.ok(row.weather.includes(film.weather[0]), `the shot has the weather of its plan: ${film.weather[0]}`);
    assert.ok(film.time !== before.time && film.mode === 'orbit' && JSON.stringify(film.position) !== JSON.stringify(before.position), `the shot has its own view and light: ${JSON.stringify(film)}`);
    assert.equal(film.covered, false, 'the shot is drawn'); // nothing is, behind the still of a join
    await page.keyboard.press('KeyX'); // any key
    await comes(page, 60, 'a key did not stop the film', () => window.__campus.tools.cinema.phase === 'off');
    assert.deepEqual(await state(), before);
    await app(() => { const { app: a } = window.__campus; a.resetTime(); a.weather.set('clear', { seconds: 0 }); });
    // the rain drew without a stop: the frames sent so far are done before the next step, or its waits stand behind them
    await app(() => { const { renderer: r, look } = window.__campus.app; look.render(false); const g = r.getContext(); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, new Uint8Array(4)); });
  });
  await step('the back of every card fits its frame on a phone, and a longer one scrolls', async () => { await cardBacks(browser, new URL('./', base).href); });
  await step('no button of the menu loses part of its word at any width, and none is too small for a finger', async () => {
    for (const [width, height] of [[1280, 844], [844, 340], [320, 640], [390, 844]]) {
      await page.setViewportSize({ width, height });
      // a new size draws a new frame, and a wait for the page stands behind it: seconds in software, 30 on a slow machine
      // the page hears of the width with that frame too, and ui.js `layout` moves the search then: a look at the menu before it is of the old width
      await comes(page, 120, `the page did not change to ${width} px`, w => innerWidth === w && document.getElementById(matchMedia('(max-width: 700px), (max-height: 520px)').matches ? 'menu-go' : 'top').contains(document.getElementById('search')), width);
      if (!await page.isVisible('#menu:not([hidden])')) { await comes(page, 120, `the button of the menu takes no click at ${width} px`, taps, '#menu-call'); }
      await comes(page, 120, `the menu did not open at ${width} px`, shows, '#menu:not([hidden]) #do-weather');
      // offsetHeight: while the card slides in, the rectangle of a 44 px button measures 43.99998
      const faults = () => app(() => {
        const edge = document.getElementById('menu').getBoundingClientRect().right + 0.5;
        return [...document.querySelectorAll('#menu button')].filter(b => b.checkVisibility({ visibilityProperty: true }) && (b.scrollWidth > b.clientWidth || b.getBoundingClientRect().right > edge || b.id !== 'do-info' && b.offsetHeight < 44)).map(b => b.id || b.textContent);
      });
      for (const id of [null, 'way', 'trains', 'settings']) {
        if (id) await page.click(`#do-${id}`);
        assert.deepEqual(await faults(), [], `cut off or too small at ${width} px, ${id ?? 'the menu'}`);
        if (id) await page.click('#menu-back');
      }
    }
  });
  assert.deepEqual(problems, [], 'the page reported problems');
  // each wait in this step ends after 2 minutes in which the page answers (the Walk tap: 4) and says which
  const PHONE_S = 120;
  // the first pictures on foot: 20 to 58 s on a machine that draws in software, over 120 s on the slowest CI machine, nearly all of it the drawing and not the page's script
  const FOOT_S = 240;
  await beginPart(5);
  await step('phone profile: lite mode, touch controls, full screen, the ride there and back', async () => {
    // opened as a visitor opens it: half past three on a June afternoon, with the airport in Caldwell reporting fog
    // (it needs no frame while the view rests, as rain would)
    const fog = { timestamp: '2026-06-10T19:25:00+00:00', presentWeather: [{ intensity: null, modifier: null, weather: 'fog', rawString: 'FG' }], cloudLayers: [{ base: { value: 60 }, amount: 'OVC' }], visibility: { value: 400 }, temperature: { value: 16.7 } };
    // a small phone: Chrome here reports the memory of the machine
    const init = () => {
      Object.defineProperty(Navigator.prototype, 'deviceMemory', { get: () => 4 });
      const heard = window.__heard = []; // what the page hears of the taps, for the message of a wait that ends in vain
      for (const kind of ['touchstart', 'touchcancel', 'click', 'contextmenu', 'fullscreenchange', 'fullscreenerror'])
        document.addEventListener(kind, e => heard.push(`${kind} ${e.target?.closest?.('[id]')?.id ?? ''} ${Math.round(performance.now())}`), true);
    };
    const phone = await open(`${base}?lite=1&quality=low`, { width: 390, height: 844, touch: true, init, now: '2026-06-10T19:30:00Z', reports: [{ properties: fog }] });
    const p = phone.page;
    const inVain = what => async () => {
      const said = p.evaluate(() => { const { state, player, renderer } = window.__campus.app; return JSON.stringify({ heard: window.__heard.slice(-12), now: Math.round(performance.now()), full: !!document.fullscreenElement, body: document.body.className, mode: state.mode, busy: !!player.busy, pictures: renderer.info.render.frame }); });
      assert.fail(`phone profile: ${what}; the page: ${await Promise.race([said.catch(e => e.message), new Promise(r => setTimeout(r, 20000, 'no answer in 20 s'))])}`);
    };
    try {
      // a visit opens on the start card over a still, and nothing of either place loads until the choice
      await comes(p, PHONE_S, 'phone profile: the start card did not show', () => !!window.__campus?.app.manifest && document.activeElement?.id === 'welcome');
      assert.equal(await p.isVisible('#top'), false, 'the top bar shows under the start card');
      assert.equal(await p.evaluate(() => { const b = document.getElementById('menu-call'), r = b.getBoundingClientRect(); return !b.inert && b.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)) && b.getAttribute('aria-label'); }), 'Close', 'the button under the start card does not close it');
      assert.ok(await p.evaluate(() => window.__campus.app.world.tiles.every(t => t.state === 'queued') && !window.__campus.app.state.ready), 'phone profile: the campus loads before the choice');
      await comes(p, PHONE_S, inVain('the start card does not give the time and the weather'), () => /^3:3\d\spm · fog · 62\s°F$/.test(document.getElementById('welcome-now').textContent)); assert.equal(await p.isVisible('#welcome-day'), false, 'it is day');
      await p.tap('#welcome-find');
      assert.ok(await p.evaluate(() => getComputedStyle(document.querySelector('.load-body')).visibility === 'visible' && document.getElementById('welcome').hidden), 'phone profile: nothing shows after the choice that the campus loads');
      await viewReady(p); await lighten(p, FAR.lite);
      const sky = () => p.evaluate(() => { const { app: a } = window.__campus; return { live: a.time.live, late: Math.abs(Date.now() - a.time.date), weather: a.weather.name, now: a.weatherNow.on, hash: location.hash }; });
      let s = await sky();
      assert.deepEqual([s.live, s.late < 120000, s.weather, s.now], [true, true, 'fog', true], 'the campus does not open as it is now');
      assert.doesNotMatch(s.hash, /[&#][dw]=/, 'the address holds the time or the weather of now');
      // a weather of one's own ends it and is in the link; Now brings it back without a second question
      await p.evaluate(() => document.getElementById('do-weather').click()); assert.equal(await p.textContent('#weather-note'), 'Fog, 62 °F');
      await p.evaluate(() => document.querySelector('#sky-weather [data-name=clear]').click()); await comes(p, PHONE_S, 'a chosen weather is not in the address', () => /[&#]w=clear/.test(location.hash) && !window.__campus.app.weatherNow.on);
      assert.equal(await p.getAttribute('#sky-now', 'aria-pressed'), 'false');
      await p.evaluate(() => document.getElementById('sky-now').click()); s = await sky(); assert.equal(await p.getAttribute('#sky-now', 'aria-pressed'), 'true');
      await p.evaluate(() => document.getElementById('sky-close').click()); assert.deepEqual([s.weather, s.now, phone.asked], ['fog', true, 1]);
      assert.equal(await p.evaluate(() => window.__campus.app.world.near.ring), 120);
      await comes(p, PHONE_S, 'phone profile: the search box does not have the cursor after Find on the card', () => document.activeElement?.id === 'search');
      assert.equal(await p.evaluate(() => localStorage.getItem('campus-welcome')), '1', 'the welcome card would come back');
      await p.evaluate(() => document.activeElement.blur());
      if (!await p.isVisible('#menu:not([hidden])')) await p.tap('#menu-call');
      await p.tap('#do-walk');
      await comes(p, FOOT_S, inVain('the Walk tap did not reach walk mode with the walker placed'), () => window.__campus.app.state.mode === 'walk' && !window.__campus.app.player.busy);
      await p.touchscreen.tap(300, 120); // the first touch on the view, over the menu, shuts it and brings up the touch controls
      await comes(p, PHONE_S, inVain('a touch on the view did not shut the menu'), () => document.getElementById('menu').hidden);
      await comes(p, PHONE_S, inVain('the touch controls did not show after a touch on the view'), shows, '.touch-jump');
      const jumpTap = () => p.evaluate(() => { const b = document.querySelector('.touch-jump').getBoundingClientRect(); return document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2)?.closest('button')?.className ?? 'nothing'; });
      assert.match(await jumpTap(), /touch-jump/, 'the jump button does not receive taps');
      for (const [width, height] of [[844, 390], [820, 1180], [1180, 820], [390, 844]]) { // sideways, a tablet both ways, and back
        await p.setViewportSize({ width, height });
        await comes(p, PHONE_S, inVain(`the page did not change to ${width} by ${height}`), w => innerWidth === w && document.getElementById(matchMedia('(max-width: 700px), (max-height: 520px)').matches ? 'menu-go' : 'top').contains(document.getElementById('search')), width);
        assert.match(await jumpTap(), /touch-jump/, `the jump button does not receive taps at ${width} by ${height}`);
      }
      // the Map button and the map agree, on foot too
      for (const on of [true, false]) {
        await p.evaluate(() => document.getElementById('do-map').click());
        await comes(p, PHONE_S, inVain(`on foot the small map does not go ${on ? 'on' : 'off'} with its button`), x => document.getElementById('do-map').getAttribute('aria-pressed') === String(x) && !!document.querySelector('.hud-map').clientWidth === x, on);
      }
      // nothing that stands on the view lies on another thing, here and in Bloomfield
      const clear = async place => { const { faults, seen } = await phoneBoxes(p); assert.deepEqual(faults, [], `${place}: what stands on the view of a phone`); assert.equal(seen.length, 10, `${place}: only ${seen} came out`); };
      await clear('Montclair');
      // the position readout waits in the info panel, which the menu opens
      assert.equal(await p.isVisible('.hud-readout'), false, 'the position readout is on the open screen');
      await p.tap('#menu-call'); await p.tap('#do-info');
      // a tap returns before the browser sends its click, so wait for what the click does
      await comes(p, PHONE_S, inVain('the info button does not show the position readout'), shows, '.hud-readout');
      assert.match(await p.evaluate(() => document.querySelector('#menu-settings #load-rest:not([hidden])')?.textContent), /^Load full campus · \d+ MB$/);
      await p.tap('#info-close');
      await comes(p, PHONE_S, inVain('the close button does not close the info panel'), hides, '#info');
      await p.tap('#menu-call'); await p.tap('#do-settings'); await p.tap('#do-fullscreen');
      await comes(p, PHONE_S, inVain('the full screen button did not turn on'), () => document.getElementById('do-fullscreen').getAttribute('aria-pressed') === 'true');
      // the tiles in memory stay under the cap, and every square within the ring is in (viewer/near-math.js) but those that find no place
      // under the cap, none of them near; what lies past one and a half rings goes, one at a time, unless nothing would stand in for it
      const near = () => p.evaluate(async () => {
        const { squareAway } = await import('./viewer/square-math.js'), { world, focus } = window.__campus.app, n = world.near, f = focus(), away = t => squareAway(t.square, { x: f.x, z: f.z });
        const all = world.tiles.filter(t => t.square), names = l => l.map(t => `${t.file} ${Math.round(away(t))} m`);
        return { files: all.filter(t => t.root).length, held: n.held, cap: n.cap, waiting: n.waiting, missing: names(all.filter(t => !t.root && away(t) <= n.ring && !n.cut.includes(t.file))),
          cut: Math.min(...all.filter(t => n.cut.includes(t.file)).map(away)), far: names(all.filter(t => t.root && away(t) > 1.5 * n.ring)),
          levels: world.levels, empty: world.squares.filter(s => s.cells.some(c => c.now < 0)).map(s => s.at.join(' ')) };
      });
      let n; for (let i = 0; i < 60; i++) { n = await near(); if (!n.waiting.length && !n.far.length && !n.levels.waiting.length) break; await p.waitForTimeout(500); }
      console.log(`phone tiles: ${n.files} files near the walker, ${Math.round(n.held / 1e6)} of ${Math.round(n.cap / 1e6)} MB with those that always stay; ${n.levels.in} files of the levels, ${Math.round(n.levels.held / 1e6)} of ${Math.round(n.levels.cap / 1e6)} MB`);
      assert.ok(n.held <= n.cap, `the tiles hold ${n.held} bytes`); assert.deepEqual(n.missing, [], 'within the ring and not in memory'); assert.deepEqual(n.far, [], 'far from the walker and still in memory');
      assert.deepEqual(n.empty, [], 'squares with nothing in one of their cells'); assert.ok(n.levels.held <= n.levels.cap, `the levels hold ${n.levels.held} bytes`);
      assert.ok(!(n.cut < 60), `the cap leaves out a tile ${n.cut} m from the walker`);
      // the tower clocks show the time of the campus; a phone holds all four, as no level has them
      await comes(p, PHONE_S, 'phone profile: the four tower clocks are not in memory', () => window.__campus.app.clocks.count === 4);
      assert.deepEqual(await p.evaluate(() => {
        const { app: a } = window.__campus, seen = []; a.setTime(new Date('2026-06-10T19:43:00Z')); // 3:43 pm
        a.world.group.traverse(o => {
          const e = o.userData.clock; if (!e) return;
          const n = o.position.clone().set(e.axis[0], e.axis[2], -e.axis[1]), up = o.up, tip = up.clone().applyQuaternion(o.getWorldQuaternion(o.quaternion.clone()));
          seen.push(`${e.hand} ${((Math.atan2(tip.dot(up.clone().cross(n)), tip.dot(up)) * 180 / Math.PI + 360) % 360).toFixed(1)}`);
        });
        return { hands: seen.length, at: [...new Set(seen)].sort() };
      }), { hands: 8, at: ['hour 111.5', 'minute 258.0'] }, 'the hands of the tower clocks do not show 3:43');
      // the hidden ride (viewer/ride.js) from the campus station's platform to Bloomfield, with a train from there to the stop that was chosen, and with the switch there and back: the town's own trees stand there, then the campus's again, and nothing of the town stays
      await comes(p, PHONE_S, 'phone profile: the ride did not load after the trains', () => !!window.__campus.ride);
      await p.evaluate(drawNothing); // the last of this page: where the visitor stands and what is there, no picture
      const arrived = place => (window.__campus.app.away ?? null) === place && document.getElementById('ride-film').hidden, stands = stop => p.evaluate(async stop => {
        const { app: a, trees } = window.__campus, { STOPS } = await import('./viewer/ride-math.js'), s = STOPS[stop] ?? (await (await fetch('./viewer/bloomfield.json')).json()).platform, q = a.player.position;
        return { mode: a.state.mode, away: a.away, off: Math.hypot(q.x - s.x, q.y - s.y, q.z - s.z), trees: trees.stats.trees, town: a.scene.getObjectByName('away')?.children.length ?? 0 };
      }, stop);
      /** Sets the trains' clock to a train that stands there, and taps `button` as soon as it shows; gives its height. */
      const boards = async (clock, button) => {
        await p.evaluate(t => window.__campus.app.trains.setClock(t), clock);
        const height = await comes(p, PHONE_S, `phone profile: no train to board, ${button}`, q => { const b = document.querySelector(q), { height } = b.getBoundingClientRect(); if (!height) return null; b.click(); return height; }, button);
        assert.ok(height >= 44, `${button} is too small for a finger`);
      };
      await p.evaluate(async () => { const { STOPS: { msu: { x, y, z } } } = await import('./viewer/ride-math.js'); await window.__campus.app.setMode('walk', { at: { x, y, z } }); });
      const own = await stands('msu'); assert.ok(own.off < 0.5, `not on the platform: ${JSON.stringify(own)}`);
      await boards('2026-12-22T16:18:05', '#ride-board');
      await comes(p, PHONE_S, 'phone profile: the ride does not come to Bloomfield', arrived, 'bloomfield');
      const there = await stands('bloomfield'); console.log(`     the ride: ${JSON.stringify({ own, there })}`);
      assert.ok(there.mode === 'walk' && there.off < 0.5 && there.town > 0, `Bloomfield station: ${JSON.stringify(there)}`); assert.ok(there.trees > 0 && there.trees !== own.trees, 'the trees of Bloomfield do not stand there');
      await clear('Bloomfield');
      // the menu has the trains and the stations of the place
      const menu = () => p.evaluate(() => { const r = document.getElementById('menu-trains'); return [document.getElementById('do-trains').disabled, /^Train /.test(document.getElementById('trains-next').textContent), ...[...r.querySelectorAll('button')].map(b => b.textContent)]; });
      assert.deepEqual(await menu(), [false, true, 'Bloomfield', 'Glen Ridge']);
      await boards('2026-12-22T10:01:30', '#ride-near [data-stop=msu]'); // train 1074
      await comes(p, PHONE_S, 'phone profile: no way back from Bloomfield', arrived, null);
      assert.deepEqual(await menu(), [false, true, 'Campus', 'Montclair Heights']);
      const back = await stands('msu'); assert.ok(back.mode === 'walk' && back.off < 0.5 && !back.town, `the chosen stop: ${JSON.stringify(back)}`);
      assert.ok(Math.abs(back.trees - own.trees) < 0.05 * own.trees, `${back.trees} trees on the campus, ${own.trees} before the ride`); // the list of a square can come in between
      // the panel's switch there and back: who chose no stop gets off at Montclair Heights. Here, because this page has every tile in its list (`?tiles=` leaves the platform out)
      const goes = async (to, away) => { await p.evaluate(id => document.getElementById(id).click(), `do-${to}`); await comes(p, PHONE_S, `phone profile: the switch does not lead to ${to}`, place => (window.__campus.app.away ?? null) === place && !window.__campus.app.travelling && document.getElementById('ride-film').hidden, away); };
      await goes('bloomfield', 'bloomfield'); await goes('montclair', null);
      const end = await stands('heights'); assert.ok(end.mode === 'walk' && end.off < 0.5 && !end.town, `the way back ends at Montclair Heights: ${JSON.stringify(end)}`);
      assert.deepEqual(phone.problems, [], 'the phone page reported problems');
    } finally { await phone.browser.close(); }
  });
  await step('a computer holds the tiles near the eye and levels of the rest, and a pick far off brings the tiles there', async () => {
    // the step asks what the page holds and looks at no picture, and in software each picture of the whole campus takes seconds
    const own = await open(`${base}?lite=0&quality=low#v=1&m=orbit&c=-150.0,190.0,60.0&t=-60.0,132.0,-120.0`, { width: 640, height: 400, init: drawNothing });
    try {
      const p = own.page; await waitFor(p, 'ready');
      if (!await p.evaluate(() => window.__campus.app.world.squares.length)) { console.log('     this site has no detail levels, so a computer takes every tile (a checkout; CI tests the built site)'); return; }
      await waitFor(p, 'loaded');
      const near = () => p.evaluate(async () => {
        const { squareAway } = await import('./viewer/square-math.js'), { world, camera: { position: eye } } = window.__campus.app, n = world.near, away = t => squareAway(t.square, eye), ground = t => squareAway(t.square, { x: eye.x, z: eye.z }), all = world.tiles.filter(t => t.square); // in the ring by the eye's height too, out of it over the ground
        return { whole: world.whole, ring: Math.round(n.ring), held: n.held, cap: n.cap, waiting: n.waiting.length, levels: world.levels.waiting.length, files: all.filter(t => t.root).length, of: all.length, gone: all.filter(t => !t.root && ground(t) > 1.5 * n.ring).length,
          missing: all.filter(t => !t.root && away(t) <= n.ring && !n.cut.includes(t.file)).map(t => t.file), far: all.filter(t => t.root && ground(t) > 1.5 * n.ring).map(t => t.file), empty: world.squares.filter(s => s.cells.some(c => c.now < 0)).map(s => s.at.join(' ')) };
      });
      const settled = async what => {
        let n; for (let i = 0; i < 240; i++) { n = await near(); if (!n.waiting && !n.levels && !n.far.length) break; await p.waitForTimeout(500); }
        console.log(`     ${what}: ${n.files} of ${n.of} files within ${n.ring} m and near it, ${Math.round(n.held / 1e6)} of ${Math.round(n.cap / 1e6)} MB`);
        assert.deepEqual([n.whole, n.missing, n.far, n.empty], [false, [], [], []], `${what}: every tile asked for; tiles within the ring that are not in; tiles far off that are; squares with nothing in one of their cells`);
        assert.ok(n.held <= n.cap && n.files && n.gone, `${what}: ${JSON.stringify(n)}`);
      };
      await settled('by the plaza');
      assert.equal(await p.evaluate(() => document.getElementById('load-rest').hidden), false, 'the full profile has no button for the full campus');
      await p.evaluate(() => window.__campus.goto(20, 190, -900, -60, 132, -160)); await settled('at the north end');
      const [seen, exact] = await p.evaluate(async () => {
        const { app, camera } = window.__campus, r = app.canvas.getBoundingClientRect(), at = [r.left + r.width / 2, r.top + r.height / 2]; camera.updateMatrixWorld();
        const told = h => h && { rough: !!h.rough, name: h.object.name, x: h.point.x, y: h.point.y, z: h.point.z, in: app.world.isReady(h.point.x, h.point.z) }, seen = told(app.world.pick(...at)); return [seen, told(await app.world.pickExact(...at))];
      });
      assert.ok(seen?.rough && !seen.in, `the middle of the view far off: ${JSON.stringify(seen)}`); assert.ok(exact && !exact.rough && exact.in, `the same with its tiles: ${JSON.stringify(exact)}`);
      assert.deepEqual(own.problems, [], 'the page reported problems');
    } finally { await own.browser.close(); }
  });
  await beginPart(8);
  await step('the film: a link opens on it, no shot of its library runs into anything, the lamps of its night shot glow, and the haze of a time lapse never jumps', async () => {
    // a page of its own with the phone's loader, which brings in the tiles round each shot
    const own = await open(`${base}?lite=1&quality=low&film=evening`, { width: 390, height: 844, touch: true });
    try {
      const p = own.page;
      await waitFor(p, 'loaded'); await lighten(p, FAR.lite);
      await filmStarts(p);
      assert.equal(await p.evaluate(() => new URL(location.href).searchParams.has('film')), false, 'a reload would start the film again');
      await p.evaluate(() => window.__campus.tools.cinema.stop());
      await p.evaluate(viewTools);
      const haze = await p.evaluate(async () => {
        const { app } = window.__campus, { SHOTS } = await import('./viewer/film-shots.js'), hits = [];
        const { lightInstant } = await import('./viewer/cinema-math.js'), { sunTimes } = await import('./viewer/sun.js'), { CAMPUS } = await import('./viewer/geo.js');
        // the haze goes with the sun, away from it and toward it, by a little in each of 200 steps: 8 of 255 levels at most
        // when this was written; read only when the sky is baked again, it jumped by 27 (sunrise) and 103 (dusk)
        const day = sunTimes(app.time.date, CAMPUS.lat, CAMPUS.lon), sun = { sunrise: +day.sunrise, sunset: +day.sunset };
        for (const [id, s] of Object.entries(SHOTS)) {
          if (s.light.length !== 3) continue;
          const at = k => app.setTime(new Date(lightInstant(s.light, k, sun)), { step: true }); let last = null, most = 0;
          app.look.setLapse(at);
          for (let i = 0; i <= 200; i++) {
            at(i / 200); const c = app.scene.fog.color.clone().convertLinearToSRGB(), t = app.look.haze.tint.value;
            const now = [c.r, c.g, c.b, c.r + t.x, c.g + t.y, c.b + t.z].map(v => v * 255);
            if (last) most = Math.max(most, ...now.map((v, j) => Math.abs(v - last[j])));
            last = now;
          }
          if (!(most > 0 && most <= 16)) hits.push(`${id}: the haze moves by ${most.toFixed(1)} of 255 levels in one step of its time lapse`);
        }
        app.look.setLapse(null);
        return hits;
      });
      assert.deepEqual(haze, []);
      await p.evaluate(drawNothing); // the shots are checked against the collision and the lamps by their places: no picture
      const { hits } = await p.evaluate(async () => {
        const { app, controls, camera, tools } = window.__campus, { SHOTS } = await import('./viewer/film-shots.js'), { shotPose } = await import('./viewer/shot-math.js'), hits = [];
        const left = Object.entries(SHOTS).map(([id, s]) => ({ id, s, at: [0, 0.5, 1].map(k => shotPose(s, k * s.seconds).position) }));
        for (let here = left[0].at[1]; left.length;) { // each time the shot nearest to the last one, so the tiles of an area load once
          const off = left.map(({ at: [, m] }) => Math.hypot(m[0] - here[0], m[2] - here[2]));
          const [{ id, s, at }] = left.splice(off.indexOf(Math.min(...off)), 1), [x, y, z] = here = at[1];
          camera.position.set(x, y + 60, z + 60); controls.target.set(x, y, z); app.invalidate(); // the loader keeps the tiles near the target
          await window.__within(60, () => { for (const [px, , pz] of at) app.world.prioritize(px, pz); return at.every(([px, , pz]) => app.world.isLoaded(px, pz)); });
          const why = await tools.cinema.check({ kind: 'keys', id, ...s });
          if (why) hits.push(`${id}: ${why}`);
          if (id === 'lamps') { // the row of posts along the walk south of the College of Communication and Media
            const g = app.scene.getObjectByName('lamp_glow').geometry.attributes.position; let n = 0;
            for (let i = 0; i < (g?.count ?? 0); i++) if (g.getX(i) > -40 && g.getX(i) < -19 && g.getZ(i) > -60 && g.getZ(i) < 5) n++;
            if (n < 4) hits.push(`lamps: ${n} lamps glow along the walk`);
          }
        }
        return { hits };
      });
      assert.deepEqual(hits, []);
      assert.deepEqual(own.problems, [], 'the page of the film check reported problems');
    } finally { await own.browser.close(); }
  });
  await step('the film of Bloomfield: a link into the town opens on it, it plays the town, and no shot of its library runs into anything', async () => {
    const own = await open(`${base}?lite=1&quality=low&film=evening#v=1&p=bloomfield&m=orbit&c=49.0,160.0,7300.0&t=49.0,45.0,7010.0`, { width: 390, height: 844, touch: true });
    try {
      const p = own.page;
      await filmStarts(p); await p.evaluate(drawNothing);
      await comes(p, 180, 'no shot of the town played', () => window.__campus.tools.cinema.phase === 'playing');
      const hits = await p.evaluate(async () => {
        const { app, tools: { cinema } } = window.__campus, { SHOTS } = await import('./viewer/film-bloomfield.js'), { shotPose } = await import('./viewer/shot-math.js'), hits = [];
        if (app.away !== 'bloomfield') hits.push('the film left the town');
        for (const { shot } of cinema.rows) if (shot.kind === 'keys' && !SHOTS[shot.id]) hits.push(`${shot.id} is not a shot of the town`);
        const told = () => document.getElementById('say').textContent, plays = told(); cinema.stop();
        if (!/plays/.test(plays) || !await window.__within(5, () => /stopped/.test(told()))) hits.push(`a screen reader hears "${plays}", then "${told()}"`);
        for (const [id, s] of Object.entries(SHOTS)) {
          const at = [0, 0.5, 1].map(k => shotPose(s, k * s.seconds).position);
          await window.__within(60, () => { for (const [x, , z] of at) app.world.prioritize(x, z); return at.every(([x, , z]) => app.world.isLoaded(x, z)); });
          const why = await cinema.check({ kind: 'keys', id, ...s }); if (why) hits.push(`${id}: ${why}`);
        }
        return hits;
      });
      assert.deepEqual(hits, []);
      assert.deepEqual(own.problems, [], 'the page of the film check in Bloomfield reported problems');
    } finally { await own.browser.close(); }
  });
} catch (e) {
  failed = true; console.error(`FAIL ${e.stack}`); // the stack names the wait that failed
  if (problems.length) console.error(problems.join('\n'));
}
await browser.close(); server?.close();
process.exit(failed ? 1 : 0);
