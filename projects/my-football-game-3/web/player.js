// Realistic footballer: skinned body + kit built by tools/build_player.py
import * as THREE from 'three';
export let RIG = null;
export async function loadRig(url) {
  const buf = await (await fetch(url)).arrayBuffer(), n = new DataView(buf).getUint32(0, true);
  const h = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))), o = 4 + n, geo = {};
  const A = (T, [off, size]) => new T(buf.slice(o + off, o + off + size * T.BYTES_PER_ELEMENT));
  for (const [k, g] of Object.entries(h.groups)) {
    const b = new THREE.BufferGeometry();
    b.setAttribute('position', new THREE.BufferAttribute(A(Float32Array, g.pos), 3));
    b.setAttribute('uv', new THREE.BufferAttribute(A(Float32Array, g.uv), 2));
    b.setAttribute('skinIndex', new THREE.BufferAttribute(A(Uint16Array, g.si), 4));
    b.setAttribute('skinWeight', new THREE.BufferAttribute(A(Float32Array, g.sw), 4));
    b.setIndex(new THREE.BufferAttribute(A(Uint32Array, g.idx), 1));
    if (k === 'shirt') { const u = b.attributes.uv; for (let i = 0; i < u.count; i++) u.setY(i, (u.getY(i) + 1) / 2); }
    weld(b); geo[k] = b;
  }
  RIG = { bones: h.bones, geo, eyes: h.eyes }; return RIG;
}
// normals that ignore uv seams
function weld(b) {
  b.computeVertexNormals(); const p = b.attributes.position, n = b.attributes.normal, m = new Map();
  for (let i = 0; i < p.count; i++) { const k = `${p.getX(i).toFixed(5)},${p.getY(i).toFixed(5)},${p.getZ(i).toFixed(5)}`; const e = m.get(k) || [0, 0, 0, []]; e[0] += n.getX(i); e[1] += n.getY(i); e[2] += n.getZ(i); e[3].push(i); m.set(k, e); }
  for (const [x, y, z, l] of m.values()) { const s = Math.hypot(x, y, z) || 1; for (const i of l) n.setXYZ(i, x / s, y / s, z / s); }
}
export function makeSkeleton() {
  const B = {}, list = [];
  for (const b of RIG.bones) { const o = new THREE.Bone(); o.name = b.name; const par = RIG.bones.find(q => q.name === b.parent); o.position.set(...b.pos.map((v, i) => v - (par ? par.pos[i] : 0))); if (b.parent) B[b.parent].add(o); B[b.name] = o; list.push(o); }
  return { B, list };
}
// ------------------------------------------------------------------ helpers
const rng = s => { s >>>= 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); };
const hex = c => '#' + c.toString(16).padStart(6, '0');
export function canvasTex(w, h, draw, linear) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = linear ? THREE.NoColorSpace : THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
const TL = new THREE.TextureLoader(), cache = {};
const once = (k, f) => cache[k] || (cache[k] = f());
export async function preload(n = 12) {
  for (let i = 0; i < n; i++) { const t = await TL.loadAsync(`assets/face_${i}.jpg`); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.wrapS = THREE.RepeatWrapping; cache['face' + i] = t; }
  cache.folds = await TL.loadAsync('assets/folds.jpg'); cache.folds.wrapS = cache.folds.wrapT = THREE.RepeatWrapping;
}
export const HAIRC = [0x3a2416, 0x16110f, 0x966434, 0x0f0c0b, 0x1e1612, 0xcda05c, 0x1a1310, 0x0c0a0a, 0x78361a, 0x120e0c, 0x6b4226, 0x1c1512];
// ---- kits: {base, second, trim, shorts, socks, pattern, num, name}
function shirtTex(k, S = 2048) {
  return canvasTex(S, S, (g, w, h) => { g.scale(S / 2048, S / 2048); w = h = 2048;
    const H = h / 2, r = rng(7); g.fillStyle = hex(k.base); g.fillRect(0, 0, w, h); const s = hex(k.second);
    for (const o of [0, w / 2]) {
      g.save(); g.beginPath(); g.rect(o, 0, w / 2, H); g.clip(); g.fillStyle = s;
      if (k.pattern === 'pixel') for (let y = 0; y < H; y += 32) for (let x = 0; x < w / 2; x += 32) { const q = y / H; if (r() < (q - .28) * 1.25) { g.globalAlpha = .35 + .5 * r(); g.fillRect(o + x, y, 32, 32); } }
      if (k.pattern === 'stripes') for (let x = -64; x < w / 2; x += 192) g.fillRect(o + x + 32, 0, 96, H);
      if (k.pattern === 'sash') { g.beginPath(); g.moveTo(o + w * .10, H); g.lineTo(o + w * .22, H); g.lineTo(o + w * .42, 0); g.lineTo(o + w * .30, 0); g.fill(); }
      if (k.pattern === 'hoops') for (let y = 40; y < H; y += 190) g.fillRect(o, y, w / 2, 95);
      if (k.pattern === 'suit' && !o) { const m = w / 4; g.beginPath(); g.moveTo(m - 130, 0); g.lineTo(m + 130, 0); g.lineTo(m, 620); g.fill(); g.fillStyle = '#d81e35'; g.beginPath(); g.moveTo(m - 34, 90); g.lineTo(m + 34, 90); g.lineTo(m + 20, 150); g.lineTo(m + 44, 500); g.lineTo(m, 570); g.lineTo(m - 44, 500); g.lineTo(m - 20, 150); g.fill(); g.strokeStyle = '#4a4e5e'; g.lineWidth = 10; for (const q of [-1, 1]) { g.beginPath(); g.moveTo(m + q * 130, 0); g.lineTo(m + q * 215, 250); g.lineTo(m + q * 150, 290); g.lineTo(m, 625); g.stroke(); } g.fillStyle = '#c8ccd8'; for (const y of [690, 820]) { g.beginPath(); g.arc(m, y, 13, 0, 7); g.fill(); } }
      if (k.pattern === 'chev') { g.lineWidth = 46; g.strokeStyle = s; for (let j = 0; j < 3; j++) { g.beginPath(); g.moveTo(o, 300 + j * 95); g.lineTo(o + w / 4, 470 + j * 95); g.lineTo(o + w / 2, 300 + j * 95); g.stroke(); } }
      g.restore(); g.globalAlpha = 1;
    }
    g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = hex(k.trim); g.strokeStyle = 'rgba(0,0,0,.35)';
    const cf = w / 4, cb = w * 3 / 4;             // front / back centre
    // front: crest, small number, chest word
    if (k.pattern !== 'suit') {g.save(); g.translate(cf + 150, 262);
 g.beginPath(); g.moveTo(-34, -38); g.lineTo(34, -38); g.lineTo(34, 8); g.quadraticCurveTo(30, 40, 0, 52); g.quadraticCurveTo(-30, 40, -34, 8); g.closePath(); g.fill(); g.fillStyle = hex(k.base); g.fillRect(-18, -20, 14, 14); g.fillRect(4, -20, 14, 14); g.fillRect(-7, 2, 14, 14); g.restore(); }
    if (k.pattern !== 'suit') { g.fillStyle = hex(k.trim); g.font = '800 74px sans-serif'; g.fillText(String(k.num), cf - 150, 268); g.font = '900 92px sans-serif'; g.fillText(k.word || 'PIXEL', cf, 440, 420); }
    // back: name + big number
    g.font = '800 84px sans-serif'; g.fillText(k.name || '', cb, 250, 520); g.font = '900 430px sans-serif'; g.lineWidth = 12; g.strokeText(String(k.num), cb, 520); g.fillText(String(k.num), cb, 520);
    g.fillRect(0, H - 34, w, 14);                 // hem line
    // sleeves (lower half): cuff at the end
    g.fillStyle = hex(k.base); g.fillRect(0, H, w, H); 
    g.fillStyle = hex(k.trim); g.fillRect(0, H + H * .415, w, H * .06);
  });
}
const eyeTex = c => canvasTex(256, 256, (g, w) => {
  g.fillStyle = '#a8a29b'; g.fillRect(0, 0, w, w); const m = w / 2; const G = g.createRadialGradient(m, m, 4, m, m, 40); G.addColorStop(0, '#050403'); G.addColorStop(.42, '#050403'); G.addColorStop(.46, c); G.addColorStop(.85, c); G.addColorStop(1, '#140d08');
  g.fillStyle = G; g.beginPath(); g.arc(m, m, 40, 0, 7); g.fill(); g.fillStyle = 'rgba(255,255,255,.8)'; g.beginPath(); g.arc(m + 13, m - 15, 7, 0, 7); g.fill();
});
const bootTex = (c, a) => canvasTex(256, 128, (g, w, h) => {
  g.fillStyle = hex(c); g.fillRect(0, 0, w, h); g.fillStyle = hex(a); g.fillRect(0, h * .84, w, h * .16);
  g.fillRect(w * .34, h * .52, 20, 20); g.fillRect(w * .34 + 24, h * .52 - 24, 20, 20); g.fillRect(w * .34 + 48, h * .52, 20, 20);   // pixel mark
});
// ---- hair: stacked shells over the scalp, cut out by a strand texture
const HL = [[-.06, 1.525], [-.03, 1.535], [0, 1.565], [.022, 1.575], [.036, 1.572], [.05, 1.615], [.066, 1.640], [.085, 1.652], [.105, 1.664]];
function hairline(z) { if (z <= HL[0][0]) return HL[0][1]; for (let i = 1; i < HL.length; i++) if (z < HL[i][0]) { const a = HL[i - 1], b = HL[i]; return a[1] + (b[1] - a[1]) * (z - a[0]) / (b[0] - a[0]); } return HL.at(-1)[1]; }
const strands = (curl, col) => once('st' + curl + (col || 0), () => {
  const n = 512, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d'), r = rng(21); g.fillStyle = '#000'; g.fillRect(0, 0, n, n);
  for (let i = 0; i < 9000; i++) { const v = (col ? 120 : 60) + r() * (col ? 135 : 195) | 0, x = r() * n, y = r() * n, q = curl ? 5 + r() * 5 : 2.2 + r() * 1.6; g.fillStyle = `rgb(${v},${v},${v})`; for (const dx of [-n, 0, n]) for (const dy of [-n, 0, n]) if (x + dx > -9 && x + dx < n + 9 && y + dy > -9 && y + dy < n + 9) { g.beginPath(); g.arc(x + dx, y + dy, q, 0, 7); g.fill(); } }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.NoColorSpace; return t;
});
//            top length, side length, sweep (x, y, z), curl
const STYLES = [
  { top: .020, side: .004, sweep: [.25, .2, .5], curl: 0 }, { top: .010, side: .003, sweep: [0, 0, 0], curl: 1 }, { top: .042, side: .007, sweep: [.15, .9, .35], curl: 0 },
  { top: .046, side: .040, sweep: [0, .1, 0], curl: 1 }, { top: .022, side: .015, sweep: [0, -.3, -1.1], curl: 0 }, { top: .034, side: .016, sweep: [.5, .15, .7], curl: 0 }, { top: .030, side: .003, sweep: [0, .3, 0], curl: 1 }, null,
  { top: .044, side: .012, sweep: [.9, .3, .9], curl: 0 }, { top: .062, side: .004, sweep: [.15, 1.3, .1], curl: 0 }];
