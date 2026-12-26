// Animation library for the skinned footballer: keyframed actions + a procedural run cycle.
// Angles in degrees. Limb arrays are [flex, twist, abduct]; the right side is mirrored automatically.
import * as THREE from 'three';
const D = Math.PI / 180, lerp = (a, b, u) => a + (b - a) * u, clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const ss = u => { u = clamp(u); return u * u * (3 - 2 * u); };
// pose keys: pr pelvis rotation, sp spine, ch chest, nk neck, hd head, a? shoulder, e? elbow, w? wrist, h? hip, k? knee, f? foot,
// y = pelvis height (absent = stand on the lowest contact point), up = extra height above the ground, dx/dz = pelvis shift
const REST = { pr: [0, 0, 0], sp: [3, 0, 0], ch: [0, 0, 0], nk: [0, 0, 0], hd: [0, 0, 0], aL: [2, 0, 9], aR: [2, 0, 9], eL: 14, eR: 14, wL: 0, wR: 0, hL: [2, 0, 5], hR: [2, 0, 5], kL: 5, kR: 5, fL: 0, fR: 0, up: 0, dz: 0 };
const P = o => ({ ...REST, ...o });
const mix = (A, B, u) => { const R = {}; for (const k in REST) { const a = A[k], b = B[k]; R[k] = Array.isArray(a) ? a.map((v, i) => lerp(v, b[i], u)) : lerp(a, b, u); }
  if (A.y != null && B.y != null) R.y = lerp(A.y, B.y, u); else if (A.y != null || B.y != null) { R.y = A.y ?? B.y; R.yw = A.y != null ? 1 - u : u; } if (A.y != null && B.y != null) R.yw = lerp(A.yw ?? 1, B.yw ?? 1, u); return R; };
const swap = p => { const R = { ...p }; for (const [a, b] of [['aL', 'aR'], ['eL', 'eR'], ['wL', 'wR'], ['hL', 'hR'], ['kL', 'kR'], ['fL', 'fR']]) { R[a] = p[b]; R[b] = p[a]; } for (const k of ['pr', 'sp', 'ch', 'nk', 'hd']) R[k] = [p[k][0], -p[k][1], -p[k][2]]; return R; };

// ---- actions: [[time 0..1, pose], ...]; flex positive = forward for limbs, spine positive = lean forward
const A = {};
A.kick = [[0, P({ sp: [12, 0, 0], hR: [-10, 0, 6], kR: 40, hL: [25, 0, 4], kL: 25, aL: [20, 0, 40], aR: [-25, 0, 25], eL: 30, eR: 40 })],
  [.36, P({ sp: [6, -22, 0], ch: [0, -16, 0], pr: [0, -18, -6], hR: [-42, 0, 14], kR: 92, fR: -30, hL: [22, 0, 6], kL: 28, aL: [38, -15, 78], aR: [-42, 0, 28], eL: 22, eR: 35, nk: [14, 10, 0] })],
  [.52, P({ sp: [20, 8, 0], pr: [-4, 12, -6], hR: [32, 0, 10], kR: 26, fR: -38, hL: [2, 0, 8], kL: 24, aL: [10, -20, 62], aR: [-35, 0, 40], eL: 30, eR: 30, nk: [18, 0, 0] })],
  [.7, P({ sp: [18, 22, 0], ch: [6, 10, 0], pr: [-10, 28, -4], hR: [84, 0, -4], kR: 16, fR: -30, hL: [-8, 0, 6], kL: 10, fL: -24, up: .05, aL: [52, 10, 30], aR: [-38, 0, 46], eL: 40, eR: 22, nk: [-4, -8, 0] })],
  [1, P({ sp: [14, 6, 0], hR: [38, 0, 2], kR: 50, hL: [-6, 0, 4], kL: 14, aL: [20, 0, 20], aR: [-15, 0, 24], eL: 45, eR: 45 })]];
