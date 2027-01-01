// The small bar for the sun, the weather and the season. Closed until the visitor opens it from the menu, and nothing else
// opens it. Its controls show what the scene shows, whoever set it (docs/STATE-MACHINES.md "The bar for sun and weather").
import { CAMPUS } from './geo.js';
import { sunPosition, zonedDate, zonedParts } from './sun.js';
import { noteOf } from './weather-now.js';
import { bareOn, handleAt, lightShown, SEASON_DAY, skyGradient } from './sky-bar-math.js';

const $ = id => document.getElementById(id), pad = n => String(n).padStart(2, '0');
export const fmtTime = (h, m) => `${h % 12 || 12}:${pad(m)} ${h < 12 ? 'am' : 'pm'}`;
const CLOUD = 'M7 15.5a3.8 3.8 0 0 1-.3-7.6 5.3 5.3 0 0 1 10.2-.6 4.1 4.1 0 0 1 .4 8.2z';
const SUN = 'M12 8a4 4 0 1 0 .01 0M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4';
const LOW = 'M7.5 17a4.5 4.5 0 0 1 9 0M2.5 17h2M19.5 17h2M5.2 10.2l1.4 1.4M18.8 10.2l-1.4 1.4M3 20.5h18';
/** A weather or a season: its word and its icon (24 x 24, strokes). */
const WEATHER = {
  clear: ['Clear', SUN],
  cloudy: ['Cloudy', 'M9 3v1.5M3 9h1.5M4.8 4.8l1 1M13.2 4.8l-1 1M6 11.3a3.4 3.4 0 1 1 6-3.1M9 19.5a3.3 3.3 0 0 1-.2-6.6 4.7 4.7 0 0 1 9-.5 3.6 3.6 0 0 1 .3 7.1z'],
  overcast: ['Overcast', 'M7.5 19.5a3.6 3.6 0 0 1-.3-7.2 5 5 0 0 1 9.6-.6 3.9 3.9 0 0 1 .4 7.8zM8 8.2a4.3 4.3 0 0 1 8-1.2 3.6 3.6 0 0 1 4.6 4.8'],
  rain: ['Rain', `${CLOUD}M8.5 18.5v3M12 18.5v3M15.5 18.5v3`],
  storm: ['Storm', `${CLOUD}M12.6 12l-2.4 4h3.6l-2.4 4.5`],
  snow: ['Snow', `${CLOUD}M8.5 18.7h.01M12 18.7h.01M15.5 18.7h.01M10.2 21.5h.01M13.8 21.5h.01`],
  fog: ['Fog', `${CLOUD}M6 18.7h12M8.5 21.7h7`],
};
const SEASON = {
  spring: ['Spring', 'M12 21v-9M12 14c0-4-2.5-6-7-6 0 4 2.5 6 7 6zM12 11.5c0-4 2.5-6.5 7-6.5 0 4-2.5 6.5-7 6.5z'],
  summer: ['Summer', 'M12 21v-6M9.5 21h5M7.5 16a4 4 0 0 1-1.7-7.5 6.3 6.3 0 0 1 12.4 0A4 4 0 0 1 16.5 16z'],
  fall: ['Fall', 'M5 20c2-5 5-8 9-10M6.5 16.5C3.5 9 9 4 19.5 4.5 20.5 15 14 20 6.5 16.5z'],
  winter: ['Winter', 'M12 2.5v19M3.8 7.2l16.4 9.6M20.2 7.2L3.8 16.8M9.5 4.5L12 7l2.5-2.5M9.5 19.5L12 17l2.5 2.5M4 11l3.3-1-.9-3.3M20 13l-3.3 1 .9 3.3M20 11l-3.3-1 .9-3.3M4 13l3.3 1-.9 3.3'],
};
const HANDLE = { sun: SUN, moon: 'M19.5 14.5A8 8 0 0 1 9.5 4.5a8 8 0 1 0 10 10z', sunrise: `${LOW}M12 10.5V4M9.3 6.5L12 4l2.7 2.5`, sunset: `${LOW}M12 4v6.5M9.3 8L12 10.5 14.7 8` };
const icon = d => `<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="${d}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`;

