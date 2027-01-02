// What the controls of the menu do, the search box, help, toasts, share link
// and the loading display. The optional tools (map, labels, tour, film) load after the
// first view is up, so a problem in one of them cannot stop the viewer.
import * as THREE from 'three';
import { CONTROLS } from './controls.js';
import { createFinder } from './finder.js';
import { createFirstDraw } from './first-draw.js';
import { drawUnderCover } from './first-draw-math.js';
import { kindOf } from './labels-math.js';
import { createMenu } from './menu.js';
import { decodeView, encodeView, lightFor, lightIn } from './permalink.js';
import { followsDate } from './season-math.js';
import { createSkyBar, fmtTime } from './sky-bar.js';
import { createStickHint } from './stick-hint.js';
import { createStroll } from './stroll.js';
import { zonedDate, zonedParts } from './sun.js';
import { detailWords, downloadOf } from './near-math.js';
import { bring } from './fetching.js';
import { createRide } from './ride-host.js';
import { bringAhead } from './ahead.js';

const $ = id => document.getElementById(id);
const pad = n => String(n).padStart(2, '0');
const WRITTEN = 'campus-address'; // sessionStorage: the address this tab wrote last, so that a reload is told from a link that somebody sent
const MONTCLAIR = { name: 'Montclair campus', kind: 'campus' }, BLOOMFIELD = { name: 'Bloomfield campus', kind: 'campus' }; // the search's way to the other campus (bloomfield.js)
const HINT = { keyboard: 'Click to look · W A S D to move', touch: 'Left thumb moves · right thumb looks', gamepad: 'Left stick moves · right stick looks' }; // once on each device, at the first walk or flight