A.pass = [[0, P({ sp: [8, 0, 0], hR: [-22, 0, 6], kR: 50, hL: [18, 0, 4], kL: 20, aL: [18, 0, 32], aR: [-20, 0, 20], eL: 30, eR: 35 })],
  [.5, P({ sp: [12, 4, 0], hR: [24, -24, 8], kR: 22, hL: [2, 0, 6], kL: 20, aL: [8, 0, 40], aR: [-20, 0, 28], eL: 30, eR: 30, nk: [12, 0, 0] })],
  [1, P({ sp: [8, 6, 0], hR: [42, -14, 4], kR: 18, hL: [-6, 0, 4], kL: 12, aL: [18, 0, 24], aR: [-18, 0, 20], eL: 30, eR: 30 })]];
A.bicycle = [[0, P({ sp: [10, 0, 0], hL: [30, 0, 6], kL: 45, hR: [18, 0, 6], kR: 40, aL: [-30, 0, 20], aR: [-30, 0, 20], eL: 40, eR: 40, nk: [-28, 0, 0] })],
  [.16, P({ y: 1.05, pr: [-18, 0, 0], sp: [-6, 0, 0], hL: [88, 0, 4], kL: 80, hR: [-6, 0, 6], kR: 14, fR: -30, aL: [70, 0, 45], aR: [40, 0, 50], eL: 40, eR: 40, nk: [-24, 0, 0] })],
  [.36, P({ y: 1.42, pr: [-78, 0, 6], sp: [10, 0, 0], hL: [92, 0, 6], kL: 38, hR: [8, 0, 6], kR: 78, fR: -20, aL: [-28, 0, 72], aR: [-28, 0, 72], eL: 24, eR: 24, nk: [24, 0, 0] })],
  [.5, P({ y: 1.5, pr: [-104, 0, 8], sp: [16, 0, 0], ch: [8, 0, 0], hL: [18, 0, 8], kL: 46, hR: [98, 0, -2], kR: 6, fR: -34, aL: [-38, 0, 82], aR: [-38, 0, 82], eL: 18, eR: 18, nk: [32, 0, 0] })],
  [.68, P({ y: 1.16, pr: [-108, 0, 6], sp: [14, 0, 0], hL: [6, 0, 8], kL: 50, hR: [104, 0, -4], kR: 22, fR: -20, aL: [-52, 0, 60], aR: [-52, 0, 60], eL: 24, eR: 24, nk: [34, 0, 0] })],
  [.86, P({ y: .22, pr: [-96, 0, 0], sp: [14, 0, 0], hL: [34, 0, 10], kL: 70, hR: [66, 0, 4], kR: 46, aL: [-24, 0, 66], aR: [-24, 0, 66], eL: 36, eR: 36, nk: [36, 0, 0] })],
  [1, P({ y: .14, pr: [-88, 0, 0], sp: [8, 0, 0], hL: [40, 0, 12], kL: 80, hR: [30, 0, 8], kR: 50, aL: [-6, 0, 74], aR: [-6, 0, 74], eL: 20, eR: 20, nk: [20, 0, 0] })]];
A.slide = [[0, P({ sp: [16, 0, 0], hR: [40, 0, 6], kR: 40, hL: [-10, 0, 6], kL: 40, aL: [30, 0, 30], aR: [-40, 0, 30], eL: 60, eR: 50 })],
  [.2, P({ pr: [-28, 0, 14], sp: [18, 0, 0], hR: [74, 0, 6], kR: 22, hL: [54, -20, 18], kL: 122, aL: [-30, 0, 50], aR: [30, 0, 60], eL: 30, eR: 40, nk: [10, 0, 0] })],
  [.42, P({ pr: [-56, 14, 16], sp: [30, 0, 0], ch: [8, 0, 0], hR: [30, 0, 2], kR: 6, fR: 14, hL: [8, -40, 44], kL: 152, aL: [-46, 0, 46], aR: [46, 0, 64], eL: 20, eR: 36, nk: [26, 0, 0] })],
  [.8, P({ pr: [-60, 14, 16], sp: [34, 0, 0], ch: [8, 0, 0], hR: [32, 0, 2], kR: 12, fR: 10, hL: [10, -40, 44], kL: 152, aL: [-50, 0, 46], aR: [40, 0, 60], eL: 24, eR: 40, nk: [28, 0, 0] })],
  [1, P({ pr: [-26, 8, 8], sp: [34, 0, 0], hR: [80, 0, 4], kR: 60, hL: [70, -20, 20], kL: 118, aL: [-30, 0, 40], aR: [30, 0, 40], eL: 30, eR: 40, nk: [14, 0, 0] })]];