/** `toast`: a word on the screen for the keys while the bar is closed. `home()`: where the focus goes when the bar closes with it. */
export function createSkyBar(app, { toast, home, opened = () => {} }) {
  const bar = $('sky'), slider = $('sun-time'), drawers = { weather: $('sky-weather'), season: $('sky-season') }, weathers = ['now', ...app.weather.names];
  let dragging = false, dayDrawn = '', wasBare = false, watcher = null;
  const parts = () => zonedParts(app.time.date), bare = () => app.weather.state.bare > 0.5;
  const put = (id, text) => { if ($(id).textContent !== text) $(id).textContent = text; };

  // ---- what the scene shows ----
  function show() {
    if (bar.hidden) return;
    const p = parts(), minute = p.hour * 60 + p.minute, time = fmtTime(p.hour, p.minute), { name } = app.weather, height = app.sun.elevation;
    const { now, season } = lightShown({ ...p, follows: app.season, live: app.time.live, weatherNow: app.weatherNow.on, weather: name, bare: app.weather.state.bare });
    if (!dragging) slider.value = minute;
    slider.setAttribute('aria-valuetext', time); put('sun-readout', time);
    bar.style.setProperty('--t', Math.min(1, minute / +slider.max)); bar.dataset.light = height < 2 ? 'night' : 'day';
    const handle = handleAt(height, minute); if (bar.dataset.handle !== handle) { bar.dataset.handle = handle; $('sun-handle').innerHTML = icon(HANDLE[handle]); }
    const day = `${p.year}-${pad(p.month)}-${pad(p.day)}`; $('sun-date').value = day; $('sun-clock').value = `${pad(p.hour)}:${pad(p.minute)}`;
    if (day !== dayDrawn) {
      dayDrawn = day;
      // the ends of the slider's way are half a handle inside the track
      $('sun-track').style.background = skyGradient(m => sunPosition(zonedDate({ ...p, hour: Math.floor(m / 60), minute: m % 60, second: 0 }), CAMPUS.lat, CAMPUS.lon).elevation, k => `calc(22px + ${k.toFixed(4)} * (100% - 44px))`);
    }
    $('sky-now').setAttribute('aria-pressed', now);
    for (const [kind, list, chosen] of [['weather', WEATHER, name], ['season', SEASON, season]]) {
      const b = $(`sky-${kind}-open`); if (b.dataset.shows !== chosen) { b.dataset.shows = chosen; b.querySelector('.sky-icon').innerHTML = icon(list[chosen][1]); put(`sky-${kind}-name`, list[chosen][0]); }
      for (const o of drawers[kind].querySelectorAll('button')) o.setAttribute('aria-pressed', o.dataset.name === chosen);
    }
    put('weather-note', noteOf(app.weatherNow));
  }
  app.on('sun', ({ step }) => { if (!step) dragging = false; if (!step || dragging) show(); }); // the time set by something else ends a drag; in a time lapse of the film the bar is out of sight
  app.on('weather', show); app.on('weather:now', show); app.on('season', show);
  app.on('frame', () => { if (!bar.hidden && bare() !== wasBare) { wasBare = bare(); show(); } }); // the leaves go and come back some seconds after the snow

  // ---- what the visitor asks for ----
  const lies = () => app.weather.state.white > 0 || app.weather.state.bare > 0; // snow on the ground, or leaves still off after it
  /** Snow does not stay on a day with leaves that someone asked for: it is gone at once, with what lies on the ground. */
  function thaw({ month, day }) {
    if (bareOn(month, day)) return;
    if (app.weather.name === 'snow') app.weather.set('clear', { seconds: 0 });
    else if (lies()) { if (app.weatherNow.on) app.weatherNow.follow({ seconds: 0 }); else app.weather.set(app.weather.name, { seconds: 0 }); }
  }
  const follow = () => { if (!app.season) app.setSeason(true); };
  function setDay(d) { follow(); app.setTime(zonedDate({ ...parts(), ...d })); thaw(d); }
  function setSeason(name) {
    const p = parts(), { season, snowed } = lightShown({ ...p, follows: app.season, live: false, weatherNow: false, weather: app.weather.name, bare: app.weather.state.bare });
    if (season === name && !snowed && app.season) return; // it is that season already, perhaps today's
    const [month, day] = SEASON_DAY[name]; setDay({ month, day });
  }
  function rightNow() {
    follow(); app.followTime();
    app.weatherNow.follow(lies() && !bareOn(parts().month, parts().day) ? { seconds: 0 } : undefined);
  }
  const setWeather = name => (name === 'now' ? app.weatherNow.follow() : app.weather.set(name));
  /** While the slider moves the shadows follow four times a second (setTime `step`); they are drawn in full when it is let go. */
  function setMinute(step) {
    const min = +slider.value; dragging = step;
    app.setTime(zonedDate({ ...parts(), hour: Math.floor(min / 60), minute: min % 60, second: 0 }), { step }); if (step) app.invalidate();
  }
  const settle = () => { if (dragging) setMinute(false); };
  slider.oninput = () => setMinute(true); for (const type of ['change', 'blur', 'pointerup', 'pointercancel']) slider.addEventListener(type, settle);
  $('sky-now').onclick = rightNow;
  $('sun-date').onchange = () => { const [year, month, day] = $('sun-date').value.split('-').map(Number); if (year && month && day) setDay({ year, month, day }); else show(); };
  $('sun-clock').onchange = () => { const [hour, minute] = $('sun-clock').value.split(':').map(Number); if (minute >= 0) app.setTime(zonedDate({ ...parts(), hour, minute, second: 0 })); else show(); };
  for (const [kind, list, pick] of [['weather', WEATHER, setWeather], ['season', SEASON, setSeason]]) {
    for (const [name, [word, d]] of Object.entries(list)) {
      const b = document.createElement('button'); b.type = 'button'; b.dataset.name = name; b.innerHTML = `${icon(d)}<span>${word}</span>`;
      b.onclick = () => pick(name); drawers[kind].querySelector('[role=group]').append(b);
    }
    $(`sky-${kind}-open`).onclick = () => draw(drawers[kind].hidden ? kind : null);
  }
  function draw(open) { for (const kind of Object.keys(drawers)) { drawers[kind].hidden = kind !== open; $(`sky-${kind}-open`).setAttribute('aria-expanded', kind === open); } bar.classList.toggle('drawn', !!open); }

  // ---- open and closed ----
  // on a phone it stands clear of the compass and the small map, which change their size; the tour's words stand under it at any width
  const place = () => {
    const from = (sel, side) => { const r = document.querySelector(sel)?.getBoundingClientRect(); return r?.height ? Math.round(side === 'top' ? innerHeight - r.top : r.bottom) : 0; };
    for (const [name, px] of [['--hud-top', from('.hud-left', 'top')], ['--tour-top', from('.tour-card', 'top')], ['--follow-end', from('.follow', 'bottom')]]) bar.style.setProperty(name, `${px}px`);
    const r = bar.getBoundingClientRect(); document.documentElement.style.setProperty('--sky-top', `${Math.round(innerHeight - r.top)}px`); document.documentElement.style.setProperty('--sky-end', `${Math.round(r.bottom)}px`);
  };
  const sizes = new ResizeObserver(place); app.on('tour', () => { if (!bar.hidden) { watch(); place(); } }); app.on('mode', () => { if (!bar.hidden) { watch(); place(); } });
  function watch() { sizes.disconnect(); for (const el of [bar, document.body, ...document.querySelectorAll('.hud-left, .tour-card, .follow')]) sizes.observe(el); }
  function setOpen(open) {
    if (open === !bar.hidden) return;
    const had = bar.contains(document.activeElement);
    if (!open) settle();
    bar.hidden = !open; $('sky-open').setAttribute('aria-expanded', open); draw(null);
    watcher?.destroy(); watcher = null;
    if (!open) { sizes.disconnect(); if (had) home(); return; }
    show(); watch(); place(); opened(bar);
    // the Back of an Android phone closes it, where the browser has the event for that; the page's own history holds one view and no steps
    if (window.CloseWatcher && matchMedia('(pointer: coarse)').matches) { watcher = new CloseWatcher(); watcher.onclose = () => { watcher = null; setOpen(false); }; }
  }
  $('sky-close').onclick = () => setOpen(false);
  addEventListener('keydown', e => {
    if (e.key !== 'Escape' || bar.hidden || !bar.checkVisibility({ visibilityProperty: true }) || !$('info').hidden || e.target.id === 'search' || document.querySelector('dialog[open]')) return;
    setOpen(false); e.stopPropagation();
  }, { capture: true });

  const tell = text => { if (bar.hidden) toast(text); };
  return {
    get open() { return !bar.hidden; }, setOpen,
    /** [ and ] */
    nudge(minutes) { app.setTime(new Date(app.time.date.getTime() + minutes * 60000)); const p = parts(); tell(fmtTime(p.hour, p.minute)); },
    /** U */
    next(step) {
      const name = weathers[(weathers.indexOf(app.weatherNow.on ? 'now' : app.weather.name) + step + weathers.length) % weathers.length];
      setWeather(name); tell(`Weather: ${name === 'now' ? 'now' : WEATHER[name][0].toLowerCase()}`);
    },
  };
}
