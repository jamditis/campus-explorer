// The Worker beside the files of the site. Cloudflare gives a file by itself, with the headers of `_headers`; this code runs only for the
// models that are asked for with ?v=HASH (run_worker_first in wrangler.toml) and for a file that is not there. README.md has the rest.
const YEAR = 'public, max-age=31536000, immutable';
const hex = buffer => [...new Uint8Array(buffer)].map(b => b.toString(16).padStart(2, '0')).join('');

export default {
  async fetch(request, env) {
    const res = await env.ASSETS.fetch(request), headers = new Headers(res.headers);
    if (!res.ok && res.status !== 304) { headers.set('Cache-Control', 'no-store'); return new Response(res.body, { status: res.status, headers }); }
    const v = /^[0-9a-f]{12}$/.exec(new URL(request.url).searchParams.get('v') ?? '')?.[0];
    if (!v || res.status !== 200 || request.method !== 'GET') return res;
    // during a release a place can still have the file of the last one: that is given, but nobody may keep it under the new name
    const body = await res.arrayBuffer();
    headers.set('Cache-Control', hex(await crypto.subtle.digest('SHA-256', body)).startsWith(v) ? YEAR : 'no-store');
    return new Response(body, { headers });
  },
};