A.header = [[0, P({ sp: [14, 0, 0], hR: [40, 0, 4], kR: 60, hL: [-14, 0, 4], kL: 24, aL: [-30, 0, 20], aR: [30, 0, 20], eL: 60, eR: 60 })],
  [.3, P({ y: 1.05, pr: [44, 0, 0], sp: [-8, 0, 0], hR: [-12, 0, 6], kR: 40, hL: [-22, 0, 6], kL: 24, aL: [40, 0, 50], aR: [40, 0, 50], eL: 60, eR: 60, nk: [-38, 0, 0] })],
  [.5, P({ y: .98, pr: [78, 0, 0], sp: [-14, 0, 0], hR: [-20, 0, 8], kR: 26, hL: [-14, 0, 8], kL: 38, fL: -30, fR: -30, aL: [-10, 0, 84], aR: [-10, 0, 84], eL: 50, eR: 50, nk: [-30, 0, 0] })],
  [.62, P({ y: .8, pr: [84, 0, 0], sp: [-6, 0, 0], hR: [-24, 0, 8], kR: 40, hL: [-12, 0, 8], kL: 50, fL: -30, fR: -30, aL: [30, 0, 80], aR: [30, 0, 80], eL: 50, eR: 50, nk: [-6, 0, 0] })],
  [.85, P({ y: .2, pr: [86, 0, 0], sp: [-14, 0, 0], hR: [-12, 0, 8], kR: 50, hL: [-8, 0, 8], kL: 34, aL: [92, 0, 40], aR: [92, 0, 40], eL: 70, eR: 70, nk: [-34, 0, 0] })],
  [1, P({ y: .15, pr: [88, 0, 0], sp: [-16, 0, 0], hR: [-4, 0, 8], kR: 20, hL: [-4, 0, 8], kL: 14, aL: [110, 0, 40], aR: [110, 0, 40], eL: 80, eR: 80, nk: [-40, 0, 0] })]];
A.dive = [[0, P({ sp: [18, 0, 0], hL: [46, 0, 16], kL: 70, hR: [46, 0, 16], kR: 70, aL: [20, 0, 34], aR: [20, 0, 34], eL: 50, eR: 50, nk: [-10, 0, 0] })],
  [.22, P({ y: .84, pr: [6, 0, -34], sp: [8, 0, -6], hL: [20, 0, 10], kL: 30, hR: [56, 0, 20], kR: 80, aL: [110, 0, 60], aR: [90, 0, 60], eL: 30, eR: 30, nk: [-6, 0, 0] })],
  [.5, P({ y: 1.2, pr: [4, 0, -82], sp: [0, 0, -10], hL: [-8, 0, 6], kL: 14, fL: -30, hR: [40, 0, 16], kR: 72, aL: [172, 0, 14], aR: [166, 0, 12], eL: 8, eR: 10, nk: [-8, 0, -10] })],
  [.72, P({ y: .7, pr: [4, 0, -92], sp: [0, 0, -4], hL: [0, 0, 6], kL: 18, hR: [34, 0, 14], kR: 60, aL: [170, 0, 12], aR: [160, 0, 12], eL: 12, eR: 16, nk: [-8, 0, -6] })],
  [.88, P({ y: .2, pr: [6, 0, -92], sp: [6, 0, 0], hL: [16, 0, 6], kL: 34, hR: [44, 0, 12], kR: 70, aL: [150, 0, 14], aR: [140, 0, 12], eL: 26, eR: 30, nk: [0, 0, 0] })],
  [1, P({ y: .17, pr: [8, 0, -90], sp: [14, 0, 0], hL: [30, 0, 6], kL: 50, hR: [54, 0, 12], kR: 76, aL: [130, 0, 14], aR: [110, 0, 12], eL: 40, eR: 50, nk: [10, 0, 0] })]];
