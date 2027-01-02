// The film's shots in Bloomfield and the programmes that show them: plain data in the form of film-shots.js, which says what each field means. Pure.
// cinema.js loads it when a film starts in the town. The poses are chosen from renders of the model (UNVERIFIED as views a person could have there).
//
// Only public places and streets are a subject: no house, no apartment building, no residence hall, and no view toward the lit window of a home. So a
// shot that plays after dark looks along a street, over the Green or at the skyline.
// A name of a shot is used once in both places: the device remembers by it what a visitor has seen.
export const SHOTS = {
  // wide: the town, and New York behind it
  town: { caption: 'Toward Manhattan, 18 km east', theme: 'skyline', hours: 'day dusk', seconds: 32, fov: 30, light: ['set', -20], far: true, near: 10,
    pos: [[-600, 174.8, 6988], [-500, 159.1, 7018]], look: [[300, 105.5, 7264], [330, 99.4, 7272]] },
  towncity: { caption: 'The skyline after dark', theme: 'skyline', hours: 'night', seconds: 36, fov: 13, light: ['set', 24, 50], far: true, near: 10, still: 0.6,
    pos: [[-650, 146.4, 6985], [-630, 148.4, 7010]], look: [[0, 103.9, 7187], [20, 103.8, 7212]] },
  rooftops: { caption: 'Bloomfield', theme: 'place', hours: 'day morning', seconds: 28, fov: 40, light: ['set', -76], far: true, near: 10,
    pos: [[60, 165.9, 7585], [20, 148.4, 7500]], look: [[40, 40.9, 7000], [30, 41.2, 6960]] },
  // the railway: one train in two shots, the second later than the first
  townline: { caption: 'train', theme: 'train', seconds: 17, fov: 30, light: 'train', train: -29, far: true, near: 3,
    pos: [[-252, 62.1, 7338], [-243, 56.2, 7362]], look: [[-196, 48.9, 7556], [-205, 47.1, 7530]] },
  townplatform: { caption: 'Bloomfield station', theme: 'train', seconds: 20, fov: 40, light: 'train', train: -12, still: 0.8,
    pos: [[-230.3, 44.1, 7449.4], [-229.3, 44.1, 7452.6]], look: [[-205, 43.5, 7510], [-207, 43.5, 7510]] },
  // streets and the Green
  sixpoints: { caption: 'Six Points', theme: 'place', hours: 'day', seconds: 24, fov: 44, light: ['set', -62],
    pos: [[-66, 54.5, 7450], [-54, 50.7, 7432]], look: [[-5, 41.4, 7370], [-8, 42.5, 7352]] },
  avenue: { caption: 'Bloomfield Avenue', theme: 'walk', hours: 'dusk', seconds: 22, fov: 38, light: ['set', 18],
    pos: [[-60, 41.1, 7334], [-68, 42, 7317]], look: [[-120, 45.1, 7220], [-128, 45.1, 7205]] },
  broadstreet: { caption: 'Broad Street', theme: 'walk', hours: 'night', seconds: 20, fov: 42, light: ['set', 54],
    pos: [[-9, 40.3, 7366], [-8.4, 40.9, 7352]], look: [[-8, 44.2, 7270], [-7, 44.4, 7256]] },
  broadgreen: { caption: 'Broad Street', theme: 'walk', hours: 'day', seconds: 20, fov: 40, light: ['set', -62],
    pos: [[22, 43.6, 6965], [23, 44.1, 6948]], look: [[34, 49, 6830], [35, 48.9, 6813]] },
  parkavenue: { caption: 'Park Avenue', theme: 'walk', hours: 'day', seconds: 22, fov: 42, light: ['set', -62],
    pos: [[18, 44.2, 6828], [3, 44.8, 6825]], look: [[-90, 45.3, 6806], [-105, 45.3, 6803]] },
  greenlamps: { caption: 'Bloomfield Town Green', theme: 'lights', hours: 'night', seconds: 20, fov: 42, light: ['set', 40],
    pos: [[20, 45.2, 7140], [23, 44.3, 7126]], look: [[50, 45.8, 7000], [52, 45.9, 6986]] },
  // details
  angel: { caption: 'Soldiers\' and Sailors\' Monument', theme: 'art', hours: 'day dusk', seconds: 18, fov: 34, ahead: 5, light: ['set', -62],
    pos: [[-3, 41.6, 7180], [-1, 41.8, 7177]], look: [[12.3, 43.9, 7188.6], [12.3, 46.4, 7188.6]] },
  bell: { caption: null, theme: 'detail', hours: 'day', seconds: 14, fov: 34, ahead: 4, light: ['set', -62],
    pos: [[43.2, 41.7, 7186.5], [44.4, 41.6, 7188.6]], look: [[52, 41.6, 7191.5], [52, 41.6, 7191.5]] },
  steeple: { caption: 'Bloomfield Presbyterian Church', theme: 'building', hours: 'day morning', seconds: 22, fov: 34, light: ['set', -62],
    pos: [[58, 44.1, 6806], [54, 51, 6812]], look: [[88, 57.3, 6776], [89, 64.3, 6774]] },
  library: { caption: 'Bloomfield Public Library', theme: 'building', hours: 'day', seconds: 20, fov: 40, light: ['set', -62],
    pos: [[16, 42.8, 7042], [12, 43.7, 7052]], look: [[-6, 46, 7021], [-8, 46, 7022]] },
  parkchurch: { caption: 'Park United Methodist Church', theme: 'building', hours: 'day', seconds: 20, fov: 40, light: ['rise', 130],
    pos: [[34, 43.2, 6938], [33, 43.3, 6929]], look: [[8, 48.5, 6921], [7, 53.5, 6921]] },
};

/** The days of a film, as in film-shots.js PROGRAMMES. */
export const PROGRAMMES = {
  evening: { needs: [], acts: [{ hour: 'gold', shots: 5, train: true }, { hour: 'dusk', shots: 3 }, { hour: 'night', shots: 3 }] },
  front: { needs: ['overcast', 'rain'], acts: [{ hour: 'gold', shots: 4, weather: ['overcast', 'rain'], train: true }, { hour: 'dusk', shots: 2, weather: 'rain' }, { hour: 'night', shots: 2, after: 'rain' }] },
  winter: { needs: ['overcast', 'snow'], date: '2027-01-12', months: [12, 1, 2, 3], acts: [
    { hour: 'day', shots: 2, weather: ['overcast', 'snow'], after: 'snow' }, { hour: 'gold', shots: 3, weather: 'snow', train: true }, { hour: 'dusk', shots: 2, weather: 'snow' }, { hour: 'night', shots: 2, after: 'snow' }] },
};

// The map calls a hall where students live a building of the college, as it does one with classrooms. So a shot is made only about a place whose name says what it is.
const PUBLIC = /\b(church|library|school|arts center|gymnasium|borough hall|college hall)\b/i;

export const BLOOMFIELD = {
  shots: SHOTS, programmes: PROGRAMMES, middle: { x: 45, z: 7110, r: 200, share: 1 / 3 },
  rail: { stop: 'bloomfield', dir: 'west', says: time => `The ${time} toward Montclair`, line: 'The Montclair-Boonton Line' },
  about: ({ kind, name }) => kind === 'landmark' || PUBLIC.test(name),
};
