// The world: blocks, pixel textures, endless terrain with biomes, light that flows, chunk meshes
import * as THREE from 'three';
export const C = 16, H = 96, SEA = 38;

// ---------------------------------------------------------------- textures, painted pixel by pixel
const N = 16, tiles = [], names = {};
let rs = 7; const R = () => ((rs = (Math.imul(rs, 1664525) + 1013904223) >>> 0) / 4294967296);
function tile(name, paint) { const d = new Uint8ClampedArray(N * N * 4), put = (x, y, r, g, b, a = 255) => { if (x < 0 || y < 0 || x > 15 || y > 15) return; const i = (y * N + x) * 4; d[i] = r; d[i + 1] = g; d[i + 2] = b; d[i + 3] = a; }; paint(put, d); names[name] = tiles.length; tiles.push(d); return d; }
const fill = (put, c, k, a = 255) => { for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const d = (R() - .5) * k; put(x, y, c[0] + d, c[1] + d, c[2] + d, a); } };
const clumps = (put, cs, n = 60) => { for (let i = 0; i < n; i++) { const c = cs[R() * cs.length | 0], x = R() * 16 | 0, y = R() * 16 | 0, w = 1 + (R() * 3 | 0); for (let k = 0; k < w; k++) put((x + k) % 16, y, ...c); } };
const DIRT = [138, 98, 66], STONE = [126, 128, 133];
const dirt = p => { fill(p, DIRT, 16); clumps(p, [[112, 78, 52], [158, 116, 80], [146, 104, 72]], 26); };
const stone = p => { fill(p, STONE, 10); clumps(p, [[108, 110, 116], [142, 144, 149], [116, 118, 124]], 34); };
const grass = p => { fill(p, [170, 170, 170], 22); clumps(p, [[205, 205, 205], [140, 140, 140], [185, 185, 185]], 70); };
tile('dirt', dirt); tile('grass_top', grass); tile('stone', stone);
tile('grass_side', p => { dirt(p); }); tile('grass_over', p => { for (let x = 0; x < 16; x++) { const h = 3 + (R() * 3 | 0); for (let y = 0; y < h; y++) { const v = 150 + R() * 50 - y * 6; p(x, y, v, v, v); } } });
tile('cobble', p => { const c = []; for (let i = 0; i < 13; i++) c.push([R() * 16, R() * 16, 95 + R() * 65]); for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { let a = 99, b = 99, v = 0; for (const q of c) for (const ox of [-16, 0, 16]) for (const oy of [-16, 0, 16]) { const d = Math.hypot(q[0] + ox - x, q[1] + oy - y); if (d < a) { b = a; a = d; v = q[2]; } else if (d < b) b = d; } if (b - a < 1) v = 62; p(x, y, v + R() * 8, v + R() * 8, v + 6); } });
tile('sand', p => { fill(p, [226, 210, 158], 9); clumps(p, [[212, 194, 140], [238, 224, 176]], 24); });
tile('sandstone', p => { fill(p, [216, 198, 144], 7); for (let x = 0; x < 16; x++) { p(x, 3, 190, 170, 118); p(x, 9, 196, 176, 124); p(x, 15, 180, 160, 110); } });
tile('snow', p => { fill(p, [240, 246, 252], 6); }); tile('snow_side', p => { dirt(p); for (let x = 0; x < 16; x++) { const h = 4 + (R() * 3 | 0); for (let y = 0; y < h; y++) p(x, y, 238, 244, 252); } });
tile('ice', p => { fill(p, [150, 196, 246], 8, 200); clumps(p, [[190, 224, 255, 215]], 14); });
const bark = (p, c, k) => { fill(p, c, 10); for (let x = 0; x < 16; x += 2 + (R() * 2 | 0)) for (let y = 0; y < 16; y++) if (R() < .86) p(x, y, c[0] * k, c[1] * k, c[2] * k); };
const rings = (p, c, b) => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { const d = Math.max(Math.abs(x - 7.5), Math.abs(y - 7.5)) | 0, k = d === 7 ? 0 : d % 2 ? 1 : .84; p(x, y, ...(k ? c.map(v => v * k + R() * 8) : b)); } };
tile('oak', p => bark(p, [112, 84, 52], .7)); tile('oak_top', p => rings(p, [190, 152, 98], [96, 70, 42]));
tile('birch', p => { fill(p, [226, 224, 214], 9); for (let i = 0; i < 13; i++) { const x = R() * 14 | 0, y = R() * 16 | 0; for (let k = 0; k < 2 + R() * 3; k++) p(x + k, y, 52, 50, 48); } }); tile('birch_top', p => rings(p, [214, 196, 150], [220, 218, 208]));
tile('pine', p => bark(p, [82, 58, 40], .68)); tile('cherry', p => bark(p, [88, 50, 58], .7)); tile('cherry_top', p => rings(p, [224, 168, 160], [80, 44, 52]));
tile('leaves', (p) => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { const v = 105 + R() * 110; p(x, y, v, v, v, R() < .15 ? 0 : 255); } });
const planks = (p, c) => { fill(p, c, 8); for (let y = 3; y < 16; y += 4) for (let x = 0; x < 16; x++) p(x, y, c[0] * .68, c[1] * .68, c[2] * .68); for (let k = 0; k < 4; k++) for (let y = 0; y < 3; y++) p((k * 7 + 3) % 16, k * 4 + y, c[0] * .72, c[1] * .72, c[2] * .72); };
tile('planks', p => planks(p, [184, 146, 92])); tile('brick', p => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { const row = y >> 2, m = y % 4 === 3 || (x + (row % 2) * 4) % 8 === 7, d = R() * 14; m ? p(x, y, 196 + d, 188 + d, 176 + d) : p(x, y, 160 + d + (row * 13 % 3) * 7, 72 + d, 56 + d); } });
const ore = (name, cs) => tile(name, p => { stone(p); for (let i = 0; i < 6; i++) { const x = 1 + R() * 12 | 0, y = 1 + R() * 12 | 0; for (const [a, b, k] of [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 1], [2, 1, 1], [1, 2, 2]]) if (R() < .85) p(x + a, y + b, ...cs[k]); } });
ore('coal', [[44, 44, 48], [30, 30, 34], [66, 66, 72]]); ore('iron', [[222, 178, 146], [194, 146, 112], [240, 206, 178]]); ore('gold', [[250, 214, 70], [222, 170, 30], [255, 244, 160]]); ore('crystal', [[96, 236, 244], [48, 190, 226], [210, 255, 255]]);
tile('glass', p => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { const e = x === 0 || y === 0 || x === 15 || y === 15; p(x, y, 214, 236, 244, e || (x - y === 3 && x < 9) || (x - y === 5 && x < 8) ? 255 : 0); } });
tile('bedrock', p => { fill(p, [70, 70, 74], 60); }); tile('table_top', p => { planks(p, [170, 118, 70]); for (let i = 1; i < 15; i++) for (const k of [1, 5, 10, 14]) { p(i, k, 92, 58, 32); p(k, i, 92, 58, 32); } });
tile('table_side', p => { planks(p, [170, 118, 70]); for (let x = 0; x < 16; x++) p(x, 0, 92, 58, 32); for (let k = 0; k < 7; k++) { p(4, 4 + k, 110, 72, 40); p(11, 5 + k, 196, 202, 208); } for (let k = -2; k < 3; k++) p(4 + k, 4, 150, 156, 164); p(10, 11, 110, 72, 40); p(11, 12, 110, 72, 40); });
tile('boom_side', p => { fill(p, [226, 92, 40], 14); for (let x = 0; x < 16; x++) { for (const y of [0, 1, 14, 15]) p(x, y, 92, 60, 40); for (let y = 5; y < 11; y++) ((x + y) % 6 < 3) ? p(x, y, 250, 214, 60) : p(x, y, 40, 36, 40); } });
tile('boom_top', p => { fill(p, [150, 104, 66], 12); for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { const d = Math.hypot(x - 7.5, y - 7.5); if (d > 6.2 && d < 8) p(x, y, 92, 60, 40); if (d < 2) p(x, y, 30, 28, 30); if (d < 1) p(x, y, 240, 230, 210); } });
tile('chest', p => { planks(p, [190, 128, 60]); for (let i = 0; i < 16; i++) for (const k of [0, 15, 6]) { p(i, k, 84, 52, 26); if (k !== 6) p(k, i, 84, 52, 26); } for (let y = 5; y < 10; y++) for (let x = 6; x < 10; x++) p(x, y, 250, 210, 70); p(7, 7, 60, 40, 20); p(8, 7, 60, 40, 20); }); tile('chest_top', p => { planks(p, [190, 128, 60]); for (let i = 0; i < 16; i++) for (const k of [0, 15]) { p(i, k, 84, 52, 26); p(k, i, 84, 52, 26); } });
tile('lamp', p => { fill(p, [255, 226, 140], 20); for (let i = 0; i < 16; i++) for (const k of [0, 15]) { p(i, k, 120, 84, 50); p(k, i, 120, 84, 50); } }); tile('cactus', p => { fill(p, [82, 146, 62], 10); for (let x = 1; x < 16; x += 4) for (let y = 0; y < 16; y++) p(x, y, 58, 112, 46); for (let i = 0; i < 12; i++) p(1 + (R() * 4 | 0) * 4, R() * 16 | 0, 232, 236, 190); });
tile('torch', p => { for (let y = 6; y < 16; y++) for (let x = 7; x < 9; x++) p(x, y, y < 8 ? 255 : 146, y < 8 ? 226 : 108, y < 8 ? 120 : 62); });
const plant = (name, f) => tile(name, f); plant('tall', p => { for (let i = 0; i < 11; i++) { let x = 1 + R() * 14, h = 6 + R() * 10; const l = (R() - .5) * .3; for (let k = 0; k < h; k++) { const v = 130 + k * 7; p(x | 0, 15 - k, v, v, v); x += l; } } });
const flower = (name, c, c2, tall = 0) => plant(name, p => { for (let y = 7 - tall; y < 16; y++) p(7, y, 62, 140, 48); p(6, 12, 78, 160, 58); p(8, 11, 78, 160, 58); p(5, 11, 78, 160, 58); for (let y = -2; y < 3; y++) for (let x = -2; x < 3; x++) if (Math.abs(x) + Math.abs(y) < 4 - (R() < .1)) p(7 + x, 5 - tall + y, ...((!x && !y) ? c2 : c.map(v => v - R() * 26))); });
flower('red', [236, 62, 52], [255, 226, 90]); flower('yellow', [255, 214, 56], [216, 140, 30]); flower('blue', [96, 136, 255], [250, 250, 255], 1); flower('pink', [255, 170, 214], [255, 240, 180]);
plant('bush', p => { for (let i = 0; i < 6; i++) { let x = 8, y = 15; for (let k = 0; k < 11; k++) { p(x | 0, y, 140, 104, 60); y--; x += (R() - .5) * 2.6; } } }); plant('shroom', p => { for (let y = 10; y < 16; y++) for (let x = 7; x < 9; x++) p(x, y, 236, 226, 208); for (let y = 6; y < 11; y++) for (let x = 4; x < 12; x++) if (y > 7 || (x > 4 && x < 11)) p(x, y, 214, 52, 48); p(6, 8, 255, 240, 230); p(9, 7, 255, 240, 230); });
tile('water', p => { fill(p, [225, 235, 255], 26); clumps(p, [[255, 255, 255], [196, 214, 250]], 30); }); tile('fur', p => { fill(p, [226, 226, 226], 40); });
for (let k = 0; k < 6; k++) { rs = 99; tile('crack' + k, p => { for (let q = 0; q < 7; q++) { let a = q * .9 + R() * .5, x = 8, y = 8; const len = (3 + R() * 7) * (.35 + k * .15); for (let i = 0; i < len; i++) { a += (R() - .5) * 1.3; x += Math.cos(a); y += Math.sin(a); p(x | 0, y | 0, 14, 12, 14, 255); if (k > 2 && R() < .22) { let b = a + (R() < .5 ? 1.2 : -1.2), u = x, v = y; for (let w = 0; w < k; w++) { u += Math.cos(b); v += Math.sin(b); p(u | 0, v | 0, 24, 20, 22, 255); } } } } }); }
export const tileData = name => tiles[names[name]], tileId = name => names[name];
export function atlas() { const d = new Uint8Array(tiles.length * N * N * 4); tiles.forEach((t, i) => { for (let y = 0; y < N; y++) d.set(t.subarray(y * N * 4, y * N * 4 + N * 4), (i * N * N + (N - 1 - y) * N) * 4); }); const t = new THREE.DataArrayTexture(d, N, N, tiles.length); t.format = THREE.RGBAFormat; t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true; return t; }