A.kneeslide = [[0, P({ sp: [10, 0, 0], hL: [40, 0, 8], kL: 70, hR: [40, 0, 8], kR: 70, aL: [10, 0, 60], aR: [10, 0, 60], eL: 20, eR: 20 })],
  [.2, P({ pr: [-14, 0, 0], sp: [-8, 0, 0], ch: [-8, 0, 0], hL: [22, 0, 12], kL: 118, fL: -50, hR: [22, 0, 12], kR: 118, fR: -50, aL: [-12, 0, 96], aR: [-12, 0, 96], eL: 14, eR: 14, nk: [-14, 0, 0] })],
  [.6, P({ pr: [-24, 0, 0], sp: [-10, 0, 0], ch: [-12, 0, 0], hL: [14, 0, 14], kL: 122, fL: -50, hR: [14, 0, 14], kR: 122, fR: -50, aL: [-16, 0, 118], aR: [-16, 0, 118], eL: 18, eR: 18, nk: [-22, 0, 0] })],
  [1, P({ pr: [-10, 0, 0], sp: [2, 0, 0], ch: [-4, 0, 0], hL: [8, 0, 12], kL: 100, fL: -50, hR: [8, 0, 12], kR: 100, fR: -50, aL: [60, 0, 120], aR: [60, 0, 120], eL: 70, eR: 70, nk: [-18, 0, 0] })]];
A.lift = [[0, P({ sp: [16, 0, 0], ch: [6, 0, 0], hL: [18, 0, 10], kL: 30, hR: [18, 0, 10], kR: 30, aL: [44, -22, 10], aR: [44, -22, 10], eL: 62, eR: 62, nk: [16, 0, 0] })],
  [.45, P({ sp: [10, 0, 0], hL: [14, 0, 10], kL: 24, hR: [14, 0, 10], kR: 24, aL: [52, -24, 10], aR: [52, -24, 10], eL: 84, eR: 84, nk: [8, 0, 0] })],
  [.75, P({ sp: [-6, 0, 0], ch: [-8, 0, 0], hL: [0, 0, 10], kL: 4, hR: [0, 0, 10], kR: 4, aL: [172, -8, 12], aR: [172, -8, 12], eL: 16, eR: 16, nk: [-30, 0, 0] })],
  [1, P({ sp: [-8, 0, 0], ch: [-8, 0, 0], hL: [0, 0, 10], kL: 2, hR: [0, 0, 10], kR: 2, aL: [174, -8, 10], aR: [174, -8, 10], eL: 8, eR: 8, nk: [-28, 0, 0] })]];
A.despair = [[0, P({})], [.3, P({ sp: [10, 0, 0], ch: [8, 0, 0], nk: [22, 0, 0], hL: [10, 0, 8], kL: 16, hR: [10, 0, 8], kR: 16, aL: [112, -58, 46], aR: [112, -58, 46], eL: 138, eR: 138 })],
  [1, P({ sp: [16, 0, 0], ch: [10, 0, 0], nk: [28, 0, 0], hL: [14, 0, 8], kL: 22, hR: [14, 0, 8], kR: 22, aL: [112, -58, 46], aR: [112, -58, 46], eL: 140, eR: 140 })]];