export function createUI(app) {
  const { camera, controls, canvas } = app;
  const tools = {}; // name -> module API, filled by loadTools()
  const start0 = decodeView(location.hash);
  const reloaded = (() => { try { return sessionStorage.getItem(WRITTEN) === location.hash; } catch { return false; } })();

  // ---- toast ----
  let toastTimer = 0;
  function toast(text, ms = 3200) {
    const el = $('toast'); el.textContent = text; el.hidden = !text;
    clearTimeout(toastTimer); if (text && ms) toastTimer = setTimeout(() => { el.hidden = true; }, ms);
  }
  app.on('toast', ({ text, hold, ends }) => { if (!ends || $('toast').textContent === ends) toast(text, hold ? 0 : undefined); });
  app.on('say', ({ text }) => { $('say').textContent = ''; requestAnimationFrame(() => { $('say').textContent = text; }); });
  // a film hides the controls and with them the focus: say that it plays, and give the focus back after it
  let beforeFilm = null;
  app.on('cinema', ({ running }) => {
    app.say(running ? 'The film plays. Any key stops it.' : 'The film has stopped.');
    if (running) beforeFilm = document.activeElement; else { if (document.activeElement === document.body) beforeFilm?.focus({ preventScroll: true, focusVisible: false }); beforeFilm = null; }
  });

  // ---- what each control of the menu does, by its id in controls.js ----
  const FIGURES = CONTROLS.filter(c => c.part === 'figure').map(c => c.id); // the first: no figure, one's own eyes
  const figure = () => (app.state.view === 'first' ? FIGURES[0] : app.walker), showFigure = () => { for (const id of FIGURES) menu.set(id, id === figure()); };
  /** Walk or fly as one of the figures, or see with one's own eyes. */
  function be(id) { if (id === FIGURES[0]) app.setView('first'); else { app.wear(id); app.setView('third'); } if (app.state.mode === 'orbit') app.setMode('walk'); }
  /** The trip to a place; to where its walks begin for one who is there. */
  const travel = id => { if (app.travelling) return; if ((app.away ?? 'montclair') !== id) (id === 'bloomfield' ? app.toBloomfield() : app.toMontclair()); else if (app.state.mode === 'walk') app.player.respawn(); else app.walkIn(); };
  const startStop = tool => { if (tool?.running) tool.stop(); else tool?.start(); };
  const menu = createMenu(app, {
    orbit: () => (app.state.mode === 'orbit' ? app.overview() : app.setMode('orbit')), fly: () => app.setMode('fly'), walk: () => app.setMode('walk'),
    ...Object.fromEntries(FIGURES.map(id => [id, () => be(id)])),
    figure: () => { if (app.state.mode !== 'orbit') be(FIGURES[(FIGURES.indexOf(figure()) + 1) % FIGURES.length]); else toast('The characters walk and fly'); },
    montclair: () => travel('montclair'), bloomfield: () => travel('bloomfield'),
    weather: () => sky.setOpen(true),
    locate: () => app.follow.toggle(),
    way: () => setPage('way'), trains: () => setPage('trains'),
    earlier: () => sky.nudge(-15), later: () => sky.nudge(15), sky: e => sky.next(e.shiftKey && app.state.mode === 'orbit' ? -1 : 1), // Shift is the run key in walk and fly
    names: () => tools.labels?.setVisible(!tools.labels.visible), map: () => tools.hud?.setMap(!tools.hud.map),
    // tour and film take the view when they start (app.view), which stops the other
    tour: () => startStop(tools.tour), film: () => startStop(tools.cinema),
    link: share, overview: () => app.overview(), top: () => app.topView(),
    help: () => { const d = $('help-dialog'); if (d.open) d.close(); else { d.showModal(); d.scrollTop = 0; } }, // the focus goes to Close, at the foot
    find: () => { if (document.pointerLockElement) document.exitPointerLock(); toSearch(); },
    fullscreen: () => fullscreen(), info: () => setInfo(info.hidden),
  }, c => { if (!c.stays) setMenu(false); });
  app.on('trains', ({ soon }) => { menu.button('trains').disabled = !soon; }); menu.button('trains').disabled = true; // until the next one is known

  // ---- loading: the overlay covers the model until the tiles the first view shows are in and drawn, says so when no
  // data arrives, and stays up behind the error card when the campus cannot open. The bar is the first batch's bytes
  // (to a quarter), then the bytes of the tiles in view. ----
  // viaKeys: Tab moves the focus, or a key presses in the menu. Only then a control has its ring (style.css, html.by-tab) and keeps the focus.
  // Else the view has it: a click gives it back, and so does a key that moves the walker or the flight, so that Space jumps and presses nothing
  const page = document.documentElement, CONTROL = 'button, summary, a, input[type=checkbox]';
  let viaKeys = page.classList.contains('by-tab'), byHand = false; // byHand: a pointer makes the next click, not a screen reader
  const byKeys = on => { viaKeys = on; page.classList.toggle('by-tab', on); }, toView = () => canvas.focus({ preventScroll: true });
  const moves = e => app.state.mode !== 'orbit' && !e.ctrlKey && !e.altKey && !e.metaKey && /^(Key[WASD]|Arrow)/.test(e.code);
  const holds = also => { const at = document.activeElement; return !!at?.matches(CONTROL + also) && !at.closest('#card-view'); };
  addEventListener('keydown', e => { byHand = false; if (e.key === 'Tab' || !moves(e) && e.target.closest?.('#menu button')) byKeys(true); }, true);
  addEventListener('pointerdown', () => { byKeys(false); byHand = true; }, true);
  addEventListener('click', () => { if (byHand && holds(', [role=application]')) toView(); byHand = false; });
  addEventListener('change', e => { if (!viaKeys && e.target.matches('select')) toView(); });
  addEventListener('close', () => { if (!viaKeys && holds('')) toView(); }, true); // a dialog gives the focus back to the button that opened it
  document.addEventListener('keydown', e => { if (moves(e) && !e.defaultPrevented && holds(e.code.startsWith('Key') ? ', input[type=range]' : '')) { byKeys(false); toView(); } });
  // start: a visit with no shared view begins with the choice between the two places (index.html sets the class). The choice, `asked` ('walk' or
  // 'bloomfield'), starts the loading and holds until the overlay lifts; `goal`: the building that the search on the card found, in that place
  let asked = window.campusAsked ?? null, goal = window.campusGoal ?? null; const start = page.classList.contains('start'); let choosing = start && !asked; if (goal) $('load').dataset.stop = goal.name; // choosing: the card is up, and the search stands on it
  // place: the choice on the card. Until it is made only what both places need is loaded (world.js load)
  let decide = null; const place = start0?.place ? 'bloomfield' : start && !asked ? new Promise(r => { decide = r; }) : asked;
  const load = $('load'), STALL_MS = 15000, FADE_MS = 450; // FADE_MS: the #load opacity transition in style.css (shorter with reduced motion)
  let lastBytes = -1, lastBytesAt = 0, stallTimer = 0, liftTimer = 0, waiting = false, opens = false; // opens: the link that opens the page leads to a town, which loads under the overlay
  // what the first view still waits for, reckoned ten times a second at the most: frames and bytes come far oftener, and it goes over every square
  let viewIs = null, viewAt = -Infinity;
  const viewNow = () => { const now = performance.now(); if (now - viewAt > 100) { viewIs = app.world.viewState(); viewAt = now; } return viewIs; };
  function loadText(text) { if ($('load-text').textContent !== text) $('load-text').textContent = text; }
  function watchStall() {
    clearInterval(stallTimer);
    stallTimer = setInterval(() => {
      const quiet = performance.now() - lastBytesAt;
      if (quiet < STALL_MS || decide) return;
      // once the first tiles are in there is a campus to show: the rest keeps loading into it
      if (waiting && !opens) uncover();
      else loadText('Slow connection…');
    }, 1000);
  }
  // nothing is drawn under the overlay (app.covered), and what it hides takes no focus
  function cover(on) {
    app.covered = on; app.emit('cover', on);
    for (const el of document.body.children) if (!['load', 'error', 'toast', 'say'].includes(el.id)) el.inert = on || el.id === 'menu' && el.hidden;
  }
  function uncover() { if (app.covered) { cover(false); if (ride?.playing) ride.brake(); app.invalidate(); } } // the train brakes while the first picture is drawn
  // the train (ride-host.js) runs over the loading screen from the choice until the view can be used
  let ride = null, landed; const there = new Promise(r => { landed = r; }); // there: the first view has nothing over it
  async function board() { if (ride && await ride.ready && app.covered) ride?.play(); }
  function leave() { ride?.end(); ride = null; }
  /** A train in the light of the place: one that was made for the other half of the day goes while nobody sees it, and the clouds follow. */
  function suit() {
    if (!ride || !ride.playing && ride.dark !== app.sun.elevation < 0) { leave(); ride = createRide(app, { box: load }); }
    ride.ready.then(ok => { if (ok) ride?.relight(app.weather.state.s.cover); });
  }
  app.on('weather', () => { if (ride && app.covered) suit(); });
  async function lift() {
    waiting = false; asked = null; clearInterval(stallTimer);
    const clear = ride?.playing && !ride.calm; if (ride?.playing) { // clear: the train has left nothing over the view
      load.classList.add('open'); await ride?.arrive(); app.firstRide = await ride?.stats(); }
    if (load.contains(document.activeElement)) toView(); // from the loading words or a credit link
    load.classList.add('lift'); landed();
    // hidden on a timer of the fade's length: a tab that is not in front runs CSS transitions late
    clearTimeout(liftTimer); liftTimer = setTimeout(() => { load.hidden = true; ride?.keep(); ride = null; }, clear ? 0 : FADE_MS);
    foldCreditLater();
  }
  cover(true); lastBytesAt = performance.now(); watchStall(); // the manifest itself may not arrive
  function showLoad(f) {
    $('load-bar').value = f;
    if (performance.now() - lastBytesAt < STALL_MS) loadText(f < 1 ? `Loading… ${Math.round(f * 100)}%` : 'Almost there…');
  }
  function showView() { if (waiting && !opens && asked !== 'walk') { const v = viewNow(); showLoad(0.25 + 0.75 * (v.total ? v.loaded / v.total : 1)); } }
  app.on('drawn', () => { if (waiting) lift(); });
  // the overlay is opaque, so no frame is drawn under it until the ground is in, and for a shared view the squares round it
  // (the first batch, scene:ready), and the trees have their pictures: then one draw, and it lifts on that. A walk or fly view waits for nothing else: a
  // square not in yet shows the land-coloured floor under the campus (world.js) until a level of it, then its full
  // tiles, land. A view from above shows the whole campus, so it waits until it is settled (every square in view stands,
  // or has settled after its retries, or data saver paused). Walking lifts it as soon as the walker stands (walkNow).
  // The opening view shows the town round the campus (the tiles with no square), so it waits for that too, in or settled
  // after its retries (on lite the ground's light stand-in and the houses). In another place the campus is held, and the cover of the trip there has waited for its squares.
  const drawn = drawUnderCover(app, createFirstDraw(app));
  const settled = () => !!app.away || app.world.paused || viewNow().ready && (start0 || app.townIn());
  // a walker who has no ground yet, or whose walk has not begun, has no view: the camera is still where the view from above or the start left it
  const standing = () => app.state.mode === 'walk' ? app.player.placed : asked !== 'walk';
  app.on('frame', () => { if (waiting && !opens && app.covered && standing() && (app.state.mode !== 'orbit' || settled()) && app.treesIn() && drawn()) uncover(); });
  app.on('travel', () => { opens = false; });
  app.on('mode', ({ mode }) => { if (opens && mode === 'walk' && app.covered && ride?.playing) ride.brake(); }); // Bloomfield: the train brakes beside the last steps
  app.on('town:bytes', ({ share }) => { lastBytesAt = performance.now(); if (opens) showLoad(share); });
  // a level or the light town on its way counts from its first bytes: on a slow line a file takes longer than STALL_MS
  app.on('bytes', () => { lastBytesAt = performance.now(); });
  // A level that failed can settle and move the bar, but only one that is in counts as new data.
  app.on('level', ({ square, level }) => { if (square.files[level - 1].root) lastBytesAt = performance.now(); showView(); });
  app.on('progress', p => {
    if (p.loaded !== lastBytes) { lastBytes = p.loaded; lastBytesAt = performance.now(); }
    const first = p.first ? Math.min(1, p.loaded / p.first) : 0;
    if (!opens && (!app.state.ready || waiting && asked === 'walk')) showLoad(asked === 'walk' ? first : first / 4); // a walk waits for the first batch alone
    if (!app.state.ready) return;
    showView();
    const { profile, whole, paused, fuller } = app.world, rest = detailWords({ lite: profile === 'lite', whole, paused, share: p.loaded / p.total, left: downloadOf(p.total - p.loaded + fuller), done: p.tiles >= p.count });
    offerRest(rest);
  });
  // the date of the model that is shown: the campus's from its manifest, another place's its own (away.js)
  let campusModel = '';
  const dated = () => { const day = app.modelDate ?? campusModel; $('model-updated').textContent = day ? `Model updated ${day}` : ''; };
  app.on('away', dated);
  app.on('scene:start', ({ manifest }) => {
    if (asked === 'walk') app.world.startIn(goal); // the walk's squares ahead of the view from above
    if (asked === 'bloomfield') toTown(); // tapped before this script was in
    clearTimeout(liftTimer); load.hidden = false; load.classList.remove('lift', 'failed', 'open'); $('error').hidden = true; $('load-bar').value = 0;
    lastBytes = -1; lastBytesAt = performance.now(); waiting = false; cover(true); watchStall();
    // the newest source model's date only ("November 30, 2026"); `exported` is the site build's time, which every deploy moves
    const saved = Object.values(manifest.sources ?? {}).map(s => String(s.saved ?? '').split(', ').slice(0, 2).join(', ')).filter(d => Date.parse(d));
    const day = saved.sort((a, b) => Date.parse(b) - Date.parse(a))[0];
    campusModel = day ?? ''; dated();
  });
  app.on('scene:ready', () => {
    // a user who picked a mode or a tool while the campus loaded (on a phone: Walk, then My location) keeps it;
    // the start view's pose and mode would switch modes and stop what they started; its time and labels still apply
    const chose = app.state.mode !== 'orbit' || app.view.owner !== null;
    if (chose || start0) asked = null;
    if (chose) applyView(start0, { pose: false });
    else if (start0?.place) { jump(app.overviewPose()); applyView(start0, { opens: true, own: reloaded }); opens = !!app.travelling; } // what it shows when the town does not come
    else if (!applyView(start0, { own: reloaded })) jump(app.arrivalPose());
    if (opens) there.then(loadTools); else app.hold.run(loadTools); // in Bloomfield the pictures of the ground come at once, and the labels and the small map after the doors
    waiting = true; viewAt = -Infinity; // the overlay lifts on a drawn frame of that view once its tiles are in
    // Walk was tapped while the start squares loaded: what the first view does without (app.hold) waits until the
    // walker stands; any other view needs it now
    if (asked === 'walk') walkNow(); else app.hold.open();
  });
  app.on('scene:complete', () => { if (app.world.whole) offerRest(null); });
  let rests = null; // what is left to load of the campus (detailWords); in the town it is what data saver holds back
  function offerRest(campus = rests) {
    rests = campus; const town = app.away ? app.townRest() : null, b = $('load-rest');
    const now = app.away ? town && detailWords({ lite: app.world.profile === 'lite', whole: town.whole, paused: !town.whole, share: town.share, left: downloadOf(town.left), done: false, what: 'town' }) : rests;
    b.hidden = !now; if (now) { b.textContent = now.text; b.disabled = now.busy; }
  }
  for (const event of ['away', 'ground', 'town:complete']) app.on(event, () => offerRest());
  // a phone can run out of graphics memory; say so instead of leaving a frozen picture
  let lost = false;
  canvas.addEventListener('webglcontextlost', e => {
    e.preventDefault(); lost = true; $('error').hidden = false; $('error-title').textContent = 'Out of graphics memory';
    $('error-text').textContent = 'Reload with less detail.';
    $('retry').onclick = () => { const u = new URL(location.href); u.searchParams.set('lite', '1'); u.searchParams.set('quality', 'low'); location.href = u; };
  });
  // the browser gave the context back (look.js bakes the sky light again): the view works, so the message goes
  canvas.addEventListener('webglcontextrestored', () => { if (lost) { lost = false; $('error').hidden = true; $('retry').onclick = () => app.load({ place }); } });
  app.on('scene:error', ({ error }) => {
    clearInterval(stallTimer); leave(); load.classList.add('failed'); loadText('The campus did not open.'); $('error').hidden = false; $('error-text').textContent = String(error.message || error); });
  const missed = () => toast('Part of the map did not load. Trying again…');
  app.on('tile:error', ({ tile }) => { if (tile.fails === 1) missed(); }); app.on('town:missed', missed);
  $('retry').onclick = () => app.load({ place });
  $('load-rest').onclick = () => {
    if (app.away) { app.loadTown(); offerRest(); return; }
    if (app.world.profile === 'full' || !app.world.paused) app.world.loadAll();
    app.world.resume(); // data saver held the rest back
  };

  // through flyTo, so a camera move in progress is cancelled and cannot overwrite the pose on the next frame
  function jump(pose) { app.flyTo(pose, { duration: 0 }); }

  // ---- welcome: a visit with no shared link begins with the two places, each by its picture, and the search, under the crest and the name of
  // the loading screen, which stay where they are. Nothing of either place loads until the visitor chooses; then the train comes ----
  const welcome = $('welcome'), box = $('search');
  // the start card gives the time and the weather of now, and after dark offers the day; the menu's line gives those that the view shows
  function tellSky() {
    const { live, date } = app.time, p = zonedParts(date), r = app.weatherNow.on ? app.weatherNow.report : null, what = r ? `${r.words}${r.temp === null ? '' : ` · ${r.temp} °F`}` : live && app.weatherNow.on ? '' : app.weather.name; // on with no report yet: nothing is known of the sky
    const line = [fmtTime(p.hour, p.minute), what].filter(Boolean).join(' · ').replace(/ (?=[ap]m|°F)/g, '\u00a0'); // no line starts with "pm" or "°F"
    $('welcome-now').textContent = live ? line : ''; $('welcome-now').hidden = !live;
    $('welcome-day').hidden = !(live && app.sun.elevation < 0);
    const sky = menu.button('weather'); sky.lastChild.textContent = line; sky.setAttribute('aria-label', `Time and weather: ${line}`); sky.classList.toggle('night', app.sun.elevation < 0);
  }
  app.on('sun', tellSky); app.on('weather:now', tellSky); app.on('weather', tellSky);
  $('welcome-day').onclick = () => { window.campusDay = true; delete document.documentElement.dataset.dark; app.resetTime(); if (ride) suit(); $('welcome-walk').focus({ preventScroll: true }); }; // the button has gone
  // Walk works once the start squares are in (scene:ready); a tap before that shows the loading bar and starts by itself
  function walkNow() {
    if (!waiting) { app.walkIn().finally(app.hold.open); return; }
    // still under the overlay: straight to eye level at the plaza, while the train brakes, then it lifts on the first frame of the walker
    app.world.startIn(goal).then(() => { if (ride?.playing) ride.brake(); return goal ? app.arriveAt(goal) : app.walkIn({ glide: false }); }).then(() => { asked = null; if (waiting && app.state.mode === 'walk') uncover(); app.invalidate(); }).finally(app.hold.open); // another mode chosen meanwhile ends the walk: then its view lifts the cover
  }
  /** Bloomfield chosen on the card, or a place there: the page opens there, and the train runs over its cover. */
  function toTown() { opens = true; const at = goal; app.toBloomfield(at ? { opens, at, stand: () => app.arriveAt(at) } : { opens }); }
  const toSearch = () => { if (choosing) { box.focus(); findHere(); return; } if (narrow.matches) setMenu(true); box.focus(); box.select(); };
  /** A choice on the card: `walk` or `bloomfield`, and there the building `found`. From here the loading bar and the train are what the visitor sees. */
  function enter(way, found = null) {
    leaveSearch(); choosing = false; box.placeholder = box.dataset.words ?? box.placeholder; layout();
    goal = window.campusGoal = found; load.dataset.stop = found?.name ?? (way === 'walk' ? 'Montclair' : 'Bloomfield');
    asked = window.campusAsked = page.dataset.chosen = way; lastBytesAt = performance.now(); showLoad(0); welcome.hidden = true; decide?.(way); decide = null; board();
    $('load-text').focus({ preventScroll: true });
    if (way === 'bloomfield') toTown(); else app.world.startIn(goal); // the walk begins at scene:ready
  }
  for (const way of ['walk', 'bloomfield']) $(`welcome-${way}`).onclick = () => enter(way);
  for (const b of ['welcome-bloomfield', 'do-bloomfield']) for (const type of ['pointerenter', 'focus']) $(b).addEventListener(type, () => app.expectBloomfield(), { once: true });
  const showPlace = place => { for (const { id, words } of CONTROLS.filter(c => c.part === 'place')) { const here = (place ?? 'montclair') === id; menu.set(id, here); if (here) { $('menu-name').textContent = words; menu.button(id).lastChild.append(back); } } };
  // on the picture of the place one is in, once one has left the start of its walks: the way back there
  const back = Object.assign(document.createElement('small'), { textContent: 'Back to the start' }), START_M = 40;
  const showBack = () => { const s = app.spawn(), { x, z } = app.player.position; back.hidden = !s || app.state.mode === 'walk' && Math.hypot(x - s.x, z - s.z) < START_M; };
  showPlace(app.away); app.on('away', ({ place }) => showPlace(place));
  if (start && !asked && document.activeElement === document.body) welcome.focus({ preventScroll: true }); // Tab leads to the two places

  // ---- modes ----
  app.on('walker', showFigure);
  app.on('mode', ({ mode }) => {
    for (const id of ['orbit', 'fly', 'walk']) menu.set(id, id === mode);
    showFigure(); $('flight-controls').hidden = mode !== 'fly'; document.body.dataset.mode = mode;
  });
  // the first walk or flight on this device says once how to move, in the words of its own controls
  app.on('mode', ({ mode }) => {
    if (mode === 'orbit') return;
    try { if (localStorage.getItem('campus-walk-hint') === '1') return; localStorage.setItem('campus-walk-hint', '1'); } catch { return; }
    const kind = matchMedia('(pointer: coarse)').matches ? 'touch' : app.input.kind;
    there.then(() => toast([goal?.name, HINT[kind] ?? HINT.keyboard].filter(Boolean).join(' · '), 7000)); // long enough to read after the glide down
  });
  // the first jump of a character on this device says once that a second press opens the wings (player.js)
  const offJump = app.on('jump', () => {
    if (app.state.view !== 'third') return; offJump();
    try { if (localStorage.getItem('campus-wings-hint') === '1') return; localStorage.setItem('campus-wings-hint', '1'); } catch { return; }
    toast('Jump again in the air to glide', 5000);
  });
  const showSpeed = speed => { $('speed-label').textContent = `${Math.round(speed * 2.237)} mph`; }; // the wheel goes past both ends of the slider
  $('speed').oninput = () => { app.player.flySpeed = +$('speed').value; showSpeed(app.player.flySpeed); };
  app.on('player:speed', ({ speed }) => { $('speed').value = Math.round(speed); showSpeed(speed); });
  // double-click in orbit mode: centre the orbit on that spot
  let taps = 0; const over = () => { taps++; }; app.on('fly', over); for (const type of ['pointerdown', 'wheel', 'touchstart']) canvas.addEventListener(type, over, { passive: true }); // a newer touch or move of the view: the tap that still waits for its ground is void
  canvas.addEventListener('dblclick', async e => {
    if (app.state.mode !== 'orbit') return;
    const my = ++taps, hit = await app.world.pickSure(e.clientX, e.clientY); if (my !== taps || app.state.mode !== 'orbit') return; // the last tap counts
    if (hit === false) app.player.sayMissing(); if (!hit) return;
    const offset = camera.position.clone().sub(controls.target).multiplyScalar(0.6);
    app.flyTo({ position: hit.point.clone().add(offset), target: hit.point }, { duration: 0.9, lift: 0 });
  });

  // ---- quality and stats ----
  $('quality').onchange = e => app.setQuality(e.target.value);
  app.on('quality', ({ name }) => { $('quality').value = name; });
  app.on('stats', ({ fps, triangles, scale }) => {
    const res = scale < 0.99 ? ` · ${Math.round(scale * 100)}% resolution while moving` : '';
    $('performance').textContent = `${fps ? `${fps} fps` : 'idle'} · ${(triangles / 1e6).toFixed(1)} M triangles${res}`;
  });

  // ---- sun and weather: the line under the place's name opens the bar (viewer/sky-bar.js), and the button at the bottom closes it too ----
  const sky = createSkyBar(app, {
    toast,
    home: () => { if (!viaKeys) toView(); else call.focus(); },
    opened(bar) {
      if (viaKeys) $('sun-time').focus({ preventScroll: true });
      const a = bar.getBoundingClientRect(), c = $('credit').getBoundingClientRect(); // on a low or a narrow screen they ask for the same place: the credit folds into its button
      if (c.width && a.left < c.right && c.left < a.right && a.top < c.bottom && c.top < a.bottom) foldCredit();
    },
  });

  // ---- search ----
  const finder = app.finder = createFinder(app);
  const list = $('search-results'); let results = [], cursor = -1, note = '';
  const TOWN_NAMES = { montclair: 'Montclair', bloomfield: 'Bloomfield' };
  const here = r => (r.map ?? null) === (app.away ?? null); // a way can be shown only in the place that is on screen
  /** The place on screen and the other one, each together; the one with the best result first. */
  const grouped = found => found.length ? [...found.filter(r => here(r) === here(found[0])), ...found.filter(r => here(r) !== here(found[0]))] : found;
  function renderResults() {
    list.textContent = '';
    const say = (cls, words) => { const li = document.createElement('li'); li.className = cls; li.setAttribute('role', 'presentation'); li.textContent = words; li.onmousedown = e => e.preventDefault(); list.append(li); };
    if (note) say('search-note', note);
    results.forEach((r, i) => {
      const { place, map } = r, town = TOWN_NAMES[map ?? 'montclair'], local = here(r);
      if (!choosing && (i ? here(results[i - 1]) !== local : !local)) say('search-town', town);
      const li = document.createElement('li'); li.id = `search-option-${i}`; li.setAttribute('role', 'option'); li.setAttribute('aria-selected', i === cursor);
      const name = document.createElement('span'); name.textContent = place.name;
      // on the start card the two places are mixed and each row says its town; else the other place stands under its name
      const kind = document.createElement('small'); kind.textContent = [place.what ?? kindOf(place), place.kind === 'campus' ? '' : choosing ? place.where ?? town : place.where === town ? '' : place.where ?? ''].filter(Boolean).join(', ');
      // what the row does, in a word; in this place the second button only looks at it
      const act = (words, show) => {
        const b = document.createElement('button'); b.type = 'button'; b.tabIndex = -1; b.className = show ? 'result-other' : 'result-go'; b.textContent = words;
        b.setAttribute('aria-label', `${words}: ${place.name}`);
        b.onclick = e => { e.stopPropagation(); choose(i, show); }; return b;
      };
      if (choosing) li.append(name, kind); else { name.append(kind); li.append(name); }
      if (place.kind !== 'campus' && !choosing) { if (local) li.append(act('Show', true), act('Directions', false)); else li.append(act('Show', true)); }
      // select on a finished tap or click, so a swipe that starts on a result scrolls the list instead;
      // holding mousedown keeps focus in the box so the list is not closed before the click lands
      li.onmousedown = e => e.preventDefault(); li.onclick = () => choose(i);
      list.append(li);
    });
    const open = results.length > 0 || !!note;
    list.hidden = !open; box.setAttribute('aria-expanded', open);
    if (open && cursor >= 0) box.setAttribute('aria-activedescendant', `search-option-${cursor}`); else box.removeAttribute('aria-activedescendant');
  }
  function choose(i, show = false) {
    const r = results[i]; if (!r) return;
    if (choosing) { enterAt(r); return; }
    closeResults(); box.value = r.place.name; box.blur(); setMenu(false);
    if (r.place === BLOOMFIELD) { app.toBloomfield(); return; }
    if (r.place === MONTCLAIR) { app.toMontclair(); return; }
    if (here(r) && !show) { app.walkTo(r.place); return; } // directions, which name the place themselves
    if (!tools.labels?.visible) toast(r.place.name);
    app.goToFound(r.place, { map: r.map });
  }
  function closeResults() { results = []; cursor = -1; note = ''; renderResults(); }
  // ---- the search on the start card: the same box and list, for both places. A place that is chosen starts the train ----
  let hasty = !!window.campusHasty, opened = false, named = false, tried = false; // hasty: Enter was pressed before the names were in; opened: the browser's way back closes the search; named: the campus's names are in; tried: the other files are in, or did not come, and then the names that are here do
  /** The list under the box on the card: what fits the words, or with none typed every building of both places. */
  function listHere(came = finder.ready) {
    const typed = !!box.value.trim(); ({ results, note } = typed ? finder.find(box.value, { more: [MONTCLAIR, BLOOMFIELD] }) : { results: finder.all(), note: '' });
    if (note && !(came && named)) note = ''; // the names are still on their way
    cursor = typed && results.length && !note ? 0 : -1; if (note) app.say(note); renderResults();
    if (hasty && cursor >= 0 && (finder.ready || tried) && named) { hasty = false; choose(cursor); }
  }
  function findHere() {
    if (!opened) { opened = true; history.pushState({ finding: true }, ''); }
    load.classList.add('finding'); finder.load().then(() => { tried = true; if (choosing && load.classList.contains('finding')) listHere(true); }); listHere();
  }
  /** Back to the two pictures; `gone`: the browser has gone back already. */
  function leaveSearch(gone = false) {
    if (!load.classList.contains('finding') && !opened) return;
    load.classList.remove('finding'); hasty = false; box.value = ''; closeResults(); box.blur(); if (opened && !gone) history.back(); opened = false;
    if (choosing) welcome.focus({ preventScroll: true });
  }
  /** Off to what was found. A room is reached through the front of its building. */
  function enterAt({ place, map }) {
    const way = map || place === BLOOMFIELD ? 'bloomfield' : 'walk'; if (place === BLOOMFIELD || place === MONTCLAIR) { enter(way); return; }
    const hall = place.kind === 'room' ? app.places.find(p => p.kind === 'building' && p.name === place.building) ?? { name: place.building, kind: 'building', x: place.x, z: place.z, r: 20, tags: {} } : place;
    enter(way, hall); there.then(() => toast(hall.name)); if (hall !== place) there.then(() => app.walkTo(place));
  }
  if (choosing) {
    $('welcome-back').onclick = () => leaveSearch(); addEventListener('popstate', () => { if (choosing) leaveSearch(true); });
    app.on('places', () => { named = true; if (choosing && load.classList.contains('finding')) listHere(); });
    box.onclick = () => { if (choosing && !load.classList.contains('finding')) findHere(); };
  }
  box.oninput = () => {
    if (choosing) { hasty = false; findHere(); return; }
    const other = app.away ? MONTCLAIR : BLOOMFIELD;
    ({ results, note } = finder.find(box.value, { more: [other] }));
    results = grouped(results.map(r => (r.place === other ? { ...r, map: app.away ? null : 'bloomfield' } : r)));
    cursor = results.length && !note ? 0 : -1; // guesses are not chosen by Enter alone
    if (note) app.say(note);
    renderResults();
  };
  app.on('away', () => { box.value = ''; closeResults(); }); // the names there are others
  // the box names the place that is chosen now, however it was chosen: a result, a name on the view, a way from a link
  const chosen = name => { if (document.activeElement !== box) box.value = name; };
  let wished = null;
  app.on('place', ({ place }) => chosen(place.name));
  app.on('way', ({ name, ended }) => { if (name && (name !== wished || !box.value && app.route.wish?.map === (app.away ?? null))) chosen(name); if (ended && box.value === wished) chosen(''); wished = name; });
  box.onkeydown = e => {
    if (choosing) {
      if (e.key === 'Escape') { leaveSearch(); e.preventDefault(); return; }
      if (!load.classList.contains('finding')) { if (e.key === 'Enter' || e.key === 'ArrowDown') { findHere(); e.preventDefault(); } return; }
      if (e.key === 'Enter' && !((finder.ready || tried) && named)) { hasty = true; e.preventDefault(); return; }
    }
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { if (results.length) { cursor = e.key === 'ArrowDown' ? (cursor + 1) % results.length : (cursor > 0 ? cursor : results.length) - 1; renderResults(); } e.preventDefault(); }
    else if (e.key === 'Enter') { choose(cursor, e.shiftKey); e.preventDefault(); }
    else if (e.key === 'Escape') { box.value = ''; closeResults(); box.blur(); }
  };
  // close a moment after focus leaves, so a tap that moved focus still reaches its result
  box.onblur = () => setTimeout(() => { if (choosing || document.activeElement === box) return; card.classList.remove('finding'); if (!list.hidden) closeResults(); }, 200);
  // a box that names a place is typed over, not into: the click that gives it the focus leaves all of the name chosen
  let fresh = false;
  box.onmouseup = e => { if (fresh) e.preventDefault(); fresh = false; };
  box.onfocus = () => { if (choosing) { finder.load(); return; } fresh = true; box.select(); card.classList.toggle('finding', card.contains(box)); finder.load().then(() => { if (document.activeElement === box && box.value) box.oninput(); }); if (box.value) box.oninput(); };

  // ---- share link and permalink ----
  function currentView() {
    const p = app.time.live ? null : zonedParts(app.time.date), time = p && `${p.year}-${pad(p.month)}-${pad(p.day)}T${pad(p.hour)}:${pad(p.minute)}`;
    const target = app.state.mode === 'orbit' ? controls.target : camera.getWorldDirection(new THREE.Vector3()).multiplyScalar(20).add(camera.position);
    // in walk mode the link holds the walker's eye, not the third-person camera behind them
    const eye = app.state.mode === 'walk' && app.player.placed ? app.player.position.clone().setY(app.player.position.y + 1.65) : camera.position;
    return {
      place: app.away, mode: app.state.mode, position: eye.toArray(), target: target.toArray(), way: app.route?.link(),
      labels: !!tools.labels?.visible, summer: !app.season, ...lightFor(time, app.weather.name, app.weatherNow.on),
    };
  }
  let hashTimer = 0, held = location.hash, wantLabels; // held: the address as the page last wrote or read it; wantLabels: the setting from a link until the labels tool has loaded
  // while the walker stands where follow me put them, the view is the user's real position: the address holds no view,
  // nor while a film plays: its poses and clock are not the user's view (its end restores the view, which writes)
  const unlinkable = () => app.follow?.private || tools.cinema?.running || app.view.owner === 'ride';
  const writeHash = ({ shared = false } = {}) => {
    if (!app.state.ready || app.travelling) return; // the end of a trip writes ('travel')
    if (location.hash !== held) return; // a link just put in the address, whose `hashchange` event is still to come: the old view never goes over it
    const v = currentView(), home = app.arrivalPose();
    // nor at the opening view in the light it opens in, so a reload begins with the choice of the place again; a shared link always holds it
    const own = app.live ? !v.time && !v.weather : app.time.preset && v.weather === 'clear', opening = !shared && !v.way && !app.away && own && v.mode === 'orbit' && camera.position.distanceTo(home.position) < 1 && controls.target.distanceTo(home.target) < 1;
    const link = unlinkable() ? v.way && encodeView({ place: v.place, way: v.way }) : !opening && encodeView(v); // a private view leaves where the way leads
    history.replaceState(null, '', link ? `#${link}` : location.pathname + location.search); held = location.hash;
    try { sessionStorage.setItem(WRITTEN, held); } catch { /* storage is off: a reload begins the way at its start */ }
  };
  const scheduleHash = () => { clearTimeout(hashTimer); hashTimer = setTimeout(writeHash, 700); };
  app.on('way', scheduleHash); app.on('camera', scheduleHash); app.on('sun', scheduleHash); app.on('mode', scheduleHash); app.on('labels', scheduleHash); app.on('weather', scheduleHash); app.on('weather:now', scheduleHash); app.on('season', scheduleHash); app.on('travel', scheduleHash); app.on('cinema', scheduleHash);
  /** The time and the trees of a link (decodeView). As the page opens they are set before the campus loads, so that the first trees are those of its day. False when it holds no time. */
  function applyDay(v) {
    if (typeof v?.summer === 'boolean') { const on = followsDate(new URLSearchParams(location.search).get('season'), v.summer); if (on !== app.season) app.setSeason(on); }
    const m = /^(\d+)-(\d+)-(\d+)T(\d+):(\d+)$/.exec(v?.time ?? ''); if (m) app.setTime(zonedDate({ year: +m[1], month: +m[2], day: +m[3], hour: +m[4], minute: +m[5] })); return !!m;
  }
  /** Apply a decoded share link. `pose: false` applies only its time, weather, trees and labels, keeping the user's mode and camera. False when it set no pose. */
  function applyView(v, { pose = true, opens = false, own = false } = {}) {
    if (!v) return false;
    // its time and its weather are there at once; a view without them opens as it is now (with ?live=0, in the default light)
    const { weather } = lightIn(v), whole = pose && v.position; if (!applyDay(v) && whole) app.openTime();
    if (weather) app.weather.set(weather, { seconds: 0, by: 'link' }); else if (whole) app.openWeather({ seconds: 0 });
    const restore = () => { if (v.way) app.route.restore(v.way, v.place ?? null); };
    if (!pose) { applyLabels(v); restore(); return false; }
    const posed = !!v.position && !!v.target && Math.hypot(...v.position.map((n, i) => n - v.target[i])) >= 0.5;
    // a way that somebody sent begins where it began; a reload keeps the view it had
    if (v.way && !(own && posed)) { fromStart(v, { opens }); restore(); applyLabels(v); return true; }
    if (!posed && !v.place) { restore(); return false; }
    app.openView(posed ? v : { ...v, position: undefined }, { opens });
    restore(); applyLabels(v);
    return true;
  }
  /** On foot where the way of a link began, facing where it leads. A way without a start (follow me) begins where walks there begin. */
  function fromStart({ place = null, way: { from, at } }, { opens }) {
    if (!from) { if ((app.away ?? null) === place) app.walkIn({ glide: false }); else app.openView({ place, mode: 'walk' }, { opens }); return; }
    const [x, y, z] = from, eye = [x, y + 1.65, z], far = Math.hypot(at[0] - x, at[1] - z) > 1;
    app.openView({ place, mode: 'walk', position: eye, target: [far ? at[0] : x, eye[1], far ? at[1] : z - 10] }, { opens });
  }
  function applyLabels(v) {
    if (typeof v.labels !== 'boolean') { wantLabels = undefined; return; } // nor what a link before it asked for
    if (tools.labels) { if (tools.labels.visible !== v.labels) tools.labels.setVisible(v.labels, { keep: false }); wantLabels = undefined; }
    else wantLabels = v.labels;
  }
  // a link put in the address while the start card waits: the page opens anew, at that link
  addEventListener('hashchange', () => { if (decide) { location.reload(); return; } clearTimeout(hashTimer); held = location.hash; applyView(decodeView(location.hash)); });
  async function share() {
    writeHash({ shared: true });
    try { await navigator.clipboard.writeText(location.href); toast('Link copied'); }
    catch { toast('Copy the link from the address bar'); }
  }

  // ---- tools ----
  function loadTools() {
    if (tools.loading) return; tools.loading = true;
    // a tool whose code does not come has a button that is off until it is there; the others do not wait for it
    const load = (name, id, get, factory, then = () => {}) => bring(get, { failed: () => { menu.button(id).disabled = true; } })
      .then(m => { tools[name] = m[factory](app); menu.button(id).disabled = false; then(); app.invalidate(); })
      .catch(e => { console.error(`${name} tool failed to start`, e); menu.button(id).disabled = true; });
    load('hud', 'map', n => (n ? import(`${import.meta.resolve('./hud.js')}?${n}`) : import('./hud.js')), 'createHud', () => menu.set('map', tools.hud.map));
    load('labels', 'names', n => (n ? import(`${import.meta.resolve('./labels.js')}?${n}`) : import('./labels.js')), 'createLabels', () => {
      if (wantLabels !== undefined && tools.labels.visible !== wantLabels) tools.labels.setVisible(wantLabels, { keep: false });
      wantLabels = undefined; menu.set('names', tools.labels.visible);
    });
    load('tour', 'tour', n => (n ? import(`${import.meta.resolve('./tour.js')}?${n}`) : import('./tour.js')), 'createTour', () => opensOn('tour', () => tools.tour.start()));
    load('cinema', 'film', n => (n ? import(`${import.meta.resolve('./cinema.js')}?${n}`) : import('./cinema.js')), 'createCinema', filmReady);
  }
  /** ?film=<programme> (viewer/film-shots.js) opens on the film and ?tour on the tour of the place in the link, once the tool is in and the cover has
   * lifted. The address loses it, so a reload or a link shared later opens the view. */
  function opensOn(name, start) {
    const url = new URL(location.href), value = url.searchParams.get(name); if (value === null) return;
    url.searchParams.delete(name); history.replaceState(null, '', url);
    const off = app.on('drawn', () => { if (!waiting && !app.travelling) { off(); start(value); } }); app.invalidate();
  }
  function filmReady() {
    // the film starts by itself only while nothing else is going on (cinema-math.js idleBlock)
    tools.cinema.watchIdle(() => ({
      ready: app.state.ready, hidden: document.hidden, owner: app.view.owner, route: !!app.route?.current || app.nav?.active,
      search: !!document.activeElement?.matches('input[type=search], input[type=text], textarea') || !list.hidden,
      dialog: !!document.querySelector('dialog[open]') || !$('info').hidden || !welcome.hidden || waiting, sheet: !card.hidden, lowBattery: app.batteryLow,
      away: !!app.away,
    }));
    opensOn('film', programme => tools.cinema.start({ programme }));
  }

  // ---- the card: the button at the bottom calls it, and a press beside it, Esc, a swipe down or the same button sends it away ----
  const narrow = matchMedia('(max-width: 700px), (max-height: 520px)'), card = $('menu'), call = $('menu-call');
  const PAGES = CONTROLS.filter(c => c.opens?.startsWith('menu-')); // what opens in the card's own frame, so that it keeps its size
  function setPage(id) {
    for (const c of PAGES) { $(c.opens).hidden = c.id !== id; menu.set(c.id, c.id === id); }
    $('menu-main').inert = !!id; $('menu-back').hidden = !id; card.dataset.page = id ?? ''; if (id && viaKeys) $('menu-back').focus();
    app.emit('menu:page', { id });
  }
  /** The button shows a cross while it closes something: the card, the start card or the bar for sun and weather. */
  function showCall() {
    const shuts = !card.hidden || sky.open;
    call.classList.toggle('on', shuts); call.setAttribute('aria-expanded', !card.hidden); call.setAttribute('aria-label', shuts ? 'Close' : 'Menu');
  }
  function setMenu(open) {
    if (open === !card.hidden) return;
    const had = card.contains(document.activeElement);
    if (open) { if (card.dataset.page) setPage(null); card.classList.remove('finding'); card.style.translate = ''; } // not as it goes: it leaves as it is
    card.hidden = card.inert = !open; document.body.classList.toggle('menu-open', open);
    if (open) { showBack(); toast(''); sky.setOpen(false); closeInfo(); foldCredit(); if (document.pointerLockElement) document.exitPointerLock(); if (viaKeys) menu.button('weather').focus(); }
    else if (had) (viaKeys ? call : canvas).focus({ preventScroll: true, focusVisible: viaKeys });
    showCall();
  }
  call.onclick = () => { if (sky.open) sky.setOpen(false); else setMenu(card.hidden); };
  $('menu-back').onclick = () => { const from = card.dataset.page; setPage(null); if (viaKeys) menu.button(from).focus(); };
  $('cards-open').addEventListener('click', () => setMenu(false)); $('trains-watch').addEventListener('click', e => { if (e.target.closest('button')) setMenu(false); });
  app.on('sky', showCall);
  canvas.addEventListener('pointerdown', () => setMenu(false));
  addEventListener('keydown', e => {
    if (e.key !== 'Escape' || card.hidden || e.target === box) return;
    if (card.dataset.page) $('menu-back').click(); else setMenu(false); e.stopPropagation();
  }, { capture: true });
  // a swipe down on its head takes the card along; let go a fifth of the way down, or quickly, it leaves
  let swipe = null;
  card.addEventListener('pointerdown', e => { if (e.isPrimary && e.target.closest('#menu-grab, .menu-head')) swipe = { id: e.pointerId, y: e.clientY, at: e.timeStamp, far: 0 }; });
  addEventListener('pointermove', e => { if (e.pointerId !== swipe?.id) return; swipe.far = Math.max(0, e.clientY - swipe.y); if (swipe.far > 8) { card.setPointerCapture(swipe.id); card.style.translate = `0 ${swipe.far}px`; } });
  for (const type of ['pointerup', 'pointercancel']) addEventListener(type, e => {
    if (e.pointerId !== swipe?.id) return;
    const { far, at } = swipe, quick = far > 30 && far / (e.timeStamp - at) > 0.5; swipe = null; // 0.5 pixels a millisecond: a flick
    if (type === 'pointerup' && (quick || far > card.offsetHeight / 5)) setMenu(false); else card.style.translate = '';
  });
  // the search stands alone at the top of a desktop, and in the card on a phone
  function layout() { if (choosing) return; if (narrow.matches) $('menu-go').prepend(document.querySelector('.search')); else $('top').append(document.querySelector('.search')); }
  layout(); narrow.addEventListener('change', layout); if (choosing && load.classList.contains('finding')) findHere(); showCall();

  // ---- the hint of the move stick, while the view is all there is ----
  const busy = () => app.covered || waiting || !!app.view.owner || app.gliding || app.travelling || sky.open || !card.hidden || !welcome.hidden || !$('info').hidden || !!document.querySelector('dialog[open]');
  createStickHint(app, busy); createStroll(app, busy);

  // ---- info: the credits, the position, the drawing stats and notes on the model, from the last line of the card ----
  // The short credit shows on load (a phone: at the top, over the button of the menu) and folds into the card on the first touch of the view, or five seconds
  // after the first view is up (OSMF attribution guidelines, 1.5.2 Interactive maps).
  const info = $('info'), credit = $('credit');
  const foldCredit = () => { credit.hidden = true; };
  // the map shows with its credit: five seconds from the overlay lifting
  function foldCreditLater() { setTimeout(foldCredit, 5000); }
  function setInfo(open) {
    info.hidden = !open; menu.set('info', open);
    if (open) { foldCredit(); if (document.pointerLockElement) document.exitPointerLock(); } // the mouse is for the info now
  }
  function closeInfo() {
    if (info.hidden) return;
    const had = info.contains(document.activeElement);
    setInfo(false);
    if (had) (viaKeys ? call : canvas).focus(); // focus was inside the info that just closed
  }
  $('info-close').onclick = closeInfo;
  // Escape with the info open closes only the info: captured first, so the tour does not also see it
  addEventListener('keydown', e => { if (e.key === 'Escape' && !info.hidden) { closeInfo(); e.stopPropagation(); } }, { capture: true });
  // scroll keys with focus in the info scroll it (the browser's default) and do not reach fly or walk movement
  const SCROLL_KEYS = new Set(['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'PageUp', 'PageDown', 'Home', 'End', 'Space']);
  addEventListener('keydown', e => { if (SCROLL_KEYS.has(e.code) && info.contains(document.activeElement)) e.stopPropagation(); }, { capture: true });
  document.addEventListener('pointerdown', e => { if (!info.contains(e.target) && !menu.button('info').contains(e.target)) closeInfo(); }, true);
  canvas.addEventListener('pointerdown', foldCredit, { once: true });
  canvas.addEventListener('wheel', foldCredit, { once: true, passive: true });

  // ---- full screen ----
  const root = document.documentElement;
  const canFull = !!(root.requestFullscreen || root.webkitRequestFullscreen) && (document.fullscreenEnabled ?? document.webkitFullscreenEnabled ?? true);
  const isFull = () => !!(document.fullscreenElement || document.webkitFullscreenElement) || document.body.classList.contains('immersive');
  function showFull() { app.emit('fullscreen', { on: isFull() }); $('immersive-exit').hidden = !document.body.classList.contains('immersive'); }
  /** Browser full screen where it exists. iPhone Safari has none, so there we hide the interface instead. */
  async function fullscreen() {
    if (canFull) {
      try {
        if (document.fullscreenElement || document.webkitFullscreenElement) await (document.exitFullscreen ?? document.webkitExitFullscreen).call(document);
        else await (root.requestFullscreen ?? root.webkitRequestFullscreen).call(root, { navigationUI: 'hide' });
        return;
      } catch { /* refused: fall through to hiding the interface */ }
    }
    document.body.classList.toggle('immersive');
    showFull();
  }
  $('immersive-exit').onclick = fullscreen;
  for (const type of ['fullscreenchange', 'webkitfullscreenchange']) document.addEventListener(type, showFull);

  return {
    tools, shut: () => setMenu(false),
    start() {
      applyDay(start0); if (window.campusDay) app.resetTime(); // See it by day, tapped before this script was in
      app.emit('mode', { mode: app.state.mode, view: app.state.view });
      if (!lightIn(start0).weather) app.openWeather({ seconds: 0 }); // asked for while the campus loads, so the first view has it
      if (start0?.place) app.expectBloomfield();
      if (start) { // the train gets ready while the visitor chooses. It can run already (ride-start.js)
        ride = window.campusRide ?? null; window.campusRide = null; suit(); if (asked) board();
      }
      if (decide) ride.ready.then(() => bringAhead(app, { chosen: () => !decide })); // then what both places need
      app.load({ view: start0?.place ? null : start0, place });
    },
  };
}
