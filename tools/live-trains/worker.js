// The relay for live train delays: GET /msu.json. README.md says how it works and how to deploy it.
import { getToken, getTrains, newYorkDay } from './njtransit.js';

const SITES = ['https://jamditis.github.io', 'https://redhawk.world'];
// The viewer shows whole minutes. Only the first request with a new token comes sooner, so that a visitor waits less.
const EVERY = 2 * 60000, NEW_TOKEN = 30000, KEEP = 10 * 60000, HOUR = 3600000, TOKENS_A_DAY = 5;

export default {
  async fetch(request, env) {
    const origin = request.headers.get('Origin') ?? '';
    const local = env.DEV === '1' && /^http:\/\/localhost(:\d+)?$/.test(origin);
    const headers = { 'Access-Control-Allow-Origin': local || SITES.includes(origin) ? origin : SITES[0], Vary: 'Origin', 'Cache-Control': 'no-store' };
    if (new URL(request.url).pathname !== '/msu.json') return new Response(null, { status: 404, headers });
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: { ...headers, 'Access-Control-Allow-Methods': 'GET, OPTIONS' } });
    if (request.method !== 'GET') return new Response(null, { status: 405, headers: { ...headers, Allow: 'GET, OPTIONS' } });
    let answer = null;
    try {
      // The visitor's request stays here: the object gets a bare one, without an address.
      const res = await env.LIVE.get(env.LIVE.idFromName('msu')).fetch('https://live/');
      if (res.ok) answer = await res.text();
    } catch { /* the object is over its daily limit: the visitor gets the 503 below */ }
    headers['Content-Type'] = 'application/json';
    if (!answer) return new Response('{"error":"no live data"}', { status: 503, headers });
    return new Response(answer, { headers: { ...headers, 'Cache-Control': 'public, max-age=30' } });
  },
};

/** The one object that asks NJ Transit. It keeps the token and the last good answer. */
export class LiveTrains {
  constructor(ctx, env) {
    this.storage = ctx.storage;
    this.env = env;
    this.turn = null;
  }

  async fetch() {
    // Visitors who come while a request is out wait for the same one. No error text leaves this line.
    this.turn ??= this.ask().catch(() => {}).finally(() => { this.turn = null; });
    await this.turn;
    const a = this.state?.answer;
    if (!a || Date.now() - a.asOf > KEEP) return new Response(null, { status: 503 });
    return Response.json({ asOf: new Date(a.asOf).toISOString().replace('.000Z', 'Z'), trains: a.trains });
  }

  /** At most one request to NJ Transit, and none within EVERY of the last: for a token if there is none, else for the trains. */
  async ask() {
    const s = this.state ??= await this.storage.get('state') ?? { askedAt: 0, failures: 0, stopUntil: 0, tokenDay: '', tokens: 0 };
    const now = Date.now(), { NJT_USERNAME, NJT_PASSWORD } = this.env;
    if (now - s.askedAt < (s.token && !s.tokenWorked ? NEW_TOKEN : EVERY) || !NJT_USERNAME || !NJT_PASSWORD) return;
    if (!s.token) {
      const day = newYorkDay(now); // NJ Transit counts from midnight
      if (s.tokenDay !== day) Object.assign(s, { tokenDay: day, tokens: 0 });
      if (now < s.stopUntil || s.tokens >= TOKENS_A_DAY) return;
      s.tokens++;
    }
    // Written before the request, so that a restart of the object can not ask again too soon.
    s.askedAt = now;
    await this.storage.put('state', s);
    if (!s.token) {
      s.token = await getToken(NJT_USERNAME, NJT_PASSWORD).catch(() => null);
      s.tokenWorked = false;
      if (!s.token) this.failed(now);
    } else {
      const answer = await getTrains(s.token, now);
      if (answer) {
        Object.assign(s, { tokenWorked: true, failures: 0 });
        if (!(s.answer?.asOf > answer.asOf)) s.answer = answer; // older data never takes the place of newer
      } else {
        s.token = null;
        if (!s.tokenWorked) this.failed(now); // a new token that never worked; an old one just ran out
      }
    }
    await this.storage.put('state', s);
  }

  /** Two failures in a row to get a token that works: no more until the next hour. */
  failed(now) {
    const s = this.state;
    if (++s.failures < 2) return;
    s.failures = 0;
    s.stopUntil = (Math.floor(now / HOUR) + 1) * HOUR;
  }
}