A.hips = [[0, P({ aL: [-34, 30, 50], aR: [-34, 30, 50], eL: 82, eR: 82, hL: [0, 0, 9], hR: [4, 0, 9], kR: 8, nk: [2, 0, 0] })], [1, P({ aL: [-34, 30, 50], aR: [-34, 30, 50], eL: 82, eR: 82, hL: [0, 0, 9], hR: [4, 0, 9], kR: 8, nk: [-4, 0, 0] })]];
A.gkready = [[0, P({ sp: [26, 0, 0], ch: [4, 0, 0], hL: [48, 0, 20], kL: 62, hR: [48, 0, 20], kR: 62, fL: 12, fR: 12, aL: [36, 0, 44], aR: [36, 0, 44], eL: 40, eR: 40, nk: [-22, 0, 0] })], [1, P({ sp: [26, 0, 0], ch: [4, 0, 0], hL: [48, 0, 20], kL: 62, hR: [48, 0, 20], kR: 62, fL: 12, fR: 12, aL: [36, 0, 44], aR: [36, 0, 44], eL: 40, eR: 40, nk: [-22, 0, 0] })]];
A.anthem = [[0, P({ aR: [38, -72, 8], eR: 118, nk: [-6, 0, 0] })], [1, P({ aR: [38, -72, 8], eR: 118, nk: [-10, 0, 0] })]];
A.arms = [[0, P({ aL: [-4, 0, 84], aR: [-4, 0, 84], eL: 10, eR: 10, nk: [-4, 0, 0], sp: [2, 0, 0] })], [1, P({ aL: [-4, 0, 84], aR: [-4, 0, 84], eL: 10, eR: 10, nk: [-4, 0, 0], sp: [2, 0, 0] })]];
A.vee = [[0, P({ aL: [20, 0, 20], aR: [20, 0, 20], eL: 60, eR: 60 })], [.4, P({ aL: [4, 0, 138], aR: [4, 0, 138], eL: 14, eR: 14, ch: [-6, 0, 0], nk: [-12, 0, 0], hL: [2, 0, 10], hR: [2, 0, 10] })], [1, P({ aL: [8, 0, 146], aR: [8, 0, 146], eL: 22, eR: 22, ch: [-8, 0, 0], nk: [-16, 0, 0], hL: [2, 0, 10], hR: [2, 0, 10] })]];
A.point = [[0, P({})], [.35, P({ aR: [96, 0, 8], eR: 4, sp: [4, 10, 0], nk: [-4, 0, 0], hR: [12, 0, 5], hL: [-10, 0, 5] })], [1, P({ aR: [98, 0, 8], eR: 4, sp: [4, 10, 0], nk: [-4, 0, 0], hR: [12, 0, 5], hL: [-10, 0, 5] })]];
// big celebration: run-up crouch, leap with a full turn, wide landing with the arms thrown down and back
A.siu = [[0, P({ sp: [20, 0, 0], hL: [50, 0, 8], kL: 80, hR: [50, 0, 8], kR: 80, aL: [-50, 0, 16], aR: [-50, 0, 16], eL: 30, eR: 30 })],
  [.16, P({ up: .35, sp: [-4, 0, 0], hL: [10, 0, 8], kL: 30, hR: [10, 0, 8], kR: 30, fL: -30, fR: -30, aL: [120, 0, 40], aR: [120, 0, 40], eL: 30, eR: 30, nk: [-14, 0, 0] })],
  [.32, P({ up: .85, pr: [0, 190, 0], sp: [-6, 0, 0], hL: [14, 0, 10], kL: 50, hR: [14, 0, 10], kR: 50, fL: -30, fR: -30, aL: [150, 0, 50], aR: [150, 0, 50], eL: 40, eR: 40, nk: [-10, 0, 0] })],
  [.48, P({ up: 0, pr: [0, 360, 0], sp: [12, 0, 0], hL: [26, 0, 24], kL: 44, hR: [26, 0, 24], kR: 44, aL: [-20, 0, 60], aR: [-20, 0, 60], eL: 10, eR: 10 })],
  [.58, P({ pr: [0, 360, 0], sp: [-8, 0, 0], ch: [-8, 0, 0], hL: [2, 0, 25], kL: 4, hR: [2, 0, 25], kR: 4, aL: [-34, 0, 40], aR: [-34, 0, 40], eL: 4, eR: 4, nk: [10, 0, 0] })],
  [1, P({ pr: [0, 360, 0], sp: [-8, 0, 0], ch: [-8, 0, 0], hL: [2, 0, 25], kL: 2, hR: [2, 0, 25], kR: 2, aL: [-38, 0, 36], aR: [-38, 0, 36], eL: 2, eR: 2, nk: [8, 0, 0] })]];