// ---------------------------------------------------------------- blocks: textures [top, side, bottom], time to break, tool
export const B = {}, BLOCKS = [];
const def = (name, tex, o = {}) => { B[name] = BLOCKS.length; const t = tex ? (Array.isArray(tex) ? tex : [tex, tex, tex]) : null; BLOCKS.push({ id: BLOCKS.length, name, tex: t && t.map(tileId), icon: t, kind: 'cube', hard: .6, light: 0, solid: true, ...o }); };
def('air', null, { kind: 'air', solid: false }); def('grass', ['grass_top', 'grass_side', 'dirt'], { drop: 'dirt' }); def('dirt', 'dirt'); def('stone', 'stone', { hard: 1.6, tool: 'pick', drop: 'cobble' }); def('sand', 'sand', { hard: .5 }); def('snow', ['snow', 'snow_side', 'dirt'], { hard: .5 });
def('oak', ['oak_top', 'oak', 'oak_top'], { hard: 1.1, tool: 'axe', wood: 1 }); def('birch', ['birch_top', 'birch', 'birch_top'], { hard: 1.1, tool: 'axe', wood: 1 }); def('pine', ['oak_top', 'pine', 'oak_top'], { hard: 1.1, tool: 'axe', wood: 1 }); def('cherry', ['cherry_top', 'cherry', 'cherry_top'], { hard: 1.1, tool: 'axe', wood: 1 });
const leaf = (n, tint) => def(n, 'leaves', { kind: 'leaves', hard: .22, tint }); leaf('oakleaf', [.36, .66, .22]); leaf('birchleaf', [.62, .74, .26]); leaf('pineleaf', [.24, .48, .34]); leaf('cherryleaf', [1.0, .62, .80]); leaf('goldleaf', [1.0, .66, .16]);
def('planks', 'planks', { hard: .9, tool: 'axe' }); def('cobble', 'cobble', { hard: 1.5, tool: 'pick' }); def('brick', 'brick', { hard: 1.6, tool: 'pick' }); def('glass', 'glass', { kind: 'glass', hard: .3 }); def('sandstone', 'sandstone', { hard: 1.2, tool: 'pick' }); def('ice', 'ice', { hard: .6 });
def('coal', 'coal', { hard: 2, tool: 'pick' }); def('iron', 'iron', { hard: 2.4, tool: 'pick' }); def('gold', 'gold', { hard: 2.6, tool: 'pick' }); def('crystal', 'crystal', { hard: 3, tool: 'pick', light: 7 });
def('bedrock', 'bedrock', { hard: 1e9 }); def('table', ['table_top', 'table_side', 'planks'], { hard: 1, tool: 'axe' }); def('boom', ['boom_top', 'boom_side', 'boom_top'], { hard: .4 }); def('lamp', 'lamp', { hard: .4, light: 15 }); def('cactus', 'cactus', { hard: .5 });
def('chest', ['chest_top', 'chest', 'chest_top'], { hard: .8, tool: 'axe' }); def('torch', 'torch', { kind: 'torch', solid: false, hard: .05, light: 14 }); def('water', 'water', { kind: 'water', solid: false, hard: 1e9 });
for (const p of ['tall', 'red', 'yellow', 'blue', 'pink', 'bush', 'shroom']) def(p, p, { kind: 'plant', solid: false, hard: .05, drop: p === 'tall' ? null : p });
const OPQ = new Uint8Array(256), ABS = new Uint8Array(256), EMIT = new Uint8Array(256); BLOCKS.forEach(b => { OPQ[b.id] = b.kind === 'cube' && b.name !== 'ice' ? 1 : 0; ABS[b.id] = b.kind === 'leaves' ? 1 : b.kind === 'water' ? 2 : 0; EMIT[b.id] = b.light; });

