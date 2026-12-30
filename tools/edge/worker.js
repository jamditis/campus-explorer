// redhawk.world: the site of GitHub Pages at its own address, kept in Cloudflare's cache near the visitor. README.md says how to deploy it.
// The address at github.io stays as it is: nothing is redirected, and nobody's stored copy is lost.
const PAGES = 'https://jamditis.github.io', ROOT = '/campus-explorer', HOME = 'redhawk.world';
const YEAR = 'public, max-age=31536000, immutable';
const HASHED = /^\/models\/main\/(tex|geo)\//; // names with a hash of what is in them (sw.js)

const hex = buffer => [...new Uint8Array(buffer)].map(b => b.toString(16).padStart(2, '0')).join('');

/** An answer of GitHub Pages without the headers that speak of its own servers. */
function clean(res, cacheControl) {
  const headers = new Headers();
  for (const name of ['Content-Type', 'ETag', 'Last-Modified', 'Content-Range', 'Accept-Ranges']) if (res.headers.has(name)) headers.set(name, res.headers.get(name));
  headers.set('Cache-Control', cacheControl);
  headers.set('X-Content-Type-Options', 'nosniff');
  return headers;
}

export default {
  async fetch(request, _env, ctx) {
    const url = new URL(request.url);
    if (url.hostname !== HOME || url.protocol !== 'https:') return Response.redirect(`https://${HOME}${url.pathname}${url.search}`, 301);
    if (request.method !== 'GET' && request.method !== 'HEAD') return new Response(null, { status: 405, headers: { Allow: 'GET, HEAD' } });
    const from = `${PAGES}${ROOT}${url.pathname}${url.search}`, v = /^[0-9a-f]{12}$/.exec(url.searchParams.get('v') ?? '')?.[0];
    if (HASHED.test(url.pathname) || (v && url.pathname.startsWith('/models/'))) return forever(request, from, v, ctx);

    const headers = new Headers();
    for (const name of ['If-None-Match', 'If-Modified-Since', 'Range']) if (request.headers.has(name)) headers.set(name, request.headers.get(name));
    // a minute in the cache: a release is at every visitor soon, and a crowd still asks GitHub once
    const res = await fetch(from, { method: request.method, headers, redirect: 'manual', cf: { cacheEverything: true, cacheTtlByStatus: { '200-299': 60, '300-599': 0 } } });
    const to = res.headers.get('Location');
    if (to) return Response.redirect(new URL(to, from).href.replace(PAGES + ROOT, `https://${HOME}`), 302);
    const out = clean(res, res.ok || res.status === 304 ? 'public, max-age=60' : 'no-store');
    // no-transform: Cloudflare else writes its analytics script into a page, and the site has none (SECURITY.md)
    if (/^text\/html/.test(res.headers.get('Content-Type') ?? '')) out.append('Cache-Control', 'no-transform');
    return new Response(res.body, { status: res.status, headers: out });
  },
};

/** A file that never changes under its name. One whose content is not what `v` names (a release half way out) is given, but not kept. */
async function forever(request, from, v, ctx) {
  const key = new Request(request.url, { headers: request.headers }), kept = await caches.default.match(key);
  if (kept) return request.method === 'HEAD' ? new Response(null, kept) : kept;
  const res = await fetch(from, { redirect: 'manual', cf: { cacheTtl: 0 } });
  if (res.status !== 200) return new Response(null, { status: res.status < 400 ? 404 : res.status, headers: { 'Cache-Control': 'no-store' } });
  const body = await res.arrayBuffer(), good = !v || hex(await crypto.subtle.digest('SHA-256', body)).startsWith(v);
  const answer = new Response(body, { headers: clean(res, good ? YEAR : 'no-store') });
  if (good) ctx.waitUntil(caches.default.put(new Request(request.url), answer.clone()));
  return request.method === 'HEAD' ? new Response(null, answer) : answer;
}
