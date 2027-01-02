// Panel wiring, search box, keyboard shortcuts, help, toasts, share link
// and the loading display. The optional tools (map, labels, tour, measure) load after the
// first view is up, so a problem in one of them cannot stop the viewer.
import * as THREE from 'three';
import { createFinder } from './finder.js';
import { decodeView, encodeView, lightFor, lightIn } from './permalink.js';
import { followsDate } from './season-math.js';
import { createSkyBar, fmtTime } from './sky-bar.js';
import { zonedDate, zonedParts } from './sun.js';
import { detailWords, downloadOf } from './near-math.js';

const $ = id => document.getElementById(id);
const pad = n => String(n).padStart(2, '0');
const KIND = { building: 'Building', parking: 'Parking', sports: 'Sports', station: 'Station', landmark: 'Landmark', room: 'Room', campus: 'Campus', address: 'Address', street: 'Street', corner: 'Corner', intersection: 'Intersection' };
const MONTCLAIR = { name: 'Montclair campus', kind: 'campus' }, BLOOMFIELD = { name: 'Bloomfield campus', kind: 'campus' }; // the search's way to the other campus (bloomfield.js)
const HINT = { keyboard: 'Click to look · W A S D to move', touch: 'Left thumb moves · right thumb looks', gamepad: 'Left stick moves · right stick looks' }; // once on each device, at the first walk or flight

