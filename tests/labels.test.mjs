import test from 'node:test';
import assert from 'node:assert/strict';
import {
  labelPriority, distanceOpacity, inRange, labelReach, declutter, heldIn, selectStops, tourCaption, southWestOffset, TOURS,
} from '../viewer/labels-math.js';

test('priority ranks kind, then size, then nearness', () => {
  assert.ok(labelPriority('building', 20, 300) > labelPriority('sports', 20, 300));
  assert.ok(labelPriority('sports', 20, 300) > labelPriority('parking', 20, 300));
  assert.equal(labelPriority('station', 20, 300), labelPriority('building', 20, 300));
  assert.ok(labelPriority('building', 50, 300) > labelPriority('building', 10, 300));
  assert.ok(labelPriority('building', 20, 100) > labelPriority('building', 20, 900));
  assert.ok(Number.isFinite(labelPriority('unknown', NaN, 0)));
});

test('distance opacity fades between near and far', () => {
  assert.equal(distanceOpacity(10), 1);
  assert.equal(distanceOpacity(800), 1);
  assert.ok(Math.abs(distanceOpacity(1100) - 0.5) < 1e-9);
  assert.equal(distanceOpacity(1400), 0);
  assert.equal(distanceOpacity(NaN), 0);
});

test('parking shows only close up; minimum hides near labels', () => {
  assert.equal(inRange('parking', 300), true);
  assert.equal(inRange('parking', 400), false);
  assert.equal(inRange('building', 1300), true);
  assert.equal(inRange('building', 1500), false);
  assert.equal(inRange('building', 10, { minimum: 12 }), false);
  assert.equal(inRange('building', 13, { minimum: 12 }), true);
});

test('a name held in the view stands beside the small map, or under it where there is no room', () => {
  const map = { x: 15, y: 23, w: 124, h: 124 }, width = 390;
  assert.deepEqual(heldIn({ x: 150, y: -90, w: 100, h: 30 }, { width, height: 844, blocked: [map] }), { x: 150, y: 8 });
  assert.deepEqual(heldIn({ x: 90, y: -90, w: 100, h: 30 }, { width, height: 844, blocked: [map] }), { x: 147, y: 8 });
  assert.deepEqual(heldIn({ x: 90, y: -90, w: 240, h: 30 }, { width, height: 844, blocked: [map] }), { x: 90, y: 155 });
  assert.deepEqual(heldIn({ x: 200, y: 300, w: 100, h: 30 }, { width, height: 844, blocked: [map] }), { x: 200, y: 300 });
  assert.deepEqual(heldIn({ x: 200, y: 900, w: 100, h: 30 }, { width, height: 844 }), { x: 200, y: 806 });
});

test('walk mode reaches less far than the air; parking never past the reach', () => {
  const walk = labelReach('walk'), air = labelReach('orbit');
  assert.deepEqual(labelReach('fly'), air);
  assert.ok(walk.far < air.far && walk.fadeFrom < walk.far);
  // #266: Valley Regency (x 301, z -297) about 420 m from the model origin, shows from the air, not at eye level
  assert.equal(inRange('building', 420, air), true);
  assert.equal(inRange('building', 420, walk), false);
  assert.equal(inRange('building', 200, walk), true);
  assert.equal(inRange('parking', 300, walk), false);
  assert.equal(inRange('parking', 300, air), true);
  assert.equal(distanceOpacity(walk.far, walk.fadeFrom, walk.far), 0);
});

test('a view from far off reaches past the middle it looks at, and a near one keeps the air reach', () => {
  assert.deepEqual(labelReach('orbit', 747), labelReach('orbit')); // Bloomfield's overview
  const far = labelReach('orbit', 1414); // the campus overview: eye to the middle of the model
  assert.ok(far.fadeFrom > 1244 && far.far > 1414); // the campus's nearest place is 1244 m from that eye
  assert.deepEqual(labelReach('walk', 1414), labelReach('walk'));
});

test('declutter keeps the best label of an overlapping pair', () => {
  const items = [
    { x: 0, y: 0, w: 100, h: 20, priority: 1 },
    { x: 50, y: 5, w: 100, h: 20, priority: 5 },
    { x: 300, y: 0, w: 100, h: 20, priority: 2 },
  ];
  assert.deepEqual(declutter(items), [1, 2]);
});

