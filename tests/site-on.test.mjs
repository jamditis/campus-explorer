// The command that builds the site on the freest machine (tools/web-export/site_on.sh), with an `ssh`, an `npm` and a `gh` that stand in for the others
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { chmodSync, cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const TOOL = fileURLToPath(new URL('../tools/web-export/site_on.sh', import.meta.url));
/** A checkout with a small site.sh, its `origin`, and the stand-ins. `says`: free threads and build folders of each machine. */
function fleet(t, says) {
  const dir = mkdtempSync(join(tmpdir(), 'site-on-')), at = (...p) => join(dir, ...p), R = at('checkout'), web = join(R, 'tools/web-export');
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const git = (...a) => execFileSync('git', ['-C', R, '-c', 'user.name=t', '-c', 'user.email=t@example.com', ...a], { encoding: 'utf8' }).trim();
  mkdirSync(at('bin')); mkdirSync(at('home')); mkdirSync(web, { recursive: true }); cpSync(TOOL, join(web, 'site_on.sh'));
  writeFileSync(join(web, 'package-lock.json'), '{}'); writeFileSync(join(web, 'site.sh'), 'rm -rf "$1"; mkdir -p "$1/sub"; cp page* "$1/"; echo same > "$1/sub/big"; echo built >> "$LOD_CACHE/builds"\n');
  writeFileSync(join(R, 'page'), 'old'); writeFileSync(join(R, 'page-gone'), 'x');
  git('init', '-q', '-b', 'main'); git('add', '-A'); git('commit', '-qm', 'one'); execFileSync('git', ['clone', '-q', '--bare', R, at('origin')]); git('remote', 'add', 'origin', at('origin')); git('fetch', '-q', 'origin');
  const put = (name, text) => { writeFileSync(at('bin', name), `#!/usr/bin/env bash\n${text}\n`); chmodSync(at('bin', name), 0o755); };
  put('ssh', `for h in halo legion2025 a4000 shitbox; do case " $* " in *" $h "*) break;; esac; done; case "$*" in *' places') cat "${dir}/says-$h" 2> /dev/null; exit;; esac; echo "$h" >> "${dir}/went"; if [ -e "${dir}/used-$h" ]; then echo "==exit 69"; else exec bash -s; fi`);
  put('npm', 'exit 0'); put('jawn-ops', 'while [ "$1" != -- ]; do shift; done; shift; exec "$@"'); put('gh', `if [ "$1" = api ]; then cat "${dir}/run" 2> /dev/null; else while [ "$1" != --dir ]; do shift; done; mkdir -p "$2"; cp "${dir}/site.tar" "$2/"; fi`);
  for (const [h, s] of Object.entries(says)) writeFileSync(at(`says-${h}`), `${s}\n`);
  const env = { ...process.env, HOME: at('home'), PATH: `${at('bin')}:${process.env.PATH}`, SITE_SELF: 'other', GIT_CONFIG_COUNT: '1', GIT_CONFIG_KEY_0: `url.${at('origin')}.insteadOf`, GIT_CONFIG_VALUE_0: 'https://github.com/jamditis/campus-explorer.git' };
  return { at, R, git, run: (...a) => spawnSync('bash', [join(web, 'site_on.sh'), ...a], { env, encoding: 'utf8', timeout: 60000 }), read: p => readFileSync(at(p), 'utf8').trim() };
}

test('site_on.sh: the working tree with its changes is built on the machine with the most free threads, and only the new state stands in OUT', t => {
  const f = fleet(t, { halo: '3 3', legion2025: '30 0', a4000: '14 1' });
  writeFileSync(join(f.R, 'page'), 'changed'); rmSync(join(f.R, 'page-gone')); writeFileSync(join(f.R, 'page-new'), 'new'); mkdirSync(f.at('out')); writeFileSync(f.at('out/left'), 'from an earlier build');
  const r = f.run(f.at('out')); assert.equal(r.status, 0, r.stderr); assert.equal(f.read('went'), 'a4000', 'Legion has no build folder free');
  assert.equal(f.read('out/page'), 'changed'); assert.equal(f.read('out/page-new'), 'new'); assert.equal(f.read('out/sub/big'), 'same'); for (const gone of ['left', 'page-gone']) assert.ok(!existsSync(f.at('out', gone)), gone);
  writeFileSync(join(f.R, 'page'), 'again'); const s = f.run(f.at('out')); assert.equal(s.status, 0, s.stderr); assert.equal(f.read('out/page'), 'again'); assert.equal(f.read('home/.cache/campus-site/1/cache/builds'), 'built\nbuilt', 'the cache stays there');
});

test('site_on.sh: halo gets no build while it has more work than threads', t => {
  const f = fleet(t, { halo: '-4 3', shitbox: '-6 1' }); writeFileSync(join(f.R, 'page'), 'changed');
  assert.equal(f.run(f.at('out')).status, 0); assert.equal(f.read('went'), 'shitbox');
});

test('site_on.sh: a machine that somebody uses by now hands the build on; a name is heeded', t => {
  const f = fleet(t, { halo: '9 3', legion2025: '30 3' }); writeFileSync(f.at('used-legion2025'), ''); writeFileSync(join(f.R, 'page'), 'changed');
  const r = f.run(f.at('out')); assert.equal(r.status, 0, r.stderr); assert.equal(f.read('went'), 'legion2025\nhalo'); assert.equal(f.read('out/page'), 'changed');
  assert.equal(f.run('--on', 'legion2025', f.at('two')).status, 69); assert.ok(!existsSync(f.at('two')));
});

test('site_on.sh: a commit that GitHub has built is fetched, and one with changes is not', t => {
  const f = fleet(t, { halo: '9 3' }); mkdirSync(f.at('_site')); writeFileSync(f.at('_site/page'), 'from GitHub'); execFileSync('tar', ['-cf', f.at('site.tar'), '-C', f.at('.'), '_site']); writeFileSync(f.at('run'), '12\n');
  assert.equal(f.run(f.at('out')).status, 0); assert.equal(f.read('out/page'), 'from GitHub'); assert.ok(!existsSync(f.at('went')));
  writeFileSync(join(f.R, 'page'), 'changed'); assert.equal(f.run(f.at('out')).status, 0); assert.equal(f.read('out/page'), 'changed');
  assert.equal(f.run('--commit', 'HEAD', f.at('out')).status, 0); assert.equal(f.read('out/page'), 'from GitHub');
});
