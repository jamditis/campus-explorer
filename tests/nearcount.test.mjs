// The headers that tools/viewer-test/nearcount.mjs counts the memory of the tiles from.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { glb, THREE } from './world-rig.mjs';
import { pictureSize, unpacked } from '../tools/viewer-test/nearcount.mjs';

const at = path => readFileSync(new URL(`../${path}`, import.meta.url));

test('the size of a picture comes from its header', () => {
  assert.deepEqual(pictureSize(at('icon-192.png')), [192, 192]);
  const webp = (kind, put) => { const b = Buffer.alloc(32); b.write('RIFF', 0, 'latin1'); b.write('WEBP', 8, 'latin1'); b.write(kind, 12, 'latin1'); put(b); return b; };
  assert.deepEqual(pictureSize(webp('VP8X', b => { b.writeUIntLE(1023, 24, 3); b.writeUIntLE(511, 27, 3); })), [1024, 512]);
  assert.deepEqual(pictureSize(webp('VP8L', b => b.writeUInt32LE((255 << 14 | 2047) >>> 0, 21))), [2048, 256]);
  assert.deepEqual(pictureSize(webp('VP8 ', b => { b.writeUInt16LE(640, 26); b.writeUInt16LE(480, 28); })), [640, 480]);
  const jpeg = Buffer.from([0xff, 0xd8, 0xff, 0xe0, 0, 4, 0, 0, 0xff, 0xc0, 0, 17, 8, 1, 44, 2, 88, 3]); assert.deepEqual(pictureSize(jpeg), [600, 300]);
  assert.throws(() => pictureSize(Buffer.alloc(32)), /neither/);
});

test('a tile holds its arrays once each, a place for every copy of a tree, and the pictures inside and beside it', () => {
  const g = new THREE.BoxGeometry(1, 1, 1), box = g.attributes.position.array.byteLength + g.attributes.normal.array.byteLength + g.attributes.uv.array.byteLength + g.index.count * 2, inside = at('icon-192.png');
  const two = [{ name: 'A', at: [0, 0, 0], size: [1, 1, 1] }, { name: 'B', at: [5, 0, 0], size: [1, 1, 1] }], one = unpacked(glb({ parts: two })); // both draw the same box
  assert.equal(one.geometry, box); assert.deepEqual(one.pictures, []);
  const many = unpacked(glb({ parts: [{ ...two[0], many: [[0, 0, 0], [9, 0, 0], [18, 0, 0]] }] })); assert.equal(many.geometry, box + 3 * 64);
  const asked = [], shown = unpacked(glb({ parts: two, images: ['../tex/a.png'], inside: [inside] }), uri => { asked.push(uri); return at('icon-512.png'); });
  assert.deepEqual(asked, ['../tex/a.png']); assert.deepEqual(shown.pictures, [{ uri: '../tex/a.png', size: [512, 512] }, { uri: null, size: [192, 192] }]);
});
