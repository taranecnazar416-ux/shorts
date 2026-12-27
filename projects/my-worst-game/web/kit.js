// Small helpers: noise, building models out of simple shapes with colours, text pictures.
import * as T from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
export const lerp = (a, b, u) => a + (b - a) * u, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), sm = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
export const back = u => { u = clamp(u); return 1 + 2.70158 * (u - 1) ** 3 + 1.70158 * (u - 1) ** 2; };
export function rng(s) { return () => ((s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296); }
const h3 = (x, y, z) => { let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(z, 2147483647 - 1234567); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
export function noise(x, y, z = 0) { const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), f = t => t * t * (3 - 2 * t), u = f(x - i), v = f(y - j), w = f(z - k); let s = 0; for (let a = 0; a < 2; a++) for (let b = 0; b < 2; b++) for (let c = 0; c < 2; c++) s += h3(i + a, j + b, k + c) * (a ? u : 1 - u) * (b ? v : 1 - v) * (c ? w : 1 - w); return s; }
export const fbm = (x, y, z = 0) => noise(x, y, z) * .55 + noise(x * 2.1, y * 2.1, z * 2.1) * .3 + noise(x * 4.3, y * 4.3, z * 4.3) * .15;
const M = new T.Matrix4(), E = new T.Euler(), q = new T.Quaternion(), col = new T.Color();
/** part(geometry, colour | (x,y,z,ny)=>colour, [x,y,z], [rx,ry,rz], [sx,sy,sz]) */
export function part(g, c, p = [0, 0, 0], r = [0, 0, 0], s = [1, 1, 1]) {
  g = g.index ? g : g; if (g.attributes.uv) g.deleteAttribute('uv'); M.compose(new T.Vector3(...p), q.setFromEuler(E.set(...r)), new T.Vector3(...s)); g.applyMatrix4(M); const P = g.attributes.position, N = g.attributes.normal, a = new Float32Array(P.count * 3);
  for (let i = 0; i < P.count; i++) { col.set(typeof c === 'function' ? c(P.getX(i), P.getY(i), P.getZ(i), N.getY(i)) : c); a.set([col.r, col.g, col.b], i * 3); } g.setAttribute('color', new T.BufferAttribute(a, 3)); return g.index ? g.toNonIndexed() : g;
}
export const sph = (r, c, p, s, r_, d = 18) => part(new T.SphereGeometry(r, d, Math.round(d * .7)), c, p, r_, s);
export const cyl = (a, b, h, c, p, r, s, n = 18) => part(new T.CylinderGeometry(a, b, h, n, 1), c, p, r, s);
export const box = (x, y, z, c, p, r) => part(new T.BoxGeometry(x, y, z), c, p, r);
export const cap = (r, h, c, p, r_, s) => part(new T.CapsuleGeometry(r, h, 6, 14), c, p, r_, s);
export const tor = (R, r, c, p, r_, a = 6.2832, s) => part(new T.TorusGeometry(R, r, 10, 36, a), c, p, r_, s);
/** lumpy ball: leaves, stones, clouds */
export function lump(r, c, p, k = .18, f = 2.2, seed = 0, s = [1, 1, 1], d = 3) { const g = new T.IcosahedronGeometry(1, d), P = g.attributes.position; for (let i = 0; i < P.count; i++) { const x = P.getX(i), y = P.getY(i), z = P.getZ(i), n = 1 + (noise(x * f + seed, y * f + 9, z * f) - .5) * 2 * k; P.setXYZ(i, x * n, y * n, z * n); } const m = mergeSmooth(g); return part(m, c, p, [0, 0, 0], [r * s[0], r * s[1], r * s[2]]); }
function mergeSmooth(g) { const P = g.attributes.position, map = new Map(), N = new Float32Array(P.count * 3), a = new T.Vector3(), b = new T.Vector3(), c = new T.Vector3(), key = i => `${P.getX(i).toFixed(3)},${P.getY(i).toFixed(3)},${P.getZ(i).toFixed(3)}`; for (let i = 0; i < P.count; i += 3) { a.fromBufferAttribute(P, i); b.fromBufferAttribute(P, i + 1); c.fromBufferAttribute(P, i + 2); const n = b.clone().sub(a).cross(c.clone().sub(a)); for (let j = 0; j < 3; j++) { const k = key(i + j); (map.get(k) || map.set(k, new T.Vector3()).get(k)).add(n); } } for (let i = 0; i < P.count; i++) { const n = map.get(key(i)).clone().normalize(); N.set([n.x, n.y, n.z], i * 3); } g.setAttribute('normal', new T.BufferAttribute(N, 3)); return g; }
export const join = l => mergeGeometries(l.map(g => g.index ? g.toNonIndexed() : g));
export function pic(w, h, fn) { const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); fn(x, w, h); const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4; return t; }
export function label(text, size = 1, fill = '#fff', edge = '#4a2208') { const t = pic(1024, 256, (x, w, h) => { let f = 170; x.font = f + 'px Titan'; const m = x.measureText(text).width; if (m > 960) { f *= 960 / m; x.font = f + 'px Titan'; } x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineJoin = 'round'; x.lineWidth = f * .2; x.strokeStyle = edge; x.strokeText(text, w / 2, h / 2 + 6); x.fillStyle = fill; x.fillText(text, w / 2, h / 2); }); const s = new T.Sprite(new T.SpriteMaterial({ map: t, transparent: true, depthTest: false, depthWrite: false, toneMapped: false })); s.scale.set(4 * size, size, 1); s.renderOrder = 20; return s; }