test('declutter shows forced labels and respects max', () => {
  const items = [
    { x: 0, y: 0, w: 100, h: 20, priority: 9 },
    { x: 10, y: 0, w: 100, h: 20, priority: 0, forced: true },
    { x: 400, y: 0, w: 10, h: 10, priority: 3 },
    { x: 600, y: 0, w: 10, h: 10, priority: 2 },
  ];
  assert.deepEqual(declutter(items, { max: 2 }), [1, 2]);
});

test('declutter skips labels under the interface unless forced', () => {
  const items = [
    { x: 0, y: 0, w: 50, h: 20, priority: 5 },
    { x: 100, y: 0, w: 50, h: 20, priority: 1 },
    { x: 10, y: 0, w: 20, h: 20, priority: 0, forced: true },
  ];
  assert.deepEqual(declutter(items, { blocked: [{ x: 0, y: 0, w: 60, h: 60 }] }), [2, 1]);
});

test('declutter result never overlaps', () => {
  const items = Array.from({ length: 200 }, (_, i) => ({
    x: (i * 37) % 900, y: (i * 53) % 600, w: 60 + (i % 5) * 20, h: 22, priority: (i * 7919) % 101,
  }));
  const shown = declutter(items, { pad: 0 });
  for (const a of shown) {
    for (const b of shown) {
      if (a === b) continue;
      const A = items[a], B = items[b];
      assert.ok(!(A.x < B.x + B.w && B.x < A.x + A.w && A.y < B.y + B.h && B.y < A.y + A.h), `${a} overlaps ${b}`);
    }
  }
});

test('selectStops keeps tour order and skips missing names', () => {
  const places = [{ name: 'Life Hall' }, { name: 'Alexander Kasser Theater' }, { name: 'Somewhere else' }, { name: 'NJ Transit Deck' }];
  assert.deepEqual(selectStops(places, TOURS.montclair).map(p => p.name), ['Alexander Kasser Theater', 'Life Hall', 'NJ Transit Deck']);
  assert.deepEqual(selectStops(null, TOURS.montclair), []);
});

test('tour caption: the name, what it is and when it was built', () => {
  const c = tourCaption({ name: 'Life Hall', kind: 'building', tags: { start_date: '1908' } }, 2, 15);
  assert.equal(c.title, 'Life Hall');
  assert.equal(c.counter, '3 of 15');
  assert.deepEqual(c.details, ['Building', 'Built 1908']);
  assert.deepEqual(tourCaption({ name: 'X', kind: 'parking', tags: {} }, 0, 1).details, ['Parking']);
  assert.deepEqual(tourCaption({ name: 'X', kind: 'building', use: 'church', built: { year: 'from 1797' } }, 0, 1).details, ['Church', 'Built from 1797'], 'its use and its year, where they are known');
  const says = (tags, more) => tourCaption({ name: 'X', kind: 'building', tags, ...more }, 0, 1).details; assert.deepEqual(says({ building: 'yes', amenity: 'theatre' }, { opened: { year: '2004' } }), ['Theater', 'Opened 2004']);
  assert.deepEqual([{ building: 'university' }, { building: 'dormitory' }, { leisure: 'ice_rink' }, { building: 'yes' }].map(t => says(t)[0]), ['University building', 'Residence hall', 'Ice rink', 'Building']);
});

test('south-west offset sits west and south of the target', () => {
  const o = southWestOffset(40);
  assert.ok(o.dx < 0 && o.dz > 0 && o.dy > 0);
  assert.ok(Math.abs(Math.hypot(o.dx, o.dz) - 96 * 0.8) < 1e-9);
});

test('labels show the university\'s short name where it has one, else the whole name', async () => {
  const { labelText } = await import('../viewer/labels-math.js');
  assert.equal(labelText('Center for Computing and Information Science'), 'CCIS');
  assert.equal(labelText('Center for Environmental and Life Sciences'), 'CELS');
  assert.equal(labelText('School of Nursing/The Graduate School'), 'School of Nursing/The Graduate School');
});
