import { test } from 'node:test';
import assert from 'node:assert/strict';
import { startupProfile, softwareRendererHint } from '../viewer/startup-profile.js';

const desktop = { lite: null, phone: false };

test('software WebGL uses lite and low even when memory reports 8 GB', () => {
  for (const renderer of ['ANGLE (Google, SwiftShader Device (Subzero))', 'llvmpipe (LLVM 20)', 'Microsoft Basic Render Driver']) {
    assert.deepEqual(startupProfile({ ...desktop, memory: 8, renderer }), { profile: 'lite', quality: 'low' });
  }
});

test('memory and processor hints limit startup without the WebGL debug extension', () => {
  assert.equal(startupProfile({ ...desktop, memory: 4 }).profile, 'lite');
  assert.equal(startupProfile({ ...desktop, cores: 2 }).profile, 'lite');
  assert.equal(startupProfile({ ...desktop, memory: 8, cores: 2 }).profile, 'full');
});

test('ordinary desktops retain their defaults even with no hardware hints', () => {
  for (const hints of [{}, { memory: 8, renderer: 'ANGLE (Intel, Iris Xe Graphics)' }]) {
    assert.deepEqual(startupProfile({ ...desktop, ...hints }), { profile: 'full', quality: 'medium' });
  }
});

test('URL overrides and existing quality choices keep priority', () => {
  assert.deepEqual(startupProfile({ ...desktop, lite: '0', renderer: 'SwiftShader' }), { profile: 'full', quality: 'medium' });
  assert.deepEqual(startupProfile({ ...desktop, lite: '1', quality: 'high', saved: 'medium' }), { profile: 'lite', quality: 'high' });
  assert.deepEqual(startupProfile({ lite: '0', phone: true }), { profile: 'full', quality: 'low' });
  assert.deepEqual(startupProfile({ lite: null, phone: true, saved: 'high' }), { profile: 'lite', quality: 'high' });
});

test('a masked or unavailable renderer hint does not prevent startup', () => {
  assert.equal(softwareRendererHint({ getExtension: () => null, getParameter: () => 'WebKit WebGL' }), 'WebKit WebGL');
  assert.equal(softwareRendererHint({ getExtension() { throw Error('not available'); } }), '');
  assert.equal(softwareRendererHint({ getExtension: () => ({ UNMASKED_RENDERER_WEBGL: 9 }), getParameter: n => n === 9 ? 'SwiftShader' : '' }), 'SwiftShader');
});
