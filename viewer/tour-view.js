// Where the tour (viewer/tour.js) looks at each stop from, chosen by looking at pictures of the whole turn: a view that is known beforehand needs
// no ground, so the camera can leave at once and flies to a stop one time.
import * as THREE from 'three';

const DEG = Math.PI / 180;

// `at`, what the camera turns round; the `side` it stands on in the middle of its turn (degrees from north), its `rise` (degrees) and how `far` off (m)
export const SPOTS = {
  'Alexander Kasser Theater': { at: [-216.1, 134.7, 30.1], side: 113, rise: 22, far: 86 },
  'Susan A. Cole Hall': { at: [-112.9, 142.7, 95.2], side: 14, rise: 16, far: 125 },
  'College of Communication and Media': { at: [2.5, 143.8, -5.5], side: 288, rise: 16, far: 82 },
  'Life Hall': { at: [28.6, 137.8, -56.7], side: 294, rise: 29, far: 111 },
  'Memorial Auditorium': { at: [64.3, 149, -101.1], side: 305, rise: 18, far: 82 }, // its round front, over the lawn
  'Schmitt Hall': { at: [-3.4, 144.3, -153.3], side: 131, rise: 22, far: 100 },
  'Dickson Hall': { at: [-158.6, 143.5, -120.8], side: 227, rise: 16, far: 104 },
  'Feliciano School of Business': { at: [-223.5, 147.7, -195.8], side: 93, rise: 16, far: 84 },
  'Student Center': { at: [-3.9, 154.3, -305.1], side: 211, rise: 37, far: 118 }, // from higher up: it is low and wide
  'University Hall': { at: [-158.2, 157.6, -266.9], side: 160, rise: 16, far: 120 },
  'Center for Environmental and Life Sciences': { at: [99.8, 148.3, -185.2], side: 293, rise: 16, far: 79 },
  'Blanton Hall': { at: [141.5, 142.8, -450.6], side: 225, rise: 16, far: 130 },
  'Montclair State University Ice Arena': { at: [-82.9, 114.7, -645.6], side: 220, rise: 22, far: 121 },
  'Yogi Berra Stadium': { at: [167.6, 112, -992], side: 162, rise: 22, far: 145 }, // from over its gate, behind home plate
  'NJ Transit Deck': { at: [-44, 116, -1054], side: 5, rise: 12, far: 95 }, // the clock tower, the station and the tracks with it, from over the platform
  'Bloomfield station': { at: [-212, 46, 7465], side: 74, rise: 20, far: 34 }, // before the garage, over the street
  'Six Points': { at: [-21, 41, 7395], side: 218, rise: 24, far: 58 }, // over the roofs that a lower camera flies through on its way
  'Bloomfield Municipal Building': { at: [156, 43.7, 7590], side: 341, rise: 29, far: 62 },
  'Westminster Arts Center': { at: [130, 47.1, 7308], side: 220, rise: 16, far: 85 }, // the tower at the corner
  'Seibert Hall': { at: [72, 46, 7188.8], side: 235, rise: 25, far: 60 }, // the whole house with both doors, past the trees before its front
  'Sacred Heart Church': { at: [-26.2, 58.8, 7115.3], side: 107, rise: 16, far: 74 },
  'Bloomfield Public Library': { at: [-44.3, 43.5, 7040.2], side: 98, rise: 12, far: 14 }, // on the plaza, before its trees
  'Bloomfield Town Green': { at: [49, 43, 7010], side: 40, rise: 9, far: 70 }, // from over the street beside it, past the roofs across it
  'Bloomfield Presbyterian Church': { at: [95.2, 58.3, 6777.8], side: 197, rise: 16, far: 65 },
  'Bloomfield High School': { at: [6, 51, 6738], side: 90, rise: 15, far: 76 }, // its front with the name, from before the church
};
// What is different for an upright picture, as on a phone: it cuts the sides, and the entrance is to stay in it
export const UPRIGHT_SPOTS = {
  'Alexander Kasser Theater': { at: [-216, 134, 27], side: 104, rise: 17, far: 100 }, // with its whole name
  'College of Communication and Media': { far: 75 },
  'Life Hall': { rise: 16, far: 75 },
  'Memorial Auditorium': { at: [60, 147, -95], side: 312, rise: 16, far: 95 },
  'Schmitt Hall': { rise: 16, far: 75 },
  'Dickson Hall': { far: 120 },
  'Feliciano School of Business': { far: 75 },
  'University Hall': { far: 150 },
  'Center for Environmental and Life Sciences': { far: 98 },
  'Blanton Hall': { side: 205, far: 150 },
  'Montclair State University Ice Arena': { at: [-102.5, 114, -642.5], side: 205, rise: 14, far: 85 }, // less of its white roof
  'Yogi Berra Stadium': { rise: 24, far: 170 },
  'Bloomfield Municipal Building': { at: [156, 45, 7590], side: 318, rise: 18, far: 58 }, // past the corner of the post office
  'Westminster Arts Center': { at: [134.7, 47.1, 7310], side: 214, far: 103 },
  'Sacred Heart Church': { far: 112 },
  'Bloomfield Presbyterian Church': { far: 78 },
  'Bloomfield High School': { at: [-12, 50, 6713], side: 93, rise: 16, far: 125 }, // the old building with its steps
};

/** The view at the start of a stop that turns the camera by `sweep` degrees: { position, target }, for a picture of this `aspect`. Null for a place without a spot. */
export function stopView(name, aspect, sweep = 0) {
  if (!Object.hasOwn(SPOTS, name)) return null;
  const { at, side, rise, far } = { ...SPOTS[name], ...(aspect < 1 ? UPRIGHT_SPOTS[name] : null) }, target = new THREE.Vector3(...at), flat = far * Math.cos(rise * DEG), b = (side + sweep / 2) * DEG;
  return { position: new THREE.Vector3(target.x + Math.sin(b) * flat, target.y + far * Math.sin(rise * DEG), target.z - Math.cos(b) * flat), target };
}