// very high standing header, contact at .5
A.sky = [[0, P({ sp: [18, 0, 0], hL: [50, 0, 6], kL: 84, hR: [50, 0, 6], kR: 84, aL: [-50, 0, 20], aR: [-50, 0, 20], eL: 40, eR: 40 })],
  [.2, P({ up: .55, sp: [-10, 0, 0], hL: [-10, 0, 6], kL: 40, hR: [20, 0, 6], kR: 60, aL: [100, 0, 50], aR: [100, 0, 50], eL: 50, eR: 50, nk: [-16, 0, 0] })],
  [.42, P({ up: 1.15, sp: [-22, 0, 0], ch: [-10, 0, 0], hL: [-22, 0, 6], kL: 70, hR: [-18, 0, 6], kR: 76, aL: [50, 0, 80], aR: [50, 0, 80], eL: 50, eR: 50, nk: [-24, 0, 0] })],
  [.54, P({ up: 1.12, sp: [26, 0, 0], ch: [10, 0, 0], hL: [24, 0, 6], kL: 30, hR: [20, 0, 6], kR: 34, aL: [-30, 0, 60], aR: [-30, 0, 60], eL: 50, eR: 50, nk: [20, 0, 0] })],
  [.86, P({ up: 0, sp: [18, 0, 0], hL: [44, 0, 8], kL: 64, hR: [44, 0, 8], kR: 64, aL: [10, 0, 50], aR: [10, 0, 50], eL: 30, eR: 30 })], [1, P({ hL: [10, 0, 6], kL: 16, hR: [10, 0, 6], kR: 16 })]];
A.crossed = [[0, P({ aL: [34, -62, 14], aR: [38, -66, 14], eL: 92, eR: 98, sp: [-3, 0, 0], ch: [-4, 0, 0], nk: [-4, 0, 0], hL: [0, 0, 9], hR: [0, 0, 9] })], [1, P({ aL: [34, -62, 14], aR: [38, -66, 14], eL: 92, eR: 98, sp: [-3, 0, 0], ch: [-4, 0, 0], nk: [-8, 6, 0], hL: [0, 0, 9], hR: [0, 0, 9] })]];
const keyAt = (K, u) => { if (u <= K[0][0]) return K[0][1]; for (let i = 1; i < K.length; i++) if (u <= K[i][0]) return mix(K[i - 1][1], K[i][1], ss((u - K[i - 1][0]) / (K[i][0] - K[i - 1][0]))); return K.at(-1)[1]; };
// time-driven loops (u = seconds)
const LOOP = {
  jump: (t, s) => { const b = Math.abs(Math.sin(t * 6.2 + s)), g = 1 - b, v = s % 3 | 0; const arm = v === 0 ? { aL: [150, 0, 24], aR: [150, 0, 24], eL: 20, eR: 20 } : v === 1 ? { aR: [160 - 40 * g, 0, 16], eR: 40 + 50 * g, aL: [-20, 0, 24], eL: 40 } : { aL: [-10, 0, 110 + 20 * b], aR: [-10, 0, 110 + 20 * b], eL: 30, eR: 30 };
    return P({ up: .26 * b, sp: [6 * g, 0, 0], ch: [-6, 0, 0], nk: [-18, 0, 0], hL: [30 * g, 0, 7], kL: 52 * g + 6, hR: [30 * g, 0, 7], kR: 52 * g + 6, fL: -24 * b, fR: -24 * b, ...arm }); },
  dance: (t) => { const a = t * 7.4, s = Math.sin(a), c = Math.cos(a * .5); return P({ pr: [0, 16 * s, 7 * s], sp: [6, -14 * s, -8 * s], ch: [0, -8 * s, 0], nk: [-6, 0, 6 * s], hL: [20 + 16 * Math.max(0, s), 0, 10], kL: 30 + 34 * Math.max(0, s), hR: [20 + 16 * Math.max(0, -s), 0, 10], kR: 30 + 34 * Math.max(0, -s), aL: [70 + 60 * s, 0, 34 + 14 * c], aR: [70 - 60 * s, 0, 34 - 14 * c], eL: 92, eR: 92 }); },
  clap: (t, s) => { const o = 10 + 20 * Math.abs(Math.sin(t * 7 + s)); return P({ aL: [98, -34 + o, 10], aR: [98, -34 + o, 10], eL: 44, eR: 44, nk: [-8, 0, 0] }); },
  bounce: (t, s) => { const b = Math.abs(Math.sin(t * 5 + s)); return P({ up: .05 * b, sp: [22, 0, 0], hL: [44, 0, 20], kL: 58 - 10 * b, hR: [44, 0, 20], kR: 58 - 10 * b, fL: 12, fR: 12, aL: [30, 0, 60 + 26 * b], aR: [30, 0, 60 + 26 * b], eL: 30, eR: 30, nk: [-18, 0, 0] }); },
};
// ---- run cycle: joint angles over one full stride (0 = left foot touches down)
const cyc = (pts, x) => { x = ((x % 1) + 1) % 1; const n = pts.length; let i = n - 1; for (let j = 0; j < n; j++) if (x >= pts[j][0]) i = j; const g = k => { const m = ((k % n) + n) % n; return [pts[m][0] + (k < 0 ? -1 : k >= n ? 1 : 0), pts[m][1]]; };
  if (x < pts[0][0]) i = -1; const [x0, y0] = g(i - 1), [x1, y1] = g(i), [x2, y2] = g(i + 1), [x3, y3] = g(i + 2), u = (x - x1) / (x2 - x1), m1 = (y2 - y0) / (x2 - x0) * (x2 - x1), m2 = (y3 - y1) / (x3 - x1) * (x2 - x1), u2 = u * u, u3 = u2 * u; return (2 * u3 - 3 * u2 + 1) * y1 + (u3 - 2 * u2 + u) * m1 + (-2 * u3 + 3 * u2) * y2 + (u3 - u2) * m2; };
