// 1 HOUR CRAFT — the game
import * as THREE from 'three'; import * as K from './world.js'; import * as D from './render.js';
const { B, BL, H, SEA, get, light, set, setRaw, relight, land, rnd, clamp, lerp, sstep, n2 } = K, { U } = D, $ = s => document.querySelector(s), v3 = (...a) => new THREE.Vector3(...a);
D.init($('#view')); const { scene, wet, cam } = D;
const P = { x: 0, y: 100, z: 0, yaw: 0, pitch: 0, vx: 0, vy: 0, vz: 0, fly: false, ground: false }; let day = .1, RAD = 7;
// the sky islands near the start
for (const [x, z, y, r, k] of [[668, 52, 139, 30, 1], [700, 18, 150, 13, 2], [630, 24, 146, 11, 3], [706, 80, 144, 10, 4], [648, 92, 134, 8, 5]]) K.addIsland(x, z, y, r, k);
// ------------------------------------------------ streaming
const far = new THREE.Group(), tiles = new Map(); scene.add(far); const FT = 64;
function show(c) { for (const m of c.m) { m.parent.remove(m); m.geometry.dispose(); } c.m = []; const r = K.build(c); for (const [k, mat, par] of [['solid', D.matT, scene], ['cut', D.matC, scene], ['fluff', D.matC, scene], ['cave', D.matT, scene], ['water', D.matW, wet]]) { if (!r[k].n) continue; const m = new THREE.Mesh(r[k].geo(), mat); m.position.set(c.cx * 16, 0, c.cz * 16); m.updateMatrixWorld(); m.matrixAutoUpdate = false; m.kind = k; m.cx = c.cx; m.cz = c.cz; par.add(m); c.m.push(m); } c.dirty = false; c.shown = true; }
function stream(n = 1) {
  const px = Math.floor(P.x / 16), pz = Math.floor(P.z / 16); let work = 0; const L = []; for (let z = -RAD; z <= RAD; z++) for (let x = -RAD; x <= RAD; x++) { const c = K.chunk(px + x, pz + z); if (!c || !c.shown || c.dirty) L.push([x * x + z * z - (c && c.shown ? 3 : 0), px + x, pz + z]); } L.sort((a, b) => a[0] - b[0]);
  for (const [d, x, z] of L) { if (work >= n) return false; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) K.ensure(x + a, z + b); show(K.chunk(x, z)); work++; }
  for (const c of [...K.CK.values()]) if (Math.max(Math.abs(c.cx - px), Math.abs(c.cz - pz)) > RAD + 2) { for (const m of c.m) { m.parent.remove(m); m.geometry.dispose(); } K.drop(c); }
  const tx = Math.floor(P.x / FT), tz = Math.floor(P.z / FT), want = new Set(), M = 11; const T = []; for (let z = -M; z <= M; z++) for (let x = -M; x <= M; x++) { const d = Math.hypot(x, z); if (d > M) continue; const s = d < 4.6 ? 4 : 8, k = (tx + x) + ',' + (tz + z) + ',' + s; want.add(k); if (!tiles.has(k)) T.push([d, tx + x, tz + z, s, k]); } T.sort((a, b) => a[0] - b[0]);
  for (const [d, x, z, s, k] of T) { if (work >= n) return false; const m = new THREE.Mesh(K.farTile(x * FT, z * FT, FT, s).geo(FT), D.matF); m.position.set(x * FT, 0, z * FT); m.updateMatrixWorld(); m.matrixAutoUpdate = false; far.add(m); tiles.set(k, m); work += .5; }
  for (const [k, m] of tiles) if (!want.has(k)) { far.remove(m); m.geometry.dispose(); tiles.delete(k); } U.uNear.value.set((px + .5) * 16, (pz + .5) * 16, (RAD + .5) * 16); return true;
}
function sight() { const cx = cam.position.x / 16 - .5, cz = cam.position.z / 16 - .5, L = light(Math.floor(cam.position.x), Math.floor(cam.position.y), Math.floor(cam.position.z)) >> 4, g = land(Math.floor(cam.position.x), Math.floor(cam.position.z)).h, under = cam.position.y < g + 1 || L < 9; let w = 0; for (const c of K.CK.values()) for (const m of c.m) { const d = Math.hypot(m.cx - cx, m.cz - cz); if (m.kind === 'cave') m.visible = under && d < 5; else if (m.kind === 'fluff') m.visible = d < 4.2; else if (m.kind === 'water') w = 1; } D.stat.water = !!w; }
function top(x, z) { for (let y = H - 1; y > 0; y--) { const b = get(Math.floor(x), y, Math.floor(z)); if (BL[b].solid && !BL[b].leaf) return y + 1; } return 1; }
let last = performance.now();
function loop(now) { requestAnimationFrame(loop); const dt = Math.min(.05, (now - last) / 1000); last = now; U.uTime.value += dt; stream(1); cam.position.set(P.x, P.y + 1.62, P.z); cam.rotation.set(P.pitch, P.yaw, 0); D.setSky(day); sight(); D.stat.under = false; D.frame({ far }); }
requestAnimationFrame(loop);
window.G = { P, K, D, U, stream, top, get, set, land, B, scene, wet, cam, far, time: v => { day = v; }, fly: (x, y, z, a, b) => Object.assign(P, { x, y, z, yaw: a, pitch: b, fly: true }), setR: r => { RAD = r; } };
