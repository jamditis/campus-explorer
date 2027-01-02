// The site that a pull request tested, taken for its merge (tools/ci/tested_site.sh), with a stand-in for gh
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { chmodSync, existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { execFileSync, spawnSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url)), tree = execFileSync('git', ['rev-parse', 'HEAD^{tree}'], { cwd: root, encoding: 'utf8' }).trim();
const HEAD = 'a'.repeat(40), RUN = { id: 7, head_sha: HEAD, event: 'pull_request', conclusion: 'success', head_repository: { id: 1 }, repository: { id: 1 } };
const skip = ['jq', 'unzip'].some(c => spawnSync(c, ['--help']).error) && 'jq or unzip is not installed';

/** Runs the script; `run` and `artifact` change what GitHub says. */
function take(t, { run = {}, artifact = {} } = {}) {
  const dir = mkdtempSync(join(tmpdir(), 'tested-site-')); t.after(() => rmSync(dir, { recursive: true }));
  const at = f => join(dir, f); writeFileSync(at('site.tar'), 'the site');
  execFileSync('python3', ['-c', 'import sys, zipfile; zipfile.ZipFile(sys.argv[2], "w").write(sys.argv[1], "site.tar")', at('site.tar'), at('a.zip')]);
  const digest = `sha256:${createHash('sha256').update(readFileSync(at('a.zip'))).digest('hex')}`;
  writeFileSync(at('runs'), JSON.stringify({ workflow_runs: [{ ...RUN, ...run }] }));
  const one = { id: 9, name: `site-${tree}`, expired: false, digest, ...artifact }; writeFileSync(at('artifacts'), JSON.stringify({ artifacts: one.name === `site-${tree}` ? [one] : [] }));
  // gh api PATH [--jq FILTER]: the real one asks for the name, so the list has no other
  writeFileSync(at('gh'), `#!/bin/bash\ncase $2 in */zip) cat "${dir}/a.zip";; */artifacts?name=site-${tree}) jq -r "$4" "${dir}/artifacts";; *ci.yml/runs?*) jq -r "$4" "${dir}/runs";; *) exit 1;; esac\n`); chmodSync(at('gh'), 0o755);
  const r = spawnSync('bash', [join(root, 'tools/ci/tested_site.sh'), HEAD, at('out.tar')], { cwd: root, encoding: 'utf8',
    env: { ...process.env, PATH: `${dir}:${process.env.PATH}`, GITHUB_REPOSITORY: 'o/r', GITHUB_OUTPUT: at('output'), GITHUB_STEP_SUMMARY: at('summary') } });
  return { ...r, found: existsSync(at('output')) && /^found=true$/m.test(readFileSync(at('output'), 'utf8')), site: existsSync(at('out.tar')) && readFileSync(at('out.tar'), 'utf8') };
}

test('a merge takes the site that its pull request tested', { skip }, t => {
  const r = take(t); assert.equal(r.status, 0, r.stderr); assert.equal(r.found, true, r.stdout); assert.equal(r.site, 'the site');
});

test('anything that is missing or does not fit means a build, with the reason', { skip }, t => {
  const no = { 'a fork': { run: { head_repository: { id: 2 } } }, 'a failed run': { run: { conclusion: 'failure' } }, 'another commit': { run: { head_sha: 'b'.repeat(40) } }, 'a push': { run: { event: 'push' } },
    'other files': { artifact: { name: 'site-0' } }, 'an old one': { artifact: { expired: true } }, 'no digest': { artifact: { digest: null } }, 'other bytes': { artifact: { digest: `sha256:${'0'.repeat(64)}` } } };
  for (const [what, change] of Object.entries(no)) { const r = take(t, change); assert.equal(r.status, 0, r.stderr); assert.equal(r.found, false, what); assert.equal(r.site, false, what); assert.match(r.stdout, /^The site is built here: ./, what); }
});
