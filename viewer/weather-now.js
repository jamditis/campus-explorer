// The weather in Montclair now: the newest report from the airport in Caldwell, 4 miles west of the campus, by the
// National Weather Service, as one of the viewer's weathers. api.weather.gov is the one other host the viewer asks
// (docs/VIEWER.md "Weather"): one public address, with nothing about the visitor or the view in it. No answer, or no
// report younger than three hours: a clear sky. A weather someone chooses ends it, and nobody is asked any more.

export const REPORTS = 'https://api.weather.gov/stations/KCDW/observations?limit=12'; // one every 5 minutes: the last hour
export const ASK_MS = 10 * 60000; // how often it asks while the page is in front
const WAIT_MS = 8000, OLD_MS = 3 * 3600000, JUST_MS = 45 * 60000, AHEAD_MS = 10 * 60000; // AHEAD_MS: a visitor's clock that is behind

export async function getReports() {
  const res = await fetch(REPORTS, { credentials: 'omit', referrerPolicy: 'no-referrer', signal: AbortSignal.timeout(WAIT_MS) });
  if (!res.ok) throw new Error(`weather.gov: ${res.status}`);
  return res.json();
}

// ---- a report, as api.weather.gov gives it (the words of a METAR) ----
const SNOW = ['snow', 'snow_grains', 'snow_pellets', 'ice_pellets'], RAIN = ['rain', 'drizzle', 'hail'];
const FOG = ['fog', 'fog_mist'], BLIND_M = 1000; // fog is what hides a kilometre; under a thin or patchy one the sky shows
const LAYER = { FEW: ['clear', 'mostly clear'], SCT: ['cloudy', 'partly cloudy'], BKN: ['cloudy', 'mostly cloudy'], OVC: ['overcast', 'overcast'], VV: ['overcast', 'overcast'] }; // thin to thick
const AMOUNT = { light: 0.5, heavy: 1.5 };
const listOf = v => (Array.isArray(v) ? v.filter(o => o && typeof o === 'object') : []);
const valueOf = q => (Number.isFinite(q?.value) ? q.value : null);

/** What falls on the airport, or the fog on it: { name, amount, words }, or null when it is only the sky. */
function fallOf(p) {
  const here = listOf(p.presentWeather).filter(w => !w.inVicinity), has = kinds => here.find(w => kinds.includes(w.weather)), temp = valueOf(p.temperature);
  if (has(['thunderstorms'])) return { name: 'storm', amount: 1, words: 'thunderstorm' };
  const unknown = has(['unknown']), cold = temp !== null && temp < 1.5; // `unknown`: the sensor saw something fall
  const snow = has(SNOW) ?? (cold ? unknown : undefined), rain = has(RAIN) ?? (cold ? undefined : unknown), w = snow && (cold || !rain) ? snow : rain;
  if (w) {
    const how = w.intensity in AMOUNT ? `${w.intensity} ` : '', what = w === snow ? (w.weather === 'ice_pellets' ? 'sleet' : 'snow') : w.weather === 'drizzle' ? 'drizzle' : 'rain';
    return { name: w === snow ? 'snow' : 'rain', amount: (AMOUNT[w.intensity] ?? 1) * (what === 'drizzle' ? 0.6 : 1), words: how + what };
  }
  const sight = valueOf(p.visibility);
  return has(FOG) && sight !== null && sight < BLIND_M ? { name: 'fog', amount: 1, words: 'fog' } : null;
}
function skyOf(p) {
  const seen = listOf(p.cloudLayers).map(l => l.amount), top = Object.keys(LAYER).findLast(k => seen.includes(k)), [name, words] = LAYER[top] ?? ['clear', 'clear'];
  return { name, amount: 1, words };
}

/** The wind of a report in m/s: { speed, gust, from }, `from` a bearing or null when it shifts, `gust` half more than the wind when it names none. Null when the instrument gave no wind. */
export function windOf(p) {
  const speed = valueOf(p.windSpeed), from = valueOf(p.windDirection), gust = valueOf(p.windGust); if (speed === null || speed < 0) return null;
  return { speed: speed / 3.6, gust: Math.max(gust === null ? 1.5 * speed : gust, speed) / 3.6, from };
}