// ---------------------------------------------------------------- noise and terrain
const P = new Uint8Array(512);
export function seedWorld(s) { rs = s >>> 0; const a = [...Array(256).keys()]; for (let i = 255; i > 0; i--) { const j = R() * (i + 1) | 0;[a[i], a[j]] = [a[j], a[i]]; } for (let i = 0; i < 512; i++) P[i] = a[i & 255]; }
const fade = t => t * t * t * (t * (t * 6 - 15) + 10), mix = (a, b, t) => a + (b - a) * t, G3 = (h, x, y, z) => { h &= 15; const u = h < 8 ? x : y, v = h < 4 ? y : h === 12 || h === 14 ? x : z; return ((h & 1) ? -u : u) + ((h & 2) ? -v : v); };
export function noise(x, y, z = .37) {
  const X = Math.floor(x), Y = Math.floor(y), Z = Math.floor(z); x -= X; y -= Y; z -= Z; const i = X & 255, j = Y & 255, k = Z & 255, u = fade(x), v = fade(y), w = fade(z), A = P[i] + j, AA = P[A] + k, AB = P[A + 1] + k, Bq = P[i + 1] + j, BA = P[Bq] + k, BB = P[Bq + 1] + k;
  return mix(mix(mix(G3(P[AA], x, y, z), G3(P[BA], x - 1, y, z), u), mix(G3(P[AB], x, y - 1, z), G3(P[BB], x - 1, y - 1, z), u), v), mix(mix(G3(P[AA + 1], x, y, z - 1), G3(P[BA + 1], x - 1, y, z - 1), u), mix(G3(P[AB + 1], x, y - 1, z - 1), G3(P[BB + 1], x - 1, y - 1, z - 1), u), v), w);
}
const fbm = (x, y, o) => { let s = 0, a = 1, t = 0; for (let i = 0; i < o; i++) { s += noise(x, y, i * 7.3) * a; t += a; a *= .5; x *= 2.03; y *= 2.03; } return s / t; }, ss = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
export function land(x, z) {      // height and biome of one column
  const c = fbm(x / 330, z / 330, 3), hill = fbm(x / 80 + 31, z / 80, 4), m = ss(.02, .28, noise(x / 210 + 50, z / 210)), r = Math.max(0, 1 - Math.abs(fbm(x / 95, z / 95 + 77, 4)) * 2.6);
  const h = SEA + 4 + c * 40 + hill * 11 + m * r * r * 34, t = noise(x / 230 + 200, z / 230 + 9) + hill * .06, w = noise(x / 170 - 100, z / 170 + 70);
  return { h: Math.max(6, Math.min(H - 16, Math.floor(h))), bio: t > .20 ? 'desert' : t < -.22 ? 'snow' : w > .16 ? 'cherry' : w < -.2 ? 'plains' : 'forest', m: m * r };
}
const rngAt = (x, z, k) => { let s = (Math.imul(x, 374761393) ^ Math.imul(z, 668265263) ^ Math.imul(k + P[3], 1274126177)) >>> 0; return () => ((s = (Math.imul(s ^ (s >>> 15), 2246822519) + 1013904223) >>> 0) / 4294967296); };
// villages: at most one in every 112 x 112 piece of land, only where the ground is flat enough
const vill = new Map(), VR = 112;
export function village(rx, rz) {
  const k = rx + ',' + rz; if (vill.has(k)) return vill.get(k); let v = null; const r = rngAt(rx, rz, 5);
  for (let i = 0; i < 14 && !v; i++) {
    const x = rx * VR + 26 + r() * 60 | 0, z = rz * VR + 26 + r() * 60 | 0, q = land(x, z); if (q.h < SEA + 3 || q.h > SEA + 18 || q.m > .15 || q.bio === 'desert') continue;
    const hs = []; for (let a = 0; a < 8; a++) hs.push(land(Math.round(x + Math.cos(a * .785) * 15), Math.round(z + Math.sin(a * .785) * 15)).h); if (Math.max(...hs) - Math.min(...hs) > 8 || Math.min(...hs) < SEA + 2) continue;
    v = { x, z, h: q.h, houses: [] }; const n = 6; for (let j = 0; j < n; j++) { const a = (j + r() * .3) / n * 6.283, d = 15 + r() * 4, hx = Math.round(x + Math.cos(a) * d), hz = Math.round(z + Math.sin(a) * d); v.houses.push({ x: hx, z: hz, h: land(hx, hz).h, ax: Math.abs(hx - x) > Math.abs(hz - z), s: Math.abs(hx - x) > Math.abs(hz - z) ? Math.sign(x - hx) : Math.sign(z - hz), roof: [B.brick, B.pine, B.cherry][j % 3], loot: j % 2 === 0 }); }
  }
  vill.set(k, v); return v;
}
const nearVillage = (x, z) => { const v = village(Math.floor(x / VR), Math.floor(z / VR)); return v && Math.hypot(v.x - x, v.z - z) < 26; };
function buildVillage(v, put) {
  for (const o of v.houses) {
    const at = (a, b, y, k) => o.ax ? put(o.x + a * o.s, o.h + y, o.z + b, k) : put(o.x + b, o.h + y, o.z + a * o.s, k);
    for (let i = 3; i < 18; i++) for (const w of [0, 1]) { const px = Math.round(o.x + (v.x - o.x) * i / 18) + (o.ax ? 0 : w), pz = Math.round(o.z + (v.z - o.z) * i / 18) + (o.ax ? w : 0), h = land(px, pz).h; put(px, h, pz, B.cobble); put(px, h + 1, pz, 0); }
    for (let a = -4; a <= 5; a++) for (let b = -4; b <= 4; b++) { for (let y = 1; y < 11; y++) at(a, b, y, 0); if (Math.abs(a) < 4 && Math.abs(b) < 4) { for (let y = -5; y < 0; y++) at(a, b, y, B.cobble); at(a, b, 0, B.planks); } }
    for (let y = 1; y < 5; y++) for (let a = -3; a <= 3; a++) for (let b = -3; b <= 3; b++) { const ea = Math.abs(a) === 3, eb = Math.abs(b) === 3; if (!ea && !eb) continue; at(a, b, y, ea && eb ? B.oak : y === 1 ? B.cobble : (y === 2 || y === 3) && (ea ? Math.abs(b) === 1 && a < 0 || Math.abs(b) === 2 && a > 0 : Math.abs(a) === 1) ? B.glass : B.planks); }
    at(3, 0, 1, 0); at(3, 0, 2, 0); at(4, 1, 1, B.torch); at(4, 0, 0, B.cobble);
    for (let k = 0; k < 5; k++) for (let a = -4; a <= 4; a++) { at(a, -4 + k, 5 + k - 1, o.roof); at(a, 4 - k, 5 + k - 1, o.roof); if (Math.abs(a) === 3) for (let b = -3 + k; b <= 3 - k; b++) at(a, b, 5 + k - 1 + 0, k === 1 && b === 0 ? B.glass : B.planks); }
    for (let a = -4; a <= 4; a++) for (let k = 0; k < 5; k++) { at(a, -4 + k, 4 + k, o.roof); at(a, 4 - k, 4 + k, o.roof); }
    at(0, 0, 7, B.oak); at(0, 0, 6, B.lamp); at(-2, 2, 1, B.table); if (o.loot) at(-2, -2, 1, B.chest);
  }
  const h = v.h; for (let a = -2; a <= 2; a++) for (let b = -2; b <= 2; b++) { const e = Math.max(Math.abs(a), Math.abs(b)); for (let y = 1; y < 7; y++) put(v.x + a, h + y, v.z + b, 0); for (let y = -4; y < 1; y++) put(v.x + a, h + y, v.z + b, e === 2 ? B.cobble : B.water); if (e === 2) put(v.x + a, h + 1, v.z + b, B.cobble); put(v.x + a, h + 5, v.z + b, B.brick); if (e < 2) put(v.x + a, h + 6, v.z + b, B.brick); if (Math.abs(a) === 2 && Math.abs(b) === 2) for (let y = 2; y < 5; y++) put(v.x + a, h + y, v.z + b, B.oak); } put(v.x, h + 4, v.z, B.lamp);
}
const treeCache = new Map();
function trees(cx, cz) {
  const k = cx + ',' + cz; if (treeCache.has(k)) return treeCache.get(k); const r = rngAt(cx, cz, 1), out = [];
  for (let i = 0; i < 9; i++) { const x = cx * C + (r() * 16 | 0), z = cz * C + (r() * 16 | 0), q = r(), f = r(), { h, bio, m } = land(x, z); if (nearVillage(x, z) || h <= SEA + 1 || m > .62 || q > { forest: .72, cherry: .4, plains: .07, snow: .42, desert: .2 }[bio]) continue; if (out.some(o => Math.abs(o.x - x) + Math.abs(o.z - z) < 4)) continue; out.push({ x, z, h, f, kind: bio === 'forest' ? (f < .28 ? 'birch' : f > .86 ? 'gold' : 'oak') : bio === 'plains' ? 'oak' : bio === 'snow' ? 'pine' : bio }); }
  treeCache.set(k, out); return out;
}
function stamp(t, put) {
  const { x, z, h, f, kind } = t;
  if (kind === 'desert') { for (let y = 1; y <= 2 + f * 2; y++) put(x, h + y, z, B.cactus); return; }
  if (kind === 'pine') { const n = 8 + (f * 4 | 0); for (let y = 2; y <= n + 1; y++) { const q = y > n ? 0 : Math.max(1, Math.round((n - y) * .42 + (y % 2 ? .8 : 0))); for (let a = -q; a <= q; a++) for (let b = -q; b <= q; b++) if (Math.abs(a) + Math.abs(b) <= q + (q > 1 ? 1 : 0)) put(x + a, h + y, z + b, B.pineleaf, 1); } for (let y = 1; y < n; y++) put(x, h + y, z, B.pine); return; }
  const ch = kind === 'cherry', n = kind === 'birch' ? 6 + (f * 9 % 3 | 0) : 4 + (f * 9 % 3 | 0), wood = ch ? B.cherry : kind === 'birch' ? B.birch : B.oak, leaf_ = ch ? B.cherryleaf : kind === 'birch' ? B.birchleaf : kind === 'gold' ? B.goldleaf : B.oakleaf, R0 = ch ? 4.1 : 2.75, ry = ch ? 1.9 : 2.2;
  for (let a = -5; a <= 5; a++) for (let b = -5; b <= 5; b++) for (let y = -2; y <= 3; y++) { const d = Math.hypot(a / R0, y / ry, b / R0) + (noise((x + a) * .7, (h + y) * .7, (z + b) * .7)) * .34; if (d < 1) put(x + a, h + n + y, z + b, leaf_, 1); }
  for (let y = 1; y <= n; y++) put(x, h + y, z, wood); if (ch) for (const s of [-1, 1]) { put(x + s, h + n - 1, z, wood); put(x + 2 * s, h + n, z, wood); }
}
const chunks = new Map(), key = (a, b) => a + ',' + b; export { chunks };
export function chunk(cx, cz) {
  const k = key(cx, cz); let c = chunks.get(k); if (c) return c; const D = new Uint8Array(C * C * H), at = (x, y, z) => x + z * C + y * C * C; c = { cx, cz, D, dirty: true }; const r = rngAt(cx, cz, 2);
  for (let z = 0; z < C; z++) for (let x = 0; x < C; x++) {
    const wx = cx * C + x, wz = cz * C + z, { h, bio, m } = land(wx, wz), beach = h <= SEA + 1, high = h > SEA + 30 + noise(wx / 9, wz / 9) * 6, rock = m > .55 && !high;
    const top = beach ? B.sand : bio === 'desert' ? B.sand : high || bio === 'snow' ? B.snow : rock ? B.stone : B.grass, sub = beach || bio === 'desert' ? B.sand : rock || high ? B.stone : B.dirt;
    for (let y = 0; y <= Math.max(h, SEA); y++) {
      let b = y > h ? (bio === 'snow' && y === SEA ? B.ice : B.water) : y === h ? top : y > h - 4 ? sub : bio === 'desert' && y > h - 9 ? B.sandstone : B.stone; if (y === 0) b = B.bedrock;
      if (y > 2 && y <= h && !(beach && y > h - 5)) { const n1 = noise(wx / 19, y / 13, wz / 19), n2 = noise(wx / 19 + 60, y / 13 + 20, wz / 19 + 9); if (n1 * n1 + n2 * n2 < .0085 + Math.max(0, 26 - y) * .0006) b = B.air; }
      D[at(x, y, z)] = b;
    }
    const g = D[at(x, h, z)]; if (g === B.grass && h + 1 < H) { const q = r(), patch = noise(wx / 13, wz / 13 + 400); if (q < .16 + patch * .3) D[at(x, h + 1, z)] = B.tall; else if (q > .965 - patch * .06) D[at(x, h + 1, z)] = [B.red, B.yellow, B.blue, B.pink][bio === 'cherry' ? 3 : (noise(wx / 23, wz / 23) * 6 + 3) % 3 | 0]; } else if (g === B.sand && !beach && r() < .012) D[at(x, h + 1, z)] = B.bush;
  }
  for (const [b, n, top, s] of [[B.coal, 16, 62, 8], [B.iron, 11, 46, 6], [B.gold, 5, 26, 5], [B.crystal, 5, 20, 5]]) for (let i = 0; i < n; i++) { let x = r() * 16 | 0, y = 3 + (r() * top | 0), z = r() * 16 | 0; for (let q = 0; q < s; q++) { if (x >= 0 && z >= 0 && x < 16 && z < 16 && y > 1 && y < H && D[at(x, y, z)] === B.stone) D[at(x, y, z)] = b; const d = r() * 3 | 0, e = r() < .5 ? -1 : 1; d === 0 ? x += e : d === 1 ? y += e : z += e; } }
  const put = (x, y, z, b, soft) => { x -= cx * C; z -= cz * C; if (x < 0 || z < 0 || x >= C || z >= C || y >= H) return; const i = at(x, y, z); if (!soft || !D[i] || BLOCKS[D[i]].kind === 'plant') D[i] = b; };
  for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (const t of trees(cx + a, cz + b)) stamp(t, put);
  for (const a of [-14, 14]) for (const b of [-14, 14]) { const v = village(Math.floor((cx * C + 8 + a) / VR), Math.floor((cz * C + 8 + b) / VR)); if (v && !c.v?.includes(v) && Math.abs(v.x - cx * C - 8) < 36 && Math.abs(v.z - cz * C - 8) < 36) { (c.v ||= []).push(v); buildVillage(v, put); } }
  chunks.set(k, c); return c;
}
export const get = (x, y, z) => { if (y < 0) return B.bedrock; if (y >= H) return 0; const c = chunk(x >> 4, z >> 4); return c.D[(x & 15) + (z & 15) * C + y * C * C]; };
export function set(x, y, z, b) {
  if (y < 1 || y >= H) return; const c = chunk(x >> 4, z >> 4), i = (x & 15) + (z & 15) * C + y * C * C, o = c.D[i]; c.D[i] = b; const far = EMIT[o] || EMIT[b] ? 14 : OPQ[o] !== OPQ[b] ? 7 : 1;
  for (let a = -1; a <= 1; a++) for (let q = -1; q <= 1; q++) { const lx = x & 15, lz = z & 15; if ((a < 0 && lx - far >= 0) || (a > 0 && lx + far < 16) || (q < 0 && lz - far >= 0) || (q > 0 && lz + far < 16)) continue; const n = chunks.get(key((x >> 4) + a, (z >> 4) + q)); if (n) { n.dirty = true; n.hot = true; } }
}

