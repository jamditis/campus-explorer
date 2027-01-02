import { test } from 'node:test';
import assert from 'node:assert/strict';
import { builtRooms, builtIndoor } from './built-rooms.mjs';
import { parsePaths } from '../viewer/route-math.js';
import { parseIndoor, indoorPath, roomRoute, nearestNode, changeWords, STAIR, LIFT, STAIR_COST, LIFT_COST } from '../viewer/indoor-math.js';
import { parseRooms, roomPlaces } from '../viewer/rooms-math.js';

const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg}: ${a} vs ${b}`);

// A path along z = 0 from x = 0 to x = 100. A two-floor hall north of it (z -10 .. -30) with two entrances:
// west (cut into the model) and east (not cut). Floor 1 nodes 0..3, floor 2 nodes 4..6.
//   floor 1: 0 west door (10, -12) - 1 (50, -12) - 2 east door (90, -12); 3 stair/lift landing (50, -20) off 1
//   floor 2: 4 landing (50, -20) by stair from 3, 5 lift landing (52, -20) by lift from 3; 6 room 201 (80, -25)
const outdoor = parsePaths({ nodes: [0, 0, 50, 0, 100, 0], edges: [[0, 1, 0, 0], [1, 2, 0, 0]], entrances: [] });
const json = {
  buildings: [{
    id: 'hall', building: 'Test Hall', short: 'TH', osm: 'way/1',
    levels: [{ floor: 1, y: 100 }, { floor: 2, y: 104 }],
    nodes: [10, -12, 1, 50, -12, 1, 90, -12, 1, 50, -20, 1, 50, -20, 2, 52, -20, 2, 80, -25, 2],
    edges: [[0, 1, 0], [1, 2, 0], [1, 3, 0], [3, 4, STAIR], [3, 5, LIFT], [4, 5, 0], [4, 6, 0], [9, 1, 0], [0, 1, 7]],
    entrances: [{ name: 'west', node: 0, x: 10, z: -9, cut: true }, { name: 'east', node: 2, x: 90, z: -9, cut: false }, { name: 'bad', node: 99, x: 0, z: 0 }],
    rooms: [{ name: '201', node: 6 }, { name: '101', node: 2, door: false }, { name: '102', node: 2 }],
  }],
};
const indoor = parseIndoor(json);
const hall = indoor.get('Test Hall');
const room201 = { name: 'TH 201', kind: 'room', building: 'Test Hall', number: '201', floor: 2, x: 80, z: -25 };

test('parseIndoor keeps good edges, entrances and rooms', () => {
  assert.equal(hall.x.length, 7);
  assert.equal(hall.edges.length, 7); // the edge to a missing node and the one of no known kind are dropped
  assert.equal(hall.entrances.length, 2);
  assert.equal(hall.rooms.get('101').door, false);
  assert.equal(hall.levels.get(2), 104);
  assert.equal(parseIndoor(null).size, 0);
  assert.equal(parseIndoor({ buildings: [{ building: 'x', nodes: [1, 2] }] }).size, 0);
});

test('indoor path takes the stairs, or the lift when step-free', () => {
  const p = indoorPath(hall, 0, 6);
  assert.deepEqual(p.nodes, [0, 1, 3, 4, 6]);
  assert.deepEqual(p.changes, [{ at: 3, kind: STAIR, from: 1, to: 2 }]);
  near(p.cost, 40 + 8 + STAIR_COST + Math.hypot(30, 5), 1e-9, 'cost');
  const f = indoorPath(hall, 0, 6, { stepFree: true });
  assert.deepEqual(f.nodes, [0, 1, 3, 5, 4, 6]);
  assert.equal(f.changes[0].kind, LIFT);
  near(f.cost, 40 + 8 + LIFT_COST + 2 + Math.hypot(30, 5), 1e-9, 'cost');
  assert.equal(changeWords(LIFT, 2, 1), 'Take the lift down to floor 1');
  assert.equal(changeWords(STAIR, 1, 2), 'Take the stairs to floor 2');
});

test('a room route enters by the cut door and runs on indoors with floor heights', () => {
  const r = roomRoute(outdoor, indoor, { x: 90, z: 2 }, room201);
  // the east door is nearer but not cut: the route goes round to the west one
  assert.equal(r.indoor.entrance, 'west');
  assert.equal(r.indoor.cut, true);
  assert.equal(r.indoor.floor, 2);
  assert.deepEqual(r.points.at(-1), [80, -25, 104]);
  const enter = r.indoor.events.find(e => e.kind === 'enter');
  assert.deepEqual(r.points[enter.index], [10, -9]);
  const ride = r.indoor.events.find(e => e.kind === STAIR);
  assert.equal(ride.text, 'Take the stairs to floor 2');
  assert.deepEqual(r.points[ride.index], [50, -20, 100]);
  assert.deepEqual(r.points[ride.to], [50, -20, 104]);
  assert.equal(r.steps, false); // outdoors only: the stairs inside are an event
  near(r.length, 80 + 9 + 3 + 40 + 8 + Math.hypot(30, 5), 1e-6, 'walked: path, to the door, the door to the inside, then inside');
  const free = roomRoute(outdoor, indoor, { x: 90, z: 2 }, room201, { stepFree: true });
  assert.equal(free.indoor.events.find(e => e.kind !== 'enter').kind, LIFT);
});

test('a step-free route never takes an entrance above steps, and says so when there is no other', () => {
  const [west, ...others] = json.buildings[0].entrances, ask = (entrances, stepFree) => roomRoute(outdoor, parseIndoor({ buildings: [{ ...json.buildings[0], entrances }] }), { x: 90, z: 2 }, room201, { stepFree });
  assert.equal(ask([{ ...west, stairs: true }, ...others], false).steps, true); // told as Stairs
  assert.notEqual(ask([{ ...west, stairs: true }, ...others], true).indoor.entrance, 'west');
  assert.deepEqual(ask([{ ...west, stairs: true }], true), { stairsOnly: true });
});

test('with no cut door the route ends at the best entrance and tells the walk inside', () => {
  const only = parseIndoor({ buildings: [{ ...json.buildings[0], entrances: [{ name: 'east', node: 2, x: 90, z: -9, cut: false }, { name: 'west', node: 0, x: 10, z: -9, cut: false }] }] });
  const r = roomRoute(outdoor, only, { x: 0, z: 2 }, room201);
  assert.equal(r.indoor.cut, false);
  assert.equal(r.indoor.entrance, 'west'); // nearer to the walker and the room's stair
  assert.deepEqual(r.points.at(-1), [10, -9]);
  assert.deepEqual(r.indoor.events, []);
  assert.ok(r.indoor.length > 70);
});

test('from inside the building the route starts on the walker\'s floor', () => {
  const r = roomRoute(outdoor, indoor, { x: 49, z: -13 }, room201, { inside: { floor: 1, room: null } });
  // the graph knows no walls: the route starts at the nearest node, not with a line from the walker
  assert.deepEqual(r.points[0], [50, -12, 100]);
  assert.equal(r.indoor.entrance, null);
  assert.equal(r.indoor.events[0].kind, STAIR);
  // standing in a room: its node, though another node is nearer (it may lie behind a wall)
  const own = roomRoute(outdoor, indoor, { x: 62, z: -12 }, room201, { inside: { floor: 1, room: '102' } });
  assert.deepEqual(own.points[0], [90, -12, 100]);
  // the nearest node is in the same hall: the route starts there, not at a node behind the walker
  const hallway = roomRoute(outdoor, indoor, { x: 62, z: -12 }, room201, { inside: { floor: 1, room: '102', same: (x, z) => x === 50 && z === -12 } });
  assert.deepEqual(hallway.points[0], [50, -12, 100]);
  // a room with no door on the plan: its node lies outside its walls, so the nearest node starts the route
  const shut = roomRoute(outdoor, indoor, { x: 62, z: -12 }, room201, { inside: { floor: 1, room: '101' } });
  assert.deepEqual(shut.points[0], [50, -12, 100]);
    assert.equal(nearestNode(hall, 10, -12, 2), -1); // no floor 2 node within reach
  assert.equal(nearestNode(hall, 10, -12, 1), 0);
});

test('a room in a building with no indoor graph, or no route, is told apart', () => {
  assert.deepEqual(roomRoute(outdoor, indoor, { x: 0, z: 0 }, { ...room201, building: 'Other' }), { missing: true });
  assert.deepEqual(roomRoute(outdoor, indoor, { x: 0, z: 0 }, { ...room201, number: '999' }), { missing: true });
  assert.equal(roomRoute(outdoor, indoor, { x: 5000, z: 5000 }, room201), null);
});

test('the built indoor graph: every room place has a node, and every room is reached from an entrance', () => {
  const data = parseIndoor(builtIndoor());
  const rooms = roomPlaces(parseRooms(builtRooms()));
  for (const room of rooms) {
    const b = data.get(room.building);
    if (!b) continue; // a building with no room to walk to has no graph (Nursing)
    const node = b.rooms.get(room.number);
    assert.ok(node, `${room.name} has a node`);
    assert.equal(b.floor[node.node], room.floor, `${room.name} on its floor`);
    assert.ok(b.entrances.some(e => indoorPath(b, e.node, node.node)), `${room.name} reached`);
    assert.ok(b.entrances.some(e => indoorPath(b, e.node, node.node, { stepFree: true })), `${room.name} reached step-free`);
  }
});