/**
 * The weather of the newest report that says something, from the service's list. `after`: what stopped falling within
 * the last 45 minutes, so that the campus is still wet from it. `temp` in degrees Fahrenheit, `at` in ms, `wind` as windOf.
 * @returns {{ name: string, amount: number, words: string, temp: number | null, at: number, after: string | null, wind: { speed: number, gust: number, from: number | null } | null } | null}
 */
export function readReports(data, now = Date.now()) {
  const list = listOf(data?.features).map(f => f.properties).filter(p => listOf(p?.cloudLayers).length || listOf(p?.presentWeather).length)
    .map(p => ({ p, at: Date.parse(p.timestamp) })).filter(({ at }) => now - at < OLD_MS && at - now < AHEAD_MS).sort((a, b) => b.at - a.at);
  if (!list.length) return null;
  const [{ p, at }] = list, fall = fallOf(p), temp = valueOf(p.temperature);
  const was = fall ? null : list.filter(r => now - r.at < JUST_MS).map(r => fallOf(r.p)?.name).find(n => n && n !== 'fog') ?? null;
  return { ...fall ?? skyOf(p), temp: temp === null ? null : Math.round(temp * 1.8 + 32), at, after: was, wind: windOf(p) };
}

/** The panel's word on the weather shown. `clock`: the report's time in Montclair. */
export function noteOf({ on, asking, report }, clock = '') {
  if (!on) return 'Made up for the view. Now shows the weather in Montclair as it is.';
  if (!report) return asking ? 'Asking the National Weather Service…' : 'No report from the National Weather Service just now, so the sky is clear.';
  const { words, temp, wind } = report, mph = wind && Math.round(wind.speed / 0.44704);
  return `${words[0].toUpperCase()}${words.slice(1)}${temp === null ? '' : `, ${temp} °F`}${wind ? (mph ? `, wind ${mph} mph` : ', no wind') : ''} at ${clock}. National Weather Service, Caldwell airport.`;
}

/**
 * Keeps the campus under the actual weather while `on`. Emits 'weather:now' { on, asking, report }. `get`, `now`:
 * node --test puts its own answer and clock in.
 */
export function createWeatherNow(app, { get = getReports, now = Date.now } = {}) {
  let on = false, asking = false, askedAt = -Infinity, report = null;
  const tell = () => app.emit('weather:now', { on, asking, report });
  /** The report over the campus: there at once while the loading screen hides it, else as a change to watch. */
  function show(seconds = app.covered || !app.state.ready ? 0 : 6) {
    app.weather.set(report?.name ?? 'clear', { by: 'live', amount: report?.amount ?? 1, wind: report?.wind ?? null, seconds, after: seconds ? null : report?.after ?? null });
  }
  async function ask() {
    askedAt = now(); asking = true; tell();
    let answer = null; try { answer = readReports(await get(), now()); } catch { /* no answer: the last report while it is not old, then a clear sky */ }
    asking = false; report = answer ?? (report && now() - report.at < OLD_MS ? report : null);
    if (on) show();
    tell();
  }
  /** Back to the actual weather: the report in hand now, a new one when that is old; with neither, a clear sky. */
  function follow({ seconds } = {}) {
    if (on) return; on = true;
    const due = !asking && now() - askedAt >= ASK_MS;
    if (report || !(asking || due)) show(seconds); // an answer on its way takes the weather that was chosen away itself
    if (due) ask(); else tell();
  }
  app.on('weather', ({ by }) => { if (on && by !== 'live') { on = false; tell(); } });
  app.on('frame', () => { if (on && !asking && now() - askedAt >= ASK_MS) ask(); }); // no frames, so no questions, while the page is hidden
  return { follow, get on() { return on; }, get asking() { return asking; }, get report() { return report; } };
}