// ---------------------------------------------------------------- light: flood fill in a 3x3 chunk volume, then the mesh of the middle one
const V = 48, V2 = V * V, vb = new Uint8Array(V2 * H), sky = new Uint8Array(V2 * H), blk = new Uint8Array(V2 * H), Q = new Int32Array(V2 * H * 3);
function flow(L, tail) { let head = 0; while (head < tail) { const i = Q[head++], l = L[i]; if (l < 2) continue; const x = i % V, z = (i / V | 0) % V, y = i / V2 | 0; const go = j => { if (OPQ[vb[j]]) return; const n = l - 1 - ABS[vb[j]]; if (n > L[j]) { L[j] = n; Q[tail++] = j; } }; if (x > 0) go(i - 1); if (x < V - 1) go(i + 1); if (z > 0) go(i - V); if (z < V - 1) go(i + V); if (y > 0) go(i - V2); if (y < H - 1) go(i + V2); } }
function gather(cx, cz) {
  for (let a = 0; a < 3; a++) for (let b = 0; b < 3; b++) { const D = chunk(cx + a - 1, cz + b - 1).D; for (let y = 0; y < H; y++) for (let z = 0; z < C; z++) { const s = z * C + y * C * C; vb.set(D.subarray(s, s + C), a * C + (b * C + z) * V + y * V2); } }
  sky.fill(0); blk.fill(0); let t = 0;
  for (let z = 0; z < V; z++) for (let x = 0; x < V; x++) { let l = 15; for (let y = H - 1; y >= 0 && l > 0; y--) { const i = x + z * V + y * V2, b = vb[i]; if (OPQ[b]) break; l -= ABS[b]; if (l < 1) break; sky[i] = l; } }
  for (let y = 0; y < H; y++) for (let z = 1; z < V - 1; z++) for (let x = 1; x < V - 1; x++) { const i = x + z * V + y * V2, l = sky[i]; if (l > 1 && (sky[i - 1] < l - 1 && !OPQ[vb[i - 1]] || sky[i + 1] < l - 1 && !OPQ[vb[i + 1]] || sky[i - V] < l - 1 && !OPQ[vb[i - V]] || sky[i + V] < l - 1 && !OPQ[vb[i + V]])) Q[t++] = i; }
  flow(sky, t); t = 0; for (let i = 0; i < vb.length; i++) if (EMIT[vb[i]]) { blk[i] = EMIT[vb[i]]; Q[t++] = i; } flow(blk, t);
}
// [normal delta, u delta, v delta, normal, corners(u,v -> position), brightness, texture slot]
const F = [[[0, 1, 0], [1, 0, 0], [0, 0, -1], 1, 0], [[0, -1, 0], [1, 0, 0], [0, 0, 1], .55, 2], [[1, 0, 0], [0, 0, -1], [0, 1, 0], .72, 1], [[-1, 0, 0], [0, 0, 1], [0, 1, 0], .72, 1], [[0, 0, 1], [1, 0, 0], [0, 1, 0], .86, 1], [[0, 0, -1], [-1, 0, 0], [0, 1, 0], .86, 1]];
const di = d => d[0] + d[2] * V + d[1] * V2, big = new Float32Array(6e6);
export const FACES = F;
function out() { return { n: 0, a: [] }; }
const biomeTint = (x, z) => { const { bio } = land(x, z), q = noise(x / 14, z / 14) * .16; const c = { forest: [.44, .74, .26], plains: [.58, .78, .30], cherry: [.52, .82, .40], snow: [.46, .66, .46], desert: [.74, .72, .36] }[bio]; return [c[0] * (1 + q), c[1] * (1 + q * .6), c[2] * (1 + q)]; };
export function meshChunk(cx, cz) {
  gather(cx, cz); const S = [[], []]; const over = tileId('grass_over'), tints = new Map(), tintAt = (x, z) => { const k = x * 16 + z; if (!tints.has(k)) tints.set(k, biomeTint(cx * C + x, cz * C + z)); return tints.get(k); };
  const quad = (o, pts, layer, uv, lights, tint) => { for (let k = 0; k < 4; k++) o.push(pts[k][0], pts[k][1], pts[k][2], uv[k][0], uv[k][1], layer, lights[k][0], lights[k][1], lights[k][2], lights[k][3], tint[0], tint[1], tint[2]); };
  const UV = [[0, 0], [1, 0], [1, 1], [0, 1]], W1 = [1, 1, 1];
  for (let y = 0; y < H - 1; y++) for (let z = 0; z < C; z++) for (let x = 0; x < C; x++) {
    const i = x + 16 + (z + 16) * V + y * V2, b = vb[i]; if (!b) continue; const D = BLOCKS[b], kind = D.kind;
    if (kind === 'plant') { const L = [sky[i] / 15, blk[i] / 15], t = b === B.tall ? tintAt(x, z) : W1, jx = ((x * 7 + z * 13 + cx) % 5 - 2) * .07, jz = ((x * 11 + z * 5 + cz) % 5 - 2) * .07; for (const [ax, az, bx, bz] of [[.12, .12, .88, .88], [.88, .12, .12, .88]]) quad(S[0], [[x + ax + jx, y, z + az + jz], [x + bx + jx, y, z + bz + jz], [x + bx + jx, y + 1, z + bz + jz], [x + ax + jx, y + 1, z + az + jz]], D.tex[0], UV, [[...L, .8, 0], [...L, .8, 0], [...L, 1, 1], [...L, 1, 1]], t); continue; }
    if (kind === 'torch') { const L = [1, 1, 1, 3], a = 7 / 16, c = 9 / 16, h = 10 / 16, uv = [[a, 0], [c, 0], [c, h], [a, h]], l4 = [L, L, L, L]; quad(S[0], [[x + a, y, z + c], [x + c, y, z + c], [x + c, y + h, z + c], [x + a, y + h, z + c]], D.tex[0], uv, l4, W1); quad(S[0], [[x + c, y, z + a], [x + a, y, z + a], [x + a, y + h, z + a], [x + c, y + h, z + a]], D.tex[0], uv, l4, W1); quad(S[0], [[x + c, y, z + c], [x + c, y, z + a], [x + c, y + h, z + a], [x + c, y + h, z + c]], D.tex[0], uv, l4, W1); quad(S[0], [[x + a, y, z + a], [x + a, y, z + c], [x + a, y + h, z + c], [x + a, y + h, z + a]], D.tex[0], uv, l4, W1); quad(S[0], [[x + a, y + h, z + c], [x + c, y + h, z + c], [x + c, y + h, z + a], [x + a, y + h, z + a]], D.tex[0], [[a, .5], [c, .5], [c, .62], [a, .62]], l4, W1); continue; }
    const wet = kind === 'water', o = S[wet || b === B.ice ? 1 : 0];
    for (let f = 0; f < 6; f++) {
      const [n, u, v, br, slot] = F[f]; if (y === 0 && f === 1) continue; const j = i + di(n), nb = vb[j]; if (OPQ[nb] || (nb === b && (kind !== 'cube' || b === B.ice)) || (wet && nb === B.ice) || (b === B.ice && nb === B.water) || (kind === 'leaves' && BLOCKS[nb].kind === 'leaves')) continue;
      const pts = [], li = [], du = di(u), dv = di(v), low = wet && vb[i + V2] !== B.water ? .12 : 0;
      for (let k = 0; k < 4; k++) {
        const su = k === 1 || k === 2 ? 1 : -1, sv = k > 1 ? 1 : -1, p = [x + .5 + n[0] * .5 + (u[0] * su + v[0] * sv) * .5, y + .5 + n[1] * .5 + (u[1] * su + v[1] * sv) * .5, z + .5 + n[2] * .5 + (u[2] * su + v[2] * sv) * .5]; if (low && p[1] > y + .5) p[1] -= low; pts.push(p);
        const a = j + du * su, c = j + dv * sv, d = a + dv * sv, oa = OPQ[vb[a]], oc = OPQ[vb[c]], od = OPQ[vb[d]] || (oa && oc); let s = sky[j], q = blk[j], m = 1; if (!oa) { s += sky[a]; q += blk[a]; m++; } if (!oc) { s += sky[c]; q += blk[c]; m++; } if (!od) { s += sky[d]; q += blk[d]; m++; }
        const ao = wet ? 1 : [1, .8, .62, .46][oa && oc ? 3 : oa + oc + (od ? 1 : 0)]; li.push([s / m / 15, Math.max(q / m, EMIT[b] ? 13 : 0) / 15, ao * br, EMIT[b] ? 3 : wet ? 2 : kind === 'leaves' ? .5 : 0]);
      }
      const t = kind === 'leaves' ? D.tint : wet ? W1 : b === B.grass && f === 0 ? tintAt(x, z) : W1, flip = li[0][2] + li[2][2] < li[1][2] + li[3][2]; const ord = flip ? [1, 2, 3, 0] : [0, 1, 2, 3]; quad(o, ord.map(k => pts[k]), D.tex[slot], ord.map(k => UV[k]), ord.map(k => li[k]), t);
      if (b === B.grass && f > 1) quad(o, ord.map(k => [pts[k][0] + n[0] * .002, pts[k][1], pts[k][2] + n[2] * .002]), over, ord.map(k => UV[k]), ord.map(k => li[k]), tintAt(x, z));
    }
  }
  return S.map(a => { if (!a.length) return null; const g = new THREE.BufferGeometry(), I = new THREE.InterleavedBuffer(new Float32Array(a), 13); g.setAttribute('position', new THREE.InterleavedBufferAttribute(I, 3, 0)); g.setAttribute('uvl', new THREE.InterleavedBufferAttribute(I, 3, 3)); g.setAttribute('light', new THREE.InterleavedBufferAttribute(I, 4, 6)); g.setAttribute('tint', new THREE.InterleavedBufferAttribute(I, 3, 10)); const q = a.length / 52, ix = new Uint32Array(q * 6); for (let k = 0; k < q; k++) ix.set([k * 4, k * 4 + 1, k * 4 + 2, k * 4, k * 4 + 2, k * 4 + 3], k * 6); g.setIndex(new THREE.BufferAttribute(ix, 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(8, H / 2, 8), 56); return g; });
}
export const lightAt = (x, y, z) => { const c = chunks.get(key(x >> 4, z >> 4)); if (!c || !c.lit || y >= H) return [15, 0]; const i = (x & 15) + (z & 15) * C + Math.max(0, y) * C * C; return [c.lit[i] >> 4, c.lit[i] & 15]; };
export function keepLight(c) { const l = c.lit || (c.lit = new Uint8Array(C * C * H)); for (let y = 0; y < H; y++) for (let z = 0; z < C; z++) for (let x = 0; x < C; x++) { const i = x + 16 + (z + 16) * V + y * V2; l[x + z * C + y * C * C] = sky[i] << 4 | blk[i]; } }