export function createUI(app) {
  const { camera, controls, canvas } = app;
  const tools = {}; // name -> module API, filled by loadTools()
  const start0 = decodeView(location.hash);
  const installed = () => matchMedia('(display-mode: fullscreen), (display-mode: standalone)').matches || navigator.standalone === true;

  // ---- toast ----
  let toastTimer = 0;
  function toast(text, ms = 3200) {
    const el = $('toast'); el.textContent = text; el.hidden = !text;
    clearTimeout(toastTimer); if (text) toastTimer = setTimeout(() => { el.hidden = true; }, ms);
  }
  app.on('toast', ({ text }) => toast(text));
  app.on('say', ({ text }) => { $('say').textContent = ''; requestAnimationFrame(() => { $('say').textContent = text; }); });

  // ---- loading: the overlay covers the model until the tiles the first view shows are in and drawn, says so when no
  // data arrives, and stays up behind the error card when the campus cannot open. The bar is the first batch's bytes
  // (to a quarter), then the bytes of the tiles in view. ----
  // whether the last input was a key (focus moved for the visitor shows its ring then) or a pointer (no red frame
  // round the whole view after a tap or click)
  let viaKeys = false;
  addEventListener('keydown', () => { viaKeys = true; }, true);
  addEventListener('pointerdown', () => { viaKeys = false; }, true);
  // poster: a visit by day with no shared view opens on a still of the opening view with the welcome over it (index.html
  // sets the class). A choice on the card while the campus loads ends it: the still goes behind the loading bar, and `asked`
  // ('walk' or 'bloomfield') comes as soon as the campus is there; `goal`: the building that the search on the card found
  // start: the card is there from the first paint, with the poster and on a first visit at any hour
  let asked = window.campusAsked ?? null, goal = null, [poster, start] = ['poster', 'start'].map(c => document.documentElement.classList.contains(c));
  const load = $('load'), STALL_MS = 15000, FADE_MS = poster ? 1000 : 450; // FADE_MS: the #load opacity transition in style.css (shorter with reduced motion)
  let lastBytes = -1, lastBytesAt = 0, stallTimer = 0, liftTimer = 0, waiting = false, opens = false; // opens: the link that opens the page leads to a town, which loads under the overlay
  // what the first view still waits for, reckoned ten times a second at the most: frames and bytes come far oftener, and it goes over every square
  let viewIs = null, viewAt = -Infinity;
  const viewNow = () => { const now = performance.now(); if (now - viewAt > 100) { viewIs = app.world.viewState(); viewAt = now; } return viewIs; };
  function loadText(text) { if ($('load-text').textContent !== text) $('load-text').textContent = text; }
  function watchStall() {
    clearInterval(stallTimer);
    stallTimer = setInterval(() => {
      const quiet = performance.now() - lastBytesAt;
      if (quiet < STALL_MS) return;
      // once the first tiles are in there is a campus to show: the rest keeps loading into it
      if (waiting && !opens) uncover();
      else loadText('Slow connection…');
    }, 1000);
  }
  // nothing is drawn under the overlay (app.covered), and what it hides takes no focus
  function cover(on) {
    app.covered = on;
    for (const el of document.body.children) if (!['load', 'error', 'toast', 'say', start ? 'welcome' : ''].includes(el.id)) el.inert = on;
  }
  function uncover() { if (app.covered) { cover(false); app.invalidate(); } }
  function lift() {
    waiting = false; asked = null; clearInterval(stallTimer);
    // a returning visitor: the card was the way in while the campus loaded. It stays for one who has pressed on it or whose focus is in it
    if (start && !welcomeDue() && !pressed && !welcome.contains(document.activeElement)) endWelcome();
    if (greet) { const from = greet; greet = null; showWelcome(from); }
    // the focus was nowhere yet, or on the loading words or a credit link: it goes to the card, so that Tab leads into it, or to the view
    const at = document.activeElement;
    if (start && at === document.body || load.contains(at)) (welcome.hidden ? canvas : welcome).focus({ preventScroll: true, focusVisible: viaKeys && welcome.hidden });
    load.classList.add('lift');
    // hidden on a timer of the fade's length: a tab that is not in front runs CSS transitions late
    clearTimeout(liftTimer); liftTimer = setTimeout(() => { load.hidden = true; }, FADE_MS);
    foldCreditLater();
  }
  cover(true); lastBytesAt = performance.now(); watchStall(); // the manifest itself may not arrive
  function showLoad(f) {
    $('load-bar').value = f;
    if (performance.now() - lastBytesAt < STALL_MS) loadText(f < 1 ? `Loading… ${Math.round(f * 100)}%` : 'Almost there…');
  }
  function showView() { if (waiting && !opens) { const v = viewNow(); showLoad(0.25 + 0.75 * (v.total ? v.loaded / v.total : 1)); } }
  app.on('drawn', () => { if (waiting) lift(); });
  // the overlay is opaque, so no frame is drawn under it until the ground is in, and for a shared view the squares round it
  // (the first batch, scene:ready), and the trees have their pictures: then one draw, and it lifts on that. A walk or fly view waits for nothing else: a
  // square not in yet shows the land-coloured floor under the campus (world.js) until a level of it, then its full
  // tiles, land. A view from above shows the whole campus, so it waits until it is settled (every square in view stands,
  // or has settled after its retries, or data saver paused): the poster, a shared view, and a page the
  // browser reloaded, whose address holds the last view. Under the poster it then cross-fades: the still and the live
  // view are the same picture. Walking lifts it as soon as the walker stands (walkNow).
  // The poster shows the town round the campus (the tiles with no square), so the view waits for it too, in or settled
  // after its retries (on lite the ground's light stand-in and the houses). In another place the campus is held, and the cover of the trip there has waited for its squares.
  const settled = () => !!app.away || app.world.paused || viewNow().ready && (!poster || app.townIn());
  app.on('frame', () => { if (waiting && !opens && app.covered && (!poster && app.state.mode !== 'orbit' || settled()) && app.treesIn()) uncover(); });
  app.on('travel', () => { opens = false; });
  app.on('town:bytes', ({ share }) => { lastBytesAt = performance.now(); if (opens) showLoad(0.25 + 0.75 * share); });
  app.on('film', () => { if (waiting) uncover(); }); // the train of a trip that began under the cover (ride-film.js)
  // a level or the light town on its way counts from its first bytes: on a slow line a file takes longer than STALL_MS
  app.on('bytes', () => { lastBytesAt = performance.now(); });
  // A level that failed can settle and move the bar, but only one that is in counts as new data.
  app.on('level', ({ square, level }) => { if (square.files[level - 1].root) lastBytesAt = performance.now(); showView(); });
  app.on('progress', p => {
    if (p.loaded !== lastBytes) { lastBytes = p.loaded; lastBytesAt = performance.now(); }
    if (!app.state.ready) { showLoad(p.first ? Math.min(1, p.loaded / p.first) / 4 : 0); return; }
    showView();
    const { profile, whole, paused, fuller } = app.world, rest = detailWords({ lite: profile === 'lite', whole, paused, share: p.loaded / p.total, left: downloadOf(p.total - p.loaded + fuller), done: p.tiles >= p.count });
    $('load-rest').hidden = !rest; if (rest) { $('load-rest').textContent = rest.text; $('load-rest').disabled = rest.busy; }
  });
  app.on('scene:start', ({ manifest }) => {
    if (asked === 'walk' || installed() && !start0) app.world.startIn(); // the walk's squares ahead of the view from above
    if (asked === 'bloomfield') app.toBloomfield(); // tapped before this script was in
    clearTimeout(liftTimer); load.hidden = false; load.classList.remove('lift', 'failed'); $('error').hidden = true; $('load-bar').value = 0;
    lastBytes = -1; lastBytesAt = performance.now(); waiting = false; cover(true); watchStall();
    // the newest source model's date only ("November 30, 2026"); `exported` is the site build's time, which every deploy moves
    const saved = Object.values(manifest.sources ?? {}).map(s => String(s.saved ?? '').split(', ').slice(0, 2).join(', ')).filter(d => Date.parse(d));
    const day = saved.sort((a, b) => Date.parse(b) - Date.parse(a))[0];
    $('model-updated').textContent = day ? `Model updated ${day}` : '';
  });
  app.on('scene:ready', () => {
    // a user who picked a mode or a tool while the campus loaded (on a phone: Walk, then Use my location) keeps it;
    // the start view's pose and mode would switch modes and stop what they started; its time and labels still apply
    const chose = app.state.mode !== 'orbit' || app.view.owner !== null;
    // opened from the home screen with no shared view: straight into walking at the spawn (app.walkIn); a first visit
    // in the browser gets the welcome
    // the page guessed a visit with no view; a link the page could not tell apart, or a choice made, ends it
    if (chose || start0 || installed()) { dropStart(); asked = null; }
    if (chose) applyView(start0, { pose: false });
    else if (start0?.place) { jump(app.overviewPose()); applyView(start0, { opens: true }); opens = !!app.travelling; } // what it shows when the town does not come
    else if (!applyView(start0)) {
      if (installed()) { jump(app.overviewPose()); app.world.startIn().then(() => app.walkIn()); }
      else if (poster || asked) jump(app.arrivalPose()); // the poster's pose: the cross-fade shows the same picture
      else if (welcomeDue()) { greet = settleFrom(app.arrivalPose()); jump(greet); }
      else jump(app.overviewPose());
    }
    app.hold.run(loadTools);
    waiting = true; viewAt = -Infinity; // the overlay lifts on a drawn frame of that view once its tiles are in
    // Walk was tapped while the start squares loaded: what the first view does without (app.hold) waits until the
    // walker stands; any other view needs it now
    if (asked === 'walk') walkNow(); else app.hold.open();
  });
  app.on('scene:complete', () => { if (app.world.whole) $('load-rest').hidden = true; });
  // a phone can run out of graphics memory; say so instead of leaving a frozen picture
  let lost = false;
  canvas.addEventListener('webglcontextlost', e => {
    e.preventDefault(); lost = true; $('error').hidden = false; $('error-title').textContent = 'Out of graphics memory';
    $('error-text').textContent = 'Reload with less detail.';
    $('retry').onclick = () => { const u = new URL(location.href); u.searchParams.set('lite', '1'); u.searchParams.set('quality', 'low'); location.href = u; };
  });
  // the browser gave the context back (look.js bakes the sky light again): the view works, so the message goes
  canvas.addEventListener('webglcontextrestored', () => { if (lost) { lost = false; $('error').hidden = true; $('retry').onclick = () => app.load(); } });
  app.on('scene:error', ({ error }) => {
    clearInterval(stallTimer); load.classList.add('failed'); loadText('The campus did not open.'); $('error').hidden = false; $('error-text').textContent = String(error.message || error); });
  app.on('tile:error', ({ tile }) => { if (tile.fails === 1) toast('Part of the map did not load. Trying again…'); });
  $('retry').onclick = () => app.load();
  $('load-rest').onclick = () => {
    if (app.world.profile === 'full' || !app.world.paused) app.world.loadAll();
    app.world.resume(); // data saver held the rest back
  };

  // through flyTo, so a camera move in progress is cancelled and cannot overwrite the pose on the next frame
  function jump(pose) { app.flyTo(pose, { duration: 0 }); }

  // ---- welcome: a first visit with no shared link opens a little high and wide, settles slowly into the arrival view
  // under one card: the two campuses, each by its picture, and the search. Any choice, its close button, Esc or a touch on
  // the view ends it, and it does not come back. While the campus loads only a choice ends it: the still does not answer. ----
  const WELCOME = 'campus-welcome', welcome = $('welcome');
  // the page's one search box stands on the card while that is up, and else in the bar at the top
  const box = $('search'), choosing = () => welcome.contains(box);
  function seat(on) {
    if (on === choosing()) return; const words = box.dataset.words ??= box.placeholder;
    if (on) { welcome.append(box.parentNode); box.placeholder = 'Find a building'; } else { $('mode-slot').before(box.parentNode); box.placeholder = words; }
  }
  let greet = null; // the start of the settle while the card waits for the loading overlay to lift
  let pressed = false; welcome.addEventListener('pointerdown', () => { pressed = true; }, { once: true });
  function welcomeDue() { try { return localStorage.getItem(WELCOME) !== '1'; } catch { return false; } }
  function settleFrom({ position, target }) {
    const off = position.clone().sub(target).multiplyScalar(1.35).applyAxisAngle(new THREE.Vector3(0, 1, 0), -0.22);
    return { position: target.clone().add(off), target: target.clone() };
  }
  function showWelcome(from) {
    if (welcome.hidden) { welcome.hidden = false; seat(true); $('welcome-walk').focus({ preventScroll: true }); } // else it is there from the first paint
    // a slow settle (reduced motion: there at once, camera.js), unless something else has moved the view meanwhile
    if (camera.position.distanceTo(from.position) < 1) app.flyTo(app.arrivalPose(), { duration: 9, lift: 0 });
  }
  function keepWelcome() { try { localStorage.setItem(WELCOME, '1'); } catch { /* private mode */ } }
  function endWelcome() {
    greet = null; // a choice made while the overlay was still up: the card never shows
    if (welcome.hidden) return;
    const had = welcome.contains(document.activeElement); leaveSearch();
    welcome.hidden = true; seat(false);
    keepWelcome();
    if (had) canvas.focus({ preventScroll: true, focusVisible: viaKeys }); // the view's ring only after the keyboard
  }
  // the card gives the time and the weather that the view shows, and after dark offers the day
  function welcomeNow() {
    const { live, date } = app.time, p = zonedParts(date), r = app.weatherNow.on ? app.weatherNow.report : null;
    const now = live ? `${fmtTime(p.hour, p.minute)}${r ? ` · ${r.words}${r.temp === null ? '' : ` · ${r.temp} °F`}` : ''}` : '';
    $('welcome-now').textContent = now.replace(/ (?=[ap]m|°F)/g, '\u00a0'); // no line starts with "pm" or "°F"
    $('welcome-now').hidden = !live;
    $('welcome-day').hidden = !(live && app.sun.elevation < 0);
  }
  app.on('sun', welcomeNow); app.on('weather:now', welcomeNow);
  $('welcome-day').onclick = () => { delete document.documentElement.dataset.dark; app.resetTime(); $('welcome-walk').focus({ preventScroll: true }); }; // the button has gone
  // Walk works once the start squares are in (scene:ready); a tap before that shows the loading bar and starts by itself
  function walkNow() {
    const at = goal; goal = null;
    if (!waiting) { (at ? app.goToPlace(at).then(ok => ok && app.setMode('walk')) : app.walkIn()).finally(app.hold.open); return; }
    // still under the overlay: straight to eye level at the plaza, then it lifts on the first frame of the walker
    app.world.startIn().then(() => (at ? app.standBefore(at) : app.walkIn({ glide: false }))).then(() => { if (waiting && app.state.mode === 'walk') uncover(); }).finally(app.hold.open);
  }
  const toSearch = () => { box.focus(); if (choosing()) findHere(); else box.select(); };
  /** A choice on the card: `walk` or `bloomfield`, and there the building `found`. */
  function enter(way, found = null) {
    endWelcome(); goal = found;
    if (app.covered) { asked = way; dropStart(); $('load-text').focus({ preventScroll: true, focusVisible: false }); } // from here the bar is what the visitor sees
    if (way === 'bloomfield') { goal = null; if (found) app.goToFound(found, { map: 'bloomfield', walk: true }); else app.toBloomfield(); }
    else { if (!app.covered || app.state.ready) walkNow(); else app.world.startIn(); }
  }
  for (const way of ['walk', 'bloomfield']) $(`welcome-${way}`).onclick = () => enter(way);
  $('welcome-close').onclick = endWelcome; // the settle goes on into the arrival view
  // the two campuses: one switch, which shows where the visitor is
  for (const b of ['welcome-bloomfield', 'campus-bloomfield']) for (const type of ['pointerenter', 'focus']) $(b).addEventListener(type, () => app.expectBloomfield(), { once: true });
  $('campus-montclair').onclick = () => app.toMontclair(); $('campus-bloomfield').onclick = () => app.toBloomfield();
  app.on('away', ({ place }) => { for (const id of ['montclair', 'bloomfield']) { const on = (place ?? 'montclair') === id, b = $(`campus-${id}`); b.classList.toggle('active', on); b.setAttribute('aria-pressed', on); } });
  function dropStart() {
    if (!start) return;
    poster = start = false; document.documentElement.classList.remove('poster', 'start');
    leaveSearch(); welcome.hidden = true; seat(false); // the page showed it early; this visit gets no welcome
    cover(app.covered);
  }
  if (asked) keepWelcome();
  canvas.addEventListener('pointerdown', endWelcome);
  addEventListener('keydown', e => { if (e.key === 'Escape' && !welcome.hidden && !app.covered && !waiting) { if (welcome.classList.contains('finding')) leaveSearch(); else endWelcome(); e.stopPropagation(); } }, { capture: true });
  app.on('mode', ({ mode }) => { if (mode !== 'orbit') endWelcome(); });
  app.on('view', ({ owner }) => { if (owner) endWelcome(); }); // a tool or the tour took the view (Measure in orbit too)
  $('search').addEventListener('focus', () => { if (!choosing()) endWelcome(); });

  // ---- modes ----
  const walkAs = document.querySelector('.walk-as'), worn = id => { for (const b of walkAs.children) { b.classList.toggle('active', b.dataset.walker === id); b.setAttribute('aria-pressed', b.dataset.walker === id); } };
  worn(app.walker); app.on('walker', ({ id }) => worn(id));
  for (const b of walkAs.children) b.onclick = () => app.wear(b.dataset.walker);
  app.on('mode', ({ mode, view }) => {
    for (const id of ['orbit', 'fly', 'walk']) { $(id).classList.toggle('active', id === mode); $(id).setAttribute('aria-pressed', id === mode); }
    for (const [id, v] of [['view-first', 'first'], ['view-third', 'third']]) { $(id).classList.toggle('active', v === view); $(id).setAttribute('aria-pressed', v === view); }
    walkAs.hidden = view !== 'third';
    $('flight-controls').hidden = mode !== 'fly'; $('walk-controls').hidden = mode !== 'walk';
    document.body.dataset.mode = mode;
  });
  // the first walk or flight on this device says once how to move, in the words of its own controls
  app.on('mode', ({ mode }) => {
    if (mode === 'orbit') return;
    try { if (localStorage.getItem('campus-walk-hint') === '1') return; localStorage.setItem('campus-walk-hint', '1'); } catch { return; }
    const kind = matchMedia('(pointer: coarse)').matches ? 'touch' : app.input.kind;
    toast(HINT[kind] ?? HINT.keyboard, 7000); // long enough to read after the glide down
  });
  for (const id of ['orbit', 'fly', 'walk']) $(id).onclick = () => app.setMode(id);
  $('view-first').onclick = () => app.setView('first'); $('view-third').onclick = () => app.setView('third');
  $('respawn').onclick = () => app.player.respawn();
  $('reset').onclick = () => app.overview(); $('topview').onclick = () => app.topView();
  $('speed').oninput = () => { app.player.flySpeed = +$('speed').value; $('speed-label').textContent = `${$('speed').value} m/s`; };
  app.on('player:speed', ({ speed }) => { $('speed').value = Math.round(speed); $('speed-label').textContent = `${Math.round(speed)} m/s`; });
  app.on('player:status', ({ text }) => { $('walk-status').textContent = text; });
  // double-click in orbit mode: centre the orbit on that spot
  canvas.addEventListener('dblclick', e => {
    if (app.state.mode !== 'orbit' || tools.measure?.active) return;
    const hit = app.world.pick(e.clientX, e.clientY); if (!hit) return;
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

  // ---- sun and weather: one row of the menu opens the bar (viewer/sky-bar.js) ----
  const sky = createSkyBar(app, {
    toast,
    home: () => { if (!viaKeys) canvas.focus({ preventScroll: true, focusVisible: false }); else $($('panel').hidden ? 'panel-toggle' : 'sky-open').focus(); },
    opened(bar) {
      if (viaKeys) $('sun-time').focus({ preventScroll: true });
      const a = bar.getBoundingClientRect(), c = $('credit').getBoundingClientRect(); // on a low or a narrow screen they ask for the same place: the credit folds into its button
      if (c.width && a.left < c.right && c.left < a.right && a.top < c.bottom && c.top < a.bottom) foldCredit();
    },
  });
  $('sky-open').onclick = () => { const open = !sky.open; sky.setOpen(open); if (open && narrow.matches) setPanel(false); };

  // ---- search ----
  const finder = app.finder = createFinder(app);
  const list = $('search-results'); let results = [], cursor = -1, note = '';
  function renderResults() {
    list.textContent = '';
    if (note) { const li = document.createElement('li'); li.className = 'search-note'; li.setAttribute('role', 'presentation'); li.textContent = note; li.onmousedown = e => e.preventDefault(); list.append(li); }
    results.forEach(({ place, map }, i) => {
      const li = document.createElement('li'); li.id = `search-option-${i}`; li.setAttribute('role', 'option'); li.setAttribute('aria-selected', i === cursor);
      const name = document.createElement('span'); name.textContent = place.name;
      const kind = document.createElement('small'), town = place.where ?? (map && !app.away ? 'Bloomfield' : !map && (app.away || choosing()) ? 'Montclair' : ''); kind.textContent = [place.what ?? KIND[place.kind] ?? '', place.kind === 'campus' ? '' : town].filter(Boolean).join(', ');
      // the other way to get there: a walk from the wide views, a flight while walking
      const walking = app.state.mode === 'walk', other = document.createElement('button');
      other.type = 'button'; other.tabIndex = -1; other.className = 'result-other'; other.textContent = walking ? 'Fly' : 'Walk';
      other.setAttribute('aria-label', walking ? `Fly to ${place.name}` : `Walk to ${place.name}`); other.title = walking ? 'Fly there' : place.foot || map !== (app.away ?? null) ? 'Stand before it' : 'Walking directions';
      other.onclick = e => { e.stopPropagation(); choose(i, true); };
      li.append(name, kind); if (place.kind !== 'campus' && !choosing()) li.append(other);
      // select on a finished tap or click, so a swipe that starts on a result scrolls the list instead;
      // holding mousedown keeps focus in the box so the list is not closed before the click lands
      li.onmousedown = e => e.preventDefault(); li.onclick = () => choose(i);
      list.append(li);
    });
    const open = results.length > 0 || !!note;
    list.hidden = !open; box.setAttribute('aria-expanded', open);
    if (open && cursor >= 0) box.setAttribute('aria-activedescendant', `search-option-${cursor}`); else box.removeAttribute('aria-activedescendant');
  }
  function choose(i, other = false) {
    const r = results[i]; if (!r) return;
    if (choosing()) { enterAt(r); return; }
    closeResults(); box.value = r.place.name; box.blur();
    if (r.place === BLOOMFIELD) { app.toBloomfield(); return; }
    if (r.place === MONTCLAIR) { app.toMontclair(); return; }
    const walk = (app.state.mode === 'walk') !== other;
    const routed = walk && (r.map ?? null) === (app.away ?? null) && !r.place.foot; // directions, which name the place themselves
    if (!routed && !tools.labels?.visible) toast(r.place.name);
    if (routed) app.walkTo(r.place); else app.goToFound(r.place, { map: r.map, walk });
  }
  function closeResults() { results = []; cursor = -1; note = ''; renderResults(); }
  // ---- the search on the start card: the same box and list, for both places ----
  let hasty = !!window.campusHasty, opened = false, named = false, tried = false; // hasty: Enter was pressed before the names were in; opened: the browser's way back closes the search; named: the campus's names are in; tried: the other files are in, or did not come
  /** What fits the words, and the row that Enter takes: the first, or the one near name when nothing fits; of several guesses none. */
  function look(more) { let one; ({ results, note, one = false } = finder.find(box.value, { more })); cursor = results.length && (!note || one) ? 0 : -1; }
  /** The list under the box on the card: what fits the words, or with none typed every building of both places. */
  function listHere() {
    if (box.value.trim()) look([MONTCLAIR, BLOOMFIELD]); else { results = finder.all(); note = ''; cursor = -1; }
    const in_ = tried && named; if (note && !in_) { note = ''; cursor = -1; } // the names are still on their way
    if (note) app.say(note); renderResults();
    if (hasty && cursor >= 0 && in_) { hasty = false; choose(cursor); }
  }
  function findHere() {
    if (!opened) { opened = true; history.pushState({ finding: true }, ''); }
    welcome.classList.add('finding'); finder.load().then(() => { tried = true; if (choosing() && welcome.classList.contains('finding')) listHere(); }); listHere();
  }
  /** Back to the two pictures; `gone`: the browser has gone back already. */
  function leaveSearch(gone = false) {
    if (!welcome.classList.contains('finding') && !opened) return;
    welcome.classList.remove('finding'); hasty = false; box.value = ''; closeResults(); box.blur(); if (opened && !gone) history.back(); opened = false;
    if (!welcome.hidden) welcome.focus({ preventScroll: true });
  }
  /** Off to what was found. A room is reached through the front of its building. */
  function enterAt({ place, map }) {
    const way = map || place === BLOOMFIELD ? 'bloomfield' : 'walk'; if (place === BLOOMFIELD || place === MONTCLAIR) { enter(way); return; }
    const hall = place.kind === 'room' ? app.places.find(p => p.kind === 'building' && p.name === place.building) ?? { name: place.building, kind: 'building', x: place.x, z: place.z, r: 20, tags: {} } : place;
    const off = app.on('mode', ({ mode }) => { if (mode === 'walk') { off(); toast(hall.name); if (hall !== place) app.walkTo(place); } }); enter(way, hall);
  }
  $('welcome-back').onclick = () => leaveSearch(); addEventListener('popstate', () => { if (opened) leaveSearch(true); });
  app.on('places', () => { named = true; if (choosing() && welcome.classList.contains('finding')) listHere(); });
  box.onclick = () => { if (choosing() && !welcome.classList.contains('finding')) findHere(); };
  if (asked || !start) seat(false); else if (welcome.classList.contains('finding')) queueMicrotask(findHere);
  box.oninput = () => {
    if (choosing()) { hasty = false; findHere(); return; }
    look([app.away ? MONTCLAIR : BLOOMFIELD]);
    if (note) app.say(note);
    renderResults();
  };
  app.on('away', () => { box.value = ''; closeResults(); }); // the names there are others
  box.onkeydown = e => {
    if (choosing()) {
      if (e.key === 'Escape') { leaveSearch(); e.preventDefault(); return; }
      if (!welcome.classList.contains('finding')) { if (e.key === 'Enter' || e.key === 'ArrowDown') { findHere(); e.preventDefault(); } return; }
      if (e.key === 'Enter' && !(tried && named)) { hasty = true; e.preventDefault(); return; }
    }
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { if (results.length) { cursor = e.key === 'ArrowDown' ? (cursor + 1) % results.length : (cursor > 0 ? cursor : results.length) - 1; renderResults(); } e.preventDefault(); }
    else if (e.key === 'Enter') { choose(cursor, e.shiftKey); e.preventDefault(); }
    else if (e.key === 'Escape') { box.value = ''; closeResults(); box.blur(); }
  };
  // close a moment after focus leaves, so a tap that moved focus still reaches its result
  box.onblur = () => setTimeout(() => { if (!choosing() && document.activeElement !== box && !list.hidden) closeResults(); }, 200);
  box.onfocus = () => { if (choosing()) { finder.load(); return; } finder.load().then(() => { if (document.activeElement === box && box.value) box.oninput(); }); if (box.value) box.oninput(); };

  // ---- share link and permalink ----
  function currentView() {
    const p = app.time.live ? null : zonedParts(app.time.date), time = p && `${p.year}-${pad(p.month)}-${pad(p.day)}T${pad(p.hour)}:${pad(p.minute)}`;
    const target = app.state.mode === 'orbit' ? controls.target : camera.getWorldDirection(new THREE.Vector3()).multiplyScalar(20).add(camera.position);
    // in walk mode the link holds the walker's eye, not the third-person camera behind them
    const eye = app.state.mode === 'walk' && app.player.placed ? app.player.position.clone().setY(app.player.position.y + 1.65) : camera.position;
    return {
      place: app.away, mode: app.state.mode, position: eye.toArray(), target: target.toArray(),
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
    // nor at the opening view in the light it opens in, so a reload opens on the poster again; a shared link always holds it
    const own = app.live ? !v.time && !v.weather : app.time.preset && v.weather === 'clear', opening = !shared && !app.away && own && v.mode === 'orbit' && camera.position.distanceTo(home.position) < 1 && controls.target.distanceTo(home.target) < 1;
    history.replaceState(null, '', unlinkable() || opening ? location.pathname + location.search : `#${encodeView(v)}`); held = location.hash;
  };
  const scheduleHash = () => { clearTimeout(hashTimer); hashTimer = setTimeout(writeHash, 700); };
  app.on('camera', scheduleHash); app.on('sun', scheduleHash); app.on('mode', scheduleHash); app.on('labels', scheduleHash); app.on('weather', scheduleHash); app.on('weather:now', scheduleHash); app.on('season', scheduleHash); app.on('travel', scheduleHash); app.on('cinema', scheduleHash);
  /** The time and the trees of a link (decodeView). As the page opens they are set before the campus loads, so that the first trees are those of its day. False when it holds no time. */
  function applyDay(v) {
    if (typeof v?.summer === 'boolean') { const on = followsDate(new URLSearchParams(location.search).get('season'), v.summer); if (on !== app.season) app.setSeason(on); }
    const m = /^(\d+)-(\d+)-(\d+)T(\d+):(\d+)$/.exec(v?.time ?? ''); if (m) app.setTime(zonedDate({ year: +m[1], month: +m[2], day: +m[3], hour: +m[4], minute: +m[5] })); return !!m;
  }
  /** Apply a decoded share link. `pose: false` applies only its time, weather, trees and labels, keeping the user's mode and camera. False when it set no pose. */
  function applyView(v, { pose = true, opens = false } = {}) {
    if (!v) return false;
    // its time and its weather are there at once; a view without them opens as it is now (with ?live=0, in the default light)
    const { weather } = lightIn(v), whole = pose && v.position; if (!applyDay(v) && whole) app.openTime();
    if (weather) app.weather.set(weather, { seconds: 0, by: 'link' }); else if (whole) app.openWeather({ seconds: 0 });
    if (!pose) { applyLabels(v); return false; }
    const posed = !!v.position && !!v.target && Math.hypot(...v.position.map((n, i) => n - v.target[i])) >= 0.5;
    if (!posed && !v.place) return false;
    app.openView(posed ? v : { ...v, position: undefined }, { opens });
    applyLabels(v);
    return true;
  }
  function applyLabels(v) {
    if (typeof v.labels !== 'boolean') { wantLabels = undefined; return; } // nor what a link before it asked for
    if (tools.labels) { if (tools.labels.visible !== v.labels) tools.labels.setVisible(v.labels, { keep: false }); wantLabels = undefined; }
    else wantLabels = v.labels;
  }
  addEventListener('hashchange', () => { clearTimeout(hashTimer); held = location.hash; applyView(decodeView(location.hash)); });
  async function share() {
    writeHash({ shared: true });
    try { await navigator.clipboard.writeText(location.href); toast('Link copied'); }
    catch { toast('Copy the link from the address bar'); }
  }

  // ---- tools ----
  const press = (id, on) => { $(id).setAttribute('aria-pressed', !!on); $(id).classList.toggle('active', !!on); };
  const toggles = {
    labels: () => tools.labels?.setVisible(!tools.labels.visible),
    map: () => tools.hud?.setMap(!tools.hud.map),
    // tour, measure and film take the view when they start (app.view), which stops whichever of them ran before
    measure: () => tools.measure?.setActive(!tools.measure.active),
    tour: () => { if (!tools.tour) return; if (tools.tour.running) tools.tour.stop(); else tools.tour.start(); },
    cinema: () => { if (!tools.cinema) return; if (tools.cinema.running) tools.cinema.stop(); else tools.cinema.start(); },
    share,
    help: () => { const d = $('help-dialog'); if (d.open) d.close(); else d.showModal(); },
  };
  for (const name of Object.keys(toggles)) $(`tool-${name}`).onclick = toggles[name];
  app.on('labels', ({ on }) => press('tool-labels', on));
  app.on('hud:map', ({ on }) => press('tool-map', on));
  app.on('measure', ({ active }) => press('tool-measure', active));
  app.on('tour', ({ running }) => press('tool-tour', running));
  app.on('cinema', ({ running }) => press('tool-cinema', running));

  async function loadTools() {
    if (tools.loading) return; tools.loading = true;
    const load = async (name, module, factory) => {
      try { tools[name] = (await module)[factory](app); }
      catch (e) { console.error(`${name} tool failed to start`, e); $(`tool-${name === 'hud' ? 'map' : name}`).disabled = true; }
    };
    await Promise.all([
      load('hud', import('./hud.js'), 'createHud'), load('labels', import('./labels.js'), 'createLabels'), load('tour', import('./tour.js'), 'createTour'),
      load('measure', import('./measure.js'), 'createMeasure'),
      load('cinema', import('./cinema.js'), 'createCinema'),
    ]);
    press('tool-labels', tools.labels?.visible); press('tool-map', tools.hud?.map);
    if (wantLabels !== undefined && tools.labels && tools.labels.visible !== wantLabels) tools.labels.setVisible(wantLabels, { keep: false });
    wantLabels = undefined;
    // the film starts by itself only while nothing else is going on (cinema-math.js idleBlock)
    tools.cinema?.watchIdle(() => ({
      ready: app.state.ready, hidden: document.hidden, owner: app.view.owner, route: !!app.route?.current || app.nav?.active,
      search: !!document.activeElement?.matches('input[type=search], input[type=text], textarea') || !list.hidden || !!document.querySelector('.route-pick:not([hidden])'),
      dialog: !!document.querySelector('dialog[open]') || !$('info').hidden || !welcome.hidden || waiting, sheet: narrow.matches && !$('panel').hidden, lowBattery: app.batteryLow,
      away: !!app.away,
    }));
    // ?film=<programme> (viewer/film-shots.js) opens on the film, once the cover has lifted. The address loses it, so a
    // reload or a link shared later opens the view
    const url = new URL(location.href), film = url.searchParams.get('film');
    if (film !== null && tools.cinema) {
      url.searchParams.delete('film'); history.replaceState(null, '', url);
      const off = app.on('drawn', () => { if (!waiting) { off(); tools.cinema.start({ programme: film }); } }); app.invalidate();
    }
  }

  // ---- panel: open on a desktop, a drop-down sheet on a phone ----
  const narrow = matchMedia('(max-width: 700px), (max-height: 520px)');
  function setPanel(open) { $('panel').hidden = !open; $('panel-toggle').setAttribute('aria-expanded', open); $('panel-toggle').classList.toggle('active', open && narrow.matches); }
  $('panel-toggle').onclick = () => { const open = $('panel').hidden; setPanel(open); if (!open) sky.setOpen(false); }; // the bar hides with the menu
  // on a phone the mode switch lives in the top bar, where a thumb can reach it without opening the sheet
  function layout() { (narrow.matches ? $('mode-slot') : $('panel-body')).prepend($('mode-group')); setPanel(!narrow.matches); }
  layout(); narrow.addEventListener('change', layout);
  canvas.addEventListener('pointerdown', () => { if (narrow.matches) setPanel(false); });
  app.on('mode', ({ mode }) => { if (narrow.matches && mode !== 'orbit') setPanel(false); });
  // other cards sit below the top bar, whatever height it wraps to
  new ResizeObserver(() => document.documentElement.style.setProperty('--top-h', `${Math.round($('top').getBoundingClientRect().bottom)}px`)).observe($('top'));

  // ---- info: one button at the bottom right holds the credits, the position, the drawing stats and notes on the model ----
  // The short credit beside it shows on load and folds into the panel on the first touch of the view, or five seconds
  // after the first view is up (OSMF attribution guidelines, 1.5.2 Interactive maps).
  const info = $('info'), infoBtn = $('info-toggle'), credit = $('credit');
  const foldCredit = () => { credit.hidden = true; };
  // the map shows with its credit: five seconds from the overlay lifting
  function foldCreditLater() { setTimeout(foldCredit, 5000); }
  function setInfo(open) {
    info.hidden = !open; infoBtn.setAttribute('aria-expanded', open);
    if (open) { foldCredit(); if (document.pointerLockElement) document.exitPointerLock(); } // the mouse is for the panel now
  }
  function closeInfo() {
    if (info.hidden) return;
    const had = info.contains(document.activeElement);
    setInfo(false);
    if (had) infoBtn.focus(); // focus was inside the panel that just closed
  }
  infoBtn.onclick = () => setInfo(info.hidden);
  $('info-close').onclick = closeInfo;
  // Escape with the panel open closes only the panel: captured first, so measure and the tour do not also see it
  addEventListener('keydown', e => { if (e.key === 'Escape' && !info.hidden) { closeInfo(); e.stopPropagation(); } }, { capture: true });
  // scroll keys with focus in the panel scroll it (the browser's default) and do not reach fly or walk movement
  const SCROLL_KEYS = new Set(['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'PageUp', 'PageDown', 'Home', 'End', 'Space']);
  addEventListener('keydown', e => { if (SCROLL_KEYS.has(e.code) && info.contains(document.activeElement)) e.stopPropagation(); }, { capture: true });
  document.addEventListener('pointerdown', e => { if (!info.contains(e.target) && !infoBtn.contains(e.target)) closeInfo(); }, true);
  canvas.addEventListener('pointerdown', foldCredit, { once: true });
  canvas.addEventListener('wheel', foldCredit, { once: true, passive: true });

  // ---- full screen ----
  const root = document.documentElement;
  const canFull = !!(root.requestFullscreen || root.webkitRequestFullscreen) && (document.fullscreenEnabled ?? document.webkitFullscreenEnabled ?? true);
  const isFull = () => !!(document.fullscreenElement || document.webkitFullscreenElement) || document.body.classList.contains('immersive');
  function showFull() { const on = isFull(); $('fullscreen').setAttribute('aria-pressed', on); $('immersive-exit').hidden = !document.body.classList.contains('immersive'); }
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
  $('fullscreen').onclick = fullscreen; $('immersive-exit').onclick = fullscreen;
  for (const type of ['fullscreenchange', 'webkitfullscreenchange']) document.addEventListener(type, showFull);

  // ---- keyboard shortcuts ----
  const KEYS = {
    Digit1: () => app.setMode('orbit'), Digit2: () => app.setMode('fly'), Digit3: () => app.setMode('walk'),
    KeyO: () => app.overview(), KeyT: () => app.topView(), KeyL: toggles.labels, KeyM: toggles.map, KeyR: toggles.measure,
    KeyG: toggles.tour, KeyN: toggles.cinema, KeyK: share, KeyF: fullscreen, KeyI: () => setInfo(info.hidden),
    KeyV: () => { if (app.state.mode === 'walk') app.setView(app.state.view === 'first' ? 'third' : 'first'); else toast('First and third person are for walking'); },
    BracketLeft: () => sky.nudge(-15), BracketRight: () => sky.nudge(15), KeyU: e => sky.next(e.shiftKey && app.state.mode === 'orbit' ? -1 : 1), // Shift is the run key in walk and fly
    Slash: e => { if (e.shiftKey) toggles.help(); else { if (document.pointerLockElement) document.exitPointerLock(); toSearch(); } },
  };
  const CAMPUS_ONLY = { KeyG: 'The tour is in Montclair', KeyN: 'The film is in Montclair' }; // their stops and shots are of the campus
  addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.altKey || e.repeat && !e.code.startsWith('Bracket')) return;
    const t = e.target;
    if (t instanceof HTMLElement && (t.isContentEditable || ['INPUT', 'SELECT', 'TEXTAREA'].includes(t.tagName))) return;
    if ($('help-dialog').open) return;
    const fn = KEYS[e.code]; if (!fn) return;
    if (app.away && CAMPUS_ONLY[e.code]) toast(CAMPUS_ONLY[e.code]); else fn(e); e.preventDefault();
  });

  return {
    tools,
    start() {
      applyDay(start0); if (window.campusDay) app.resetTime(); // See it by day, tapped before this script was in
      app.emit('mode', { mode: app.state.mode, view: app.state.view });
      if (!lightIn(start0).weather) app.openWeather({ seconds: 0 }); // asked for while the campus loads, so the first view has it
      if (start0?.place) app.expectBloomfield();
      app.load({ view: start0?.place ? null : start0 });
    },
  };
}