const RUN = { h: [[0, 38], [.15, 18], [.33, -18], [.45, -20], [.6, 22], [.75, 60], [.9, 52]], k: [[0, 20], [.12, 36], [.33, 14], [.45, 58], [.6, 112], [.75, 92], [.9, 34]], f: [[0, 4], [.15, 14], [.33, -24], [.45, -26], [.65, -6], [.85, 4]] };
const WALK = { h: [[0, 27], [.25, 6], [.5, -15], [.62, -6], [.76, 20], [.9, 29]], k: [[0, 5], [.13, 17], [.4, 5], [.52, 18], [.62, 48], [.74, 58], [.9, 14]], f: [[0, 0], [.1, -4], [.4, 8], [.55, -18], [.7, -2], [.9, 3]] };
function locomotion(ph, spd, t, s) {
  const r = clamp((spd - 1.8) / 4.2), w = clamp(spd / 1.1), leg = x => ['h', 'k', 'f'].map(j => lerp(cyc(WALK[j], x), cyc(RUN[j], x) * lerp(.62, 1, clamp((spd - 2) / 5)), r));
  const L = leg(ph), R = leg(ph + .5), a = lerp(20, 46, r) * w, sL = Math.sin((ph + .1) * 6.283), fl = Math.max(0, Math.sin((ph * 2 - .66) * 6.283 * 1.0)) * r;
  const q = P({ pr: [0, -lerp(4, 9, r) * sL, 3 * Math.sin(ph * 6.283) * w], sp: [lerp(3, 13, r), lerp(3, 11, r) * sL, 0], ch: [lerp(0, 4, r), lerp(3, 9, r) * sL, 0], nk: [-lerp(0, 12, r), -lerp(2, 9, r) * sL, 0],
    hL: [L[0], 0, 3], kL: Math.max(2, L[1]), fL: L[2], hR: [R[0], 0, 3], kR: Math.max(2, R[1]), fR: R[2], aL: [-a * sL + 2, -8 * r, lerp(8, 13, r)], aR: [a * sL + 2, -8 * r, lerp(8, 13, r)], eL: lerp(20, 88, r) - 14 * sL * r, eR: lerp(20, 88, r) + 14 * sL * r, up: .055 * fl });
  if (w >= 1) return q;
  const b = Math.sin(t * 1.9 + s), v = Math.sin(t * .5 + s * 2); return mix(P({ sp: [4 + b * .8, v * 3, 0], ch: [b, 0, 0], nk: [-2, v * 8, 0], hL: [6, 0, 6], hR: [4, 0, 6], kL: 9, kR: 8, aL: [4, -6, 11 + b], aR: [4, -6, 11 - b], eL: 26, eR: 22 }), q, ss(w));
}
export function computePose(act, u, w, ph, spd, t, s) {
  const base = locomotion(ph, spd, t, s); if (!act) return base;
  let m = false; if (act.endsWith('~')) { m = true; act = act.slice(0, -1); }         // "~" = mirrored
  let p = LOOP[act] ? LOOP[act](u, s) : keyAt(A[act], u); if (m) p = swap(p); return w >= 1 ? p : mix(base, p, ss(w));
}
// ---- apply to bones
const v = new THREE.Vector3(), H = { };
export function applyPose(pl, p) {
  const B = pl.B; if (!pl.rest) pl.rest = B.pelvis.position.y;
  const e = (b, a) => b.rotation.set(a[0] * D, a[1] * D, a[2] * D);
  e(B.pelvis, p.pr); e(B.spine, [p.sp[0] * .6, p.sp[1] * .6, p.sp[2] * .6]); e(B.chest, [p.ch[0] + p.sp[0] * .4, p.ch[1] + p.sp[1] * .4, p.ch[2] + p.sp[2] * .4]); e(B.neck, p.nk.map(x => x * .5)); e(B.head, [p.hd[0] + p.nk[0] * .5, p.hd[1] + p.nk[1] * .5, p.hd[2] + p.nk[2] * .5]);
  for (const [S, g] of [['L', 1], ['R', -1]]) {
    const a = p['a' + S], elev = Math.max(a[0], a[2]), cl = clamp((elev - 60) / 110) * 24, ft = clamp(1 - Math.abs(a[0]) / 160);
    B['clav' + S].rotation.set(0, 0, g * cl * D); B['sho' + S].rotation.set(-a[0] * D, g * a[1] * D, g * (a[2] - cl * (a[0] > a[2] ? .1 : 1)) * D);
    B['elb' + S].rotation.set(-p['e' + S] * D, 0, 0); B['wri' + S].rotation.set(-p['w' + S] * D, 0, 0);
    const h = p['h' + S]; B['hip' + S].rotation.set(-h[0] * D, g * h[1] * D, g * h[2] * D); B['knee' + S].rotation.set(p['k' + S] * D, 0, 0); B['ank' + S].rotation.set(-p['f' + S] * D, 0, 0);
  }
  B.pelvis.position.set(0, 1, p.dz); const R = pl.root, pos = R.position.clone(), q = R.quaternion.clone(), sc = R.scale.x; R.position.set(0, 0, 0); R.quaternion.identity(); R.scale.setScalar(1); R.updateMatrixWorld(true);
  let lo = 9; const c = (b, x, y, z, r) => { v.set(x, y, z).applyMatrix4(B[b].matrixWorld); lo = Math.min(lo, v.y - r); };
  for (const S of ['L', 'R']) { c('ank' + S, 0, -.045, -.05, .025); c('ank' + S, 0, -.055, .13, .014); c('knee' + S, 0, 0, .01, .06); c('elb' + S, 0, 0, 0, .04); c('wri' + S, 0, -.05, 0, .03); }
  c('pelvis', 0, 0, -.06, .11);
  let y = 1 - lo + p.up; if (p.y != null) y = lerp(y, Math.max(p.y, 1 - lo), p.yw ?? 1); B.pelvis.position.y = y;
  R.position.copy(pos); R.quaternion.copy(q); R.scale.setScalar(sc); R.updateMatrixWorld(true);
}
export const ACTIONS = Object.keys(A), LOOPS = Object.keys(LOOP);