function hairMesh(style, color, layers) {
  const S = STYLES[style]; if (!S) return null;
  const geo = once(`hair${style}_${layers}`, () => {
    const src = RIG.geo.scalp, p = src.attributes.position, n = src.attributes.normal, idx = src.index.array, len = new Float32Array(p.count), dir = [];
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i), d = (y - hairline(z)) / .02, ear = Math.abs(x) > .072 && y > 1.528 && y < 1.608 && z > -.014 && z < .036;
      const t = Math.min(1, Math.max(0, (y - 1.615) / .035)), tt = t * t * (3 - 2 * t);
      len[i] = ear || d < 0 ? -1 : (S.side + (S.top - S.side) * tt) * Math.min(1, .06 + d * .42);
      const v = new THREE.Vector3(n.getX(i) + S.sweep[0] * tt, n.getY(i) + S.sweep[1] * tt * (z > 0 ? 1 : .3), n.getZ(i) + S.sweep[2] * tt).normalize(); dir.push(v);
    }
    const P = [], N = [], U = [], C = [], I = [];
    for (let l = 0; l < layers; l++) {
      const f = (l + .6) / layers, o = l * p.count, thr = .10 + .80 * Math.pow(f, 1.3), sh = .45 + .75 * f;
      for (let i = 0; i < p.count; i++) {
        const L = Math.max(0, len[i]), x = p.getX(i), y = p.getY(i), z = p.getZ(i), v = dir[i], bend = f * f;
        const nx = n.getX(i), ny = n.getY(i), nz = n.getZ(i);
        P.push(x + (nx * (1 - bend) + v.x * bend) * L * f, y + (ny * (1 - bend) + v.y * bend) * L * f, z + (nz * (1 - bend) + v.z * bend) * L * f); N.push(nx * .6 + v.x * .4, ny * .6 + v.y * .4, nz * .6 + v.z * .4);
        const a = Math.acos(Math.min(1, Math.max(-1, (y - 1.585) / Math.hypot(x, y - 1.585, z - .03)))), b = Math.atan2(x, z - .03); U.push(a * Math.cos(b) * 1.5, a * Math.sin(b) * 1.5);
        C.push(sh, sh, sh, len[i] < 0 ? 0 : .5 / thr);
      }
      for (let k = 0; k < idx.length; k += 3) if (len[idx[k]] >= 0 && len[idx[k + 1]] >= 0 && len[idx[k + 2]] >= 0) I.push(idx[k] + o, idx[k + 1] + o, idx[k + 2] + o);
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 4)); g.setIndex(I);
    const h = RIG.bones.find(b => b.name === 'head').pos; g.translate(-h[0], -h[1], -h[2]); return g;
  });
  const m = new THREE.MeshStandardMaterial({ color, map: strands(S.curl, 1), alphaMap: strands(S.curl), alphaTest: .5, vertexColors: true, roughness: .95, envMapIntensity: .5, side: THREE.DoubleSide });
  const mesh = new THREE.Mesh(geo, m); mesh.castShadow = true; mesh.receiveShadow = true; return mesh;
}
// ------------------------------------------------------------------ player
// opt = {look 0-9, hair 0-7, kit, gk, boots:[c, a], layers, eye}
export function makePlayer(o) {
  const { B, list } = makeSkeleton(), root = new THREE.Group(); root.add(B.pelvis); root.updateMatrixWorld(true); const sk = new THREE.Skeleton(list), k = o.kit;
  const M = (p, normalScale) => new THREE.MeshStandardMaterial({ roughness: .8, ...p, ...(normalScale ? { normalMap: cache.folds, normalScale: new THREE.Vector2(normalScale, normalScale) } : {}) });
  const add = (g, m) => { const s = new THREE.SkinnedMesh(RIG.geo[g], m); s.castShadow = s.receiveShadow = true; s.frustumCulled = false; root.add(s); s.bind(sk); return s; };
  const skin = M({ map: cache['face' + o.look], roughness: .56 }); add('skin', skin);
  if (o.gk) add('gloves', M({ color: 0xf2f2f2, roughness: .6 })); else add('hands', skin);
  const shirt = add('shirt', M({ map: once("shirt" + JSON.stringify(k) + (o.tex || 2048), () => shirtTex(k, o.tex || 2048)), side: THREE.DoubleSide }, .55));
  add('collar', M({ color: k.trim })); add('shorts', M({ map: once('sh' + k.shorts + k.trim, () => canvasTex(256, 256, (g, w, h) => { g.fillStyle = hex(k.shorts); g.fillRect(0, 0, w, h); g.fillStyle = hex(k.shortsTrim ?? k.base); for (const u of [.25, .75]) g.fillRect(w * u - 7, 0, 14, h); })), side: THREE.DoubleSide }, .08));
  add('socks', M({ map: once('so' + k.socks + k.trim, () => canvasTex(16, 256, (g, w, h) => { g.fillStyle = hex(k.socks); g.fillRect(0, 0, w, h); g.fillStyle = hex(k.trim); g.fillRect(0, 26, w, 12); g.fillRect(0, 46, w, 12); })), roughness: .9 }));
  add('boots', M({ map: bootTex(...(o.boots || [0x15161a, 0xffffff])), roughness: .32 }));
  add('eyes', M({ map: once('eye' + (o.eye || '#4a2c16'), () => eyeTex(o.eye || '#4a2c16')), roughness: .12 }));
  const h = hairMesh(o.hair, HAIRC[o.look], o.layers || 10); if (h) B.head.add(h);
  if (o.band != null) { const b = new THREE.Mesh(new THREE.TorusGeometry(.085, .007, 8, 40), M({ color: o.band })); b.scale.set(.93, 1.12, 1.6); b.rotation.x = Math.PI / 2 + .1; b.position.set(0, 1.645 - RIG.bones.find(q => q.name === 'head').pos[1], .03); B.head.add(b); }
  if (o.big) B.head.scale.setScalar(o.big);
  root.scale.setScalar((o.height || 1.84) / 1.70); return { root, B, o };
}
