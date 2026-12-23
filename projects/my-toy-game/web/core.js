// JUMBLE: toy-world renderer. window.setup({world}) once, then window.renderFrame(state) -> {img, scr}
import * as THREE from 'three';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
export { THREE, mergeGeometries };
const W = 1920, H = 1080, PI = Math.PI;
export const lerp = (a, b, u) => a + (b - a) * u, cl = (u, a = 0, b = 1) => Math.min(b, Math.max(a, u)), ss = u => { u = cl(u); return u * u * (3 - 2 * u); };
export const back = u => { u = cl(u); const c = 1.9; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2; };
export const rng = s => { s = (s * 2654435761) >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); };
const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true }); document.body.append(renderer.domElement); renderer.setSize(W, H);
renderer.toneMapping = THREE.NoToneMapping; renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
export const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(35, W / H, .1, 600);

// ---------------------------------------------------------------- materials + shapes
const mc = {}, gc = {};
export const mat = (col, o = {}) => { const k = col + JSON.stringify(o); return mc[k] ||= new THREE.MeshPhysicalMaterial({ color: col, roughness: .42, clearcoat: .35, clearcoatRoughness: .3, envMapIntensity: .8, ...o }); };
export const glow = (col, k = 1.6) => mc['g' + col + k] ||= new THREE.MeshBasicMaterial({ color: new THREE.Color(col).multiplyScalar(k) });
export const rboxG = (w, h, d, r = .06, s = 3) => gc[[w, h, d, r, s]] ||= new RoundedBoxGeometry(w, h, d, s, Math.min(r, w / 2 - .001, h / 2 - .001, d / 2 - .001));
export const mesh = (g, m, p = [0, 0, 0], r = [0, 0, 0], sc = 1) => { const o = new THREE.Mesh(g, m.isMaterial ? m : mat(m)); o.position.set(...p); o.rotation.set(...r); Array.isArray(sc) ? o.scale.set(...sc) : o.scale.setScalar(sc); o.castShadow = o.receiveShadow = true; return o; };
export const box = (w, h, d, m, p, r, rad = .06) => mesh(rboxG(w, h, d, rad), m, p, r);
export const cyl = (r0, r1, h, m, p, r, n = 28) => mesh(gc['c' + [r0, r1, h, n]] ||= new THREE.CylinderGeometry(r0, r1, h, n), m, p, r);
export const ball = (r, m, p, sc = 1) => mesh(gc['s' + r] ||= new THREE.SphereGeometry(r, 28, 20), m, p, [0, 0, 0], sc);
export const tor = (R, r, m, p, rot, arc = PI * 2) => mesh(gc['t' + [R, r, arc]] ||= new THREE.TorusGeometry(R, r, 14, 48, arc), m, p, rot);
export const grp = (...c) => { const g = new THREE.Group(); if (c.length) g.add(...c); return g; };
export const at = (o, x, y, z, ry = 0, s) => { o.position.set(x, y, z); o.rotation.y = ry; if (s != null) o.scale.setScalar(s); return o; };
export function canvasTex(w, h, fn, srgb = true) { const c = document.createElement('canvas'); c.width = w; c.height = h; fn(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
export function sign(text, w, h, bg = '#2b2550', fg = '#fff', o = {}) {      // rounded toy sign with text
  const t = canvasTex(1024, Math.round(1024 * h / w), (g, W, H) => { g.fillStyle = bg; g.fillRect(0, 0, W, H); g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle'; const L = String(text).split('\n'); let s = H / L.length * .74; g.font = `${s}px Lilita`; const m = Math.max(...L.map(l => g.measureText(l).width)); if (m > W * .88) { s *= W * .88 / m; g.font = `${s}px Lilita`; } L.forEach((l, i) => g.fillText(l, W / 2, H / 2 + (i - (L.length - 1) / 2) * s * 1.12 + s * .04)); });
  const f = mesh(new THREE.PlaneGeometry(w * .94, h * .9), new THREE.MeshStandardMaterial({ map: t, roughness: .5, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: o.em ?? .25 }), [0, 0, .081]); f.castShadow = false; return grp(box(w, h, .16, o.frame ?? 0xffffff, [0, 0, 0], [0, 0, 0], .07), f);
}
// many copies of one shape: list of [x,y,z, sx,sy,sz, ry, color]
export function inst(g, m, L, cast = true) { const I = new THREE.InstancedMesh(g, m.isMaterial ? m : mat(m), L.length), M4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), c = new THREE.Color(); L.forEach((a, i) => { q.setFromEuler(e.set(a[8] || 0, a[6] || 0, a[9] || 0)); I.setMatrixAt(i, M4.compose(new THREE.Vector3(a[0], a[1], a[2]), q, new THREE.Vector3(a[3] ?? 1, a[4] ?? 1, a[5] ?? 1))); if (a[7] != null) I.setColorAt(i, c.set(a[7])); }); I.castShadow = cast; I.receiveShadow = true; I.frustumCulled = false; return I; }

// ---------------------------------------------------------------- avatars
const FACES = {};
function face(kind) {
  return FACES[kind] ||= canvasTex(512, 512, (g, W) => {
    g.clearRect(0, 0, W, W); const k = '#241a33'; g.fillStyle = g.strokeStyle = k; g.lineCap = g.lineJoin = 'round';
    const eye = (x, y = 215, w = 34, h = 52) => { g.fillStyle = k; g.beginPath(); g.ellipse(x, y, w, h, 0, 0, 7); g.fill(); g.fillStyle = '#fff'; g.beginPath(); g.arc(x + 11, y - 18, 13, 0, 7); g.fill(); g.beginPath(); g.arc(x - 10, y + 16, 7, 0, 7); g.fill(); g.fillStyle = k; };
    const arc = (x, y, r, a, b, w = 17) => { g.lineWidth = w; g.beginPath(); g.arc(x, y, r, a, b); g.stroke(); }, line = (P, w = 17) => { g.lineWidth = w; g.beginPath(); P.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); g.stroke(); };
    const cheeks = () => { g.fillStyle = 'rgba(255,90,110,.38)'; for (const x of [92, 420]) { g.beginPath(); g.ellipse(x, 305, 40, 26, 0, 0, 7); g.fill(); } g.fillStyle = k; };
    const open = (y = 300, w = 78, h = 78) => { g.fillStyle = '#5c1530'; g.beginPath(); g.moveTo(256 - w, y); g.quadraticCurveTo(256, y - 12, 256 + w, y); g.bezierCurveTo(256 + w, y + h * 1.25, 256 - w, y + h * 1.25, 256 - w, y); g.fill(); g.save(); g.clip(); g.fillStyle = '#ff6b7f'; g.beginPath(); g.ellipse(256, y + h, w * .7, h * .42, 0, 0, 7); g.fill(); g.fillStyle = '#fff'; g.fillRect(256 - w, y - 14, 2 * w, 26); g.restore(); g.fillStyle = k; };
    if (kind === 'smile') { cheeks(); eye(160); eye(352); arc(256, 285, 62, .35, PI - .35); }
    if (kind === 'happy') { cheeks(); eye(160); eye(352); open(); }
    if (kind === 'joy') { cheeks(); arc(160, 232, 42, PI + .25, -.25, 20); arc(352, 232, 42, PI + .25, -.25, 20); open(295, 90, 92); }
    if (kind === 'shock') { for (const x of [150, 362]) { g.fillStyle = '#fff'; g.beginPath(); g.ellipse(x, 210, 58, 68, 0, 0, 7); g.fill(); g.lineWidth = 12; g.stroke(); g.fillStyle = k; g.beginPath(); g.arc(x, 214, 18, 0, 7); g.fill(); } g.fillStyle = '#5c1530'; g.beginPath(); g.ellipse(256, 360, 46, 62, 0, 0, 7); g.fill(); }
    if (kind === 'angry') { eye(160, 232); eye(352, 232); line([[96, 140], [205, 178]], 22); line([[416, 140], [307, 178]], 22); arc(256, 392, 58, PI + .45, -.45); }
    if (kind === 'sad') { eye(160, 232); eye(352, 232); line([[100, 172], [195, 138]], 18); line([[412, 172], [317, 138]], 18); arc(256, 395, 56, PI + .4, -.4); g.fillStyle = '#7fd4ff'; g.beginPath(); g.ellipse(120, 330, 17, 28, 0, 0, 7); g.fill(); }
    if (kind === 'dead') { for (const x of [160, 352]) { line([[x - 34, 180], [x + 34, 250]], 20); line([[x + 34, 180], [x - 34, 250]], 20); } line([[196, 345], [226, 325], [256, 345], [286, 325], [316, 345]]); }
    if (kind === 'flat') { eye(160); eye(352); line([[200, 335], [312, 335]]); }
    if (kind === 'big') { cheeks(); eye(150, 170, 34, 46); eye(362, 170, 34, 46); g.lineWidth = 14; g.fillStyle = '#fff'; g.beginPath(); g.moveTo(34, 248); g.quadraticCurveTo(256, 300, 478, 248); g.bezierCurveTo(470, 520, 42, 520, 34, 248); g.fill(); g.stroke(); g.lineWidth = 7; for (let x = 80; x < 480; x += 50) line([[x, 262], [x + (x - 256) * -.08, 440]], 7); line([[52, 348], [460, 348]], 7); }
    if (kind === 'one') { g.fillStyle = '#fff'; g.beginPath(); g.ellipse(272, 236, 92, 100, 0, 0, 7); g.fill(); g.lineWidth = 14; g.stroke(); g.fillStyle = k; g.beginPath(); g.arc(258, 250, 40, 0, 7); g.fill(); g.fillStyle = '#fff'; g.beginPath(); g.arc(272, 232, 12, 0, 7); g.fill(); line([[212, 410], [300, 400]], 15); }
    if (kind === 'eyes') { eye(160); eye(352); }
    if (kind === 'blank') { }
  });
}
for (const k of ['smile', 'happy', 'joy', 'shock', 'angry', 'sad', 'dead', 'flat', 'big', 'one', 'eyes', 'blank']) face(k);
const SKINS = [0xffc49a, 0xa86b45, 0xf3b27c, 0x9fd8ff, 0xb7f08a, 0xffa3c7, 0xc9a4ff, 0x96603e], TOPS = [0xff4f6d, 0x2fb5ff, 0xffb319, 0x37c871, 0x9a5cff, 0xff7a2f, 0x20c9c0, 0xf05cc8], PANTS = [0x2d3561, 0x3b3f4a, 0x7a4a2a, 0x1f6f78, 0x5b2a86, 0x444b9b];
export const GARY = { skin: 0xffb380, top: 0x7a4dff, pants: 0x263064, shoes: 0xffffff, hair: 'tuft', hairc: 0xff7a1a };
export function randomLook(i) { const r = rng(i * 77 + 5), p = a => a[Math.floor(r() * a.length)]; return { skin: p(SKINS), top: p(TOPS), pants: p(PANTS), shoes: p([0xffffff, 0x222233, 0xff5a5a]), hair: p(['tuft', 'bowl', 'spike', 'pony', 'none', 'bowl']), hairc: p([0x3a2417, 0xffd257, 0x1c1c26, 0xff5fa2, 0x4fd1ff, 0xa8562a]), hat: p([null, null, 'cap', 'phones', 'top', 'prop', 'crown', 'horns']) }; }
export const HATS = {
  crown: () => { const g = grp(cyl(.27, .25, .13, mat(0xffc928, { metalness: .75, roughness: .22 }), [0, .06, 0])); for (let i = 0; i < 6; i++) { const a = i / 6 * 2 * PI; g.add(mesh(gc.cone ||= new THREE.ConeGeometry(.075, .17, 4), mat(0xffc928, { metalness: .75, roughness: .22 }), [Math.sin(a) * .22, .19, Math.cos(a) * .22]), ball(.032, mat([0xff3b5c, 0x35c8ff, 0x3fe07a][i % 3], { emissive: 0x222222 }), [Math.sin(a) * .265, .06, Math.cos(a) * .265])); } return g; },
  shades: () => { const m = mat(0x14141c, { roughness: .08, clearcoat: 1 }); return grp(box(.27, .17, .06, m, [-.155, -.29, .325], [0, 0, 0], .05), box(.27, .17, .06, m, [.155, -.29, .325], [0, 0, 0], .05), box(.12, .045, .05, m, [0, -.25, .33]), box(.03, .05, .34, m, [-.345, -.26, .17]), box(.03, .05, .34, m, [.345, -.26, .17])); },
  cap: c => grp(mesh(gc.dome ||= new THREE.SphereGeometry(.345, 28, 14, 0, 7, 0, PI / 2), mat(c ?? 0xff4f6d), [0, -.05, 0], [0, 0, 0], [1, .8, 1]), box(.42, .05, .3, mat(c ?? 0xff4f6d), [0, -.03, .4], [.12, 0, 0], .02)),
  phones: () => grp(tor(.36, .035, 0x2b2b3a, [0, -.14, 0], [0, 0, 0], PI), cyl(.12, .12, .1, 0x35c8ff, [-.36, -.24, 0], [0, 0, PI / 2]), cyl(.12, .12, .1, 0x35c8ff, [.36, -.24, 0], [0, 0, PI / 2])),
  top: () => grp(cyl(.42, .42, .04, 0x20202c, [0, 0, 0]), cyl(.26, .25, .36, 0x20202c, [0, .19, 0]), cyl(.265, .26, .08, 0xff4f6d, [0, .06, 0])),
  prop: () => { const g = grp(HATS.cap(0x35c8ff)), p = grp(box(.5, .02, .08, 0xffc928, [0, 0, 0], [.2, 0, 0], .01)); p.name = 'spin'; p.position.y = .27; g.add(cyl(.02, .02, .08, 0xffffff, [0, .24, 0]), p); return g; },
  horns: () => grp(mesh(gc.cone2 ||= new THREE.ConeGeometry(.07, .24, 16), 0xff3b5c, [-.2, .06, 0], [0, 0, .35]), mesh(gc.cone2, 0xff3b5c, [.2, .06, 0], [0, 0, -.35])),
  party: () => grp(mesh(gc.cone3 ||= new THREE.ConeGeometry(.2, .5, 24), 0xff5fa2, [0, .22, 0]), ball(.07, 0xffe14d, [0, .5, 0]), tor(.16, .02, 0x35c8ff, [0, .1, 0], [PI / 2, 0, 0]), tor(.1, .02, 0xffe14d, [0, .25, 0], [PI / 2, 0, 0])),
};
const HAIR = {
  tuft: m => grp(box(.7, .16, .66, m, [0, -.02, -.02], [0, 0, 0], .08), box(.16, .3, .16, m, [.03, .13, .1], [.5, 0, -.3], .07), box(.14, .24, .14, m, [-.12, .1, .06], [.5, 0, .4], .06), box(.72, .24, .2, m, [0, -.18, -.26], [0, 0, 0], .08)),
  bowl: m => grp(box(.74, .2, .7, m, [0, -.03, 0], [0, 0, 0], .1), box(.74, .32, .24, m, [0, -.2, -.24], [0, 0, 0], .1), box(.12, .3, .5, m, [-.33, -.18, -.06], [0, 0, 0], .05), box(.12, .3, .5, m, [.33, -.18, -.06], [0, 0, 0], .05)),
  spike: m => { const g = grp(box(.7, .12, .66, m, [0, -.01, -.02], [0, 0, 0], .06)); for (let i = 0; i < 7; i++) g.add(mesh(gc.sp ||= new THREE.ConeGeometry(.12, .3, 5), m, [-.24 + (i % 4) * .16, .12, -.18 + Math.floor(i / 4) * .28], [.25, i, 0])); return g; },
  pony: m => grp(HAIR.bowl(m), box(.2, .5, .2, m, [0, -.2, -.45], [.35, 0, 0], .1), ball(.07, 0xffffff, [0, 0, -.38])), none: () => grp(),
};
export function makeAvatar(L) {
  const J = { root: new THREE.Group(), body: new THREE.Group(), head: new THREE.Group() }, sk = mat(L.skin), top = mat(L.top), pa = mat(L.pants), sh = mat(L.shoes ?? 0xffffff); J.look = L; J.root.add(J.body);
  J.hip = grp(box(.5, .16, .34, pa, [0, .02, 0], [0, 0, 0], .07)); J.body.add(J.hip); J.torso = grp(box(.58, .54, .38, top, [0, .3, 0], [0, 0, 0], .11)); J.body.add(J.torso);
  if (!L.plain) J.torso.add(box(.2, .2, .03, mat(0xffffff), [0, .33, .185], [0, 0, 0], .06), box(.1, .1, .03, top, [0, .33, .2], [0, 0, PI / 4], .02));
  for (const s of [-1, 1]) { const n = s < 0 ? 'R' : 'L', a = new THREE.Group(); a.position.set(s * .37, .47, 0); a.add(box(.17, .3, .2, top, [0, -.12, 0], [0, 0, 0], .07), box(.15, .2, .17, sk, [0, -.32, 0], [0, 0, 0], .065), box(.2, .17, .2, sk, [0, -.45, .01], [0, 0, 0], .08)); J['arm' + n] = a; J.torso.add(a); const l = new THREE.Group(); l.position.set(s * .135, 0, 0); l.add(box(.22, .32, .27, pa, [0, -.13, 0], [0, 0, 0], .07), box(.24, .15, .36, sh, [0, -.335, .04], [0, 0, 0], .065)); J['leg' + n] = l; J.body.add(l); }
  J.head.position.y = .57; J.torso.add(J.head); const hm = J.skull = box(.68, .6, .62, sk, [0, .31, 0], [0, 0, 0], .15); J.head.add(hm);
  J.face = new THREE.Mesh(gc.fp ||= new THREE.PlaneGeometry(.56, .56), new THREE.MeshStandardMaterial({ map: face('smile'), transparent: true, roughness: .4, polygonOffset: true, polygonOffsetFactor: -2 })); J.face.position.set(0, .29, .3125); J.head.add(J.face);
  J.hairG = (HAIR[L.hair] || HAIR.none)(mat(L.hairc ?? 0x333333)); J.hairG.position.y = .6; J.head.add(J.hairG); J.items = {}; const add = (k, g, par = J.head, y = .62) => { g.position.y += y; par.add(g); J.items[k] = g; g.visible = false; };
  for (const k of L.wear || Object.keys(HATS).filter(k => k === L.hat)) if (HATS[k]) add(k, HATS[k]());
  if ((L.wear || []).includes('wings')) { const g = new THREE.Group(), w = mat(0xe0344f), b = mat(0x7a1830); for (const s of [-1, 1]) { const q = new THREE.Group(), S = new THREE.Shape(); S.moveTo(0, 0); S.lineTo(.35, .55); S.lineTo(1.15, .7); S.quadraticCurveTo(.95, .4, 1.0, .05); S.quadraticCurveTo(.75, .2, .62, -.12); S.quadraticCurveTo(.45, .08, .28, -.25); S.quadraticCurveTo(.15, -.1, 0, 0); const m = mesh(new THREE.ExtrudeGeometry(S, { depth: .03, bevelSize: .02, bevelThickness: .02, bevelSegments: 2, curveSegments: 10 }), w); q.add(m, box(.06, .68, .07, b, [.17, .28, .02], [0, 0, -.56], .03), box(.06, .86, .07, b, [.74, .63, .02], [0, 0, -1.39], .03)); q.scale.x = s; q.position.set(s * .1, .35, -.2); q.name = 'wing' + s; g.add(q); } add('wings', g, J.torso, 0); }
  if (L.banana || (L.wear || []).includes('banana')) {
    const y = mat(0xffd91a, { roughness: .5 }), pts = []; for (let i = 0; i <= 14; i++) { const u = i / 14; pts.push(new THREE.Vector2(.5 * Math.pow(Math.sin(PI * (.1 + .82 * u)), .55), u * 1.95 - .22)); } const g0 = new THREE.LatheGeometry(pts, 5), P = g0.attributes.position; for (let i = 0; i < P.count; i++) { const h = (P.getY(i) + .2) / 1.9; P.setZ(i, P.getZ(i) * .92 - Math.pow(h, 2) * .34 + .06); } g0.computeVertexNormals();
    const g = grp(mesh(g0, y), cyl(.055, .09, .26, 0x6b4a1c, [0, 1.8, -.34], [-.45, 0, 0]), cyl(.1, .06, .1, 0x6b4a1c, [0, -.25, .05])), fc = mesh(new THREE.SphereGeometry(.31, 24, 18), sk, [0, .86, .2], [0, 0, 0], [1, .98, .72]), fr = tor(.31, .035, 0xe8b400, [0, .86, .24], [-.1, 0, 0]); J.bface = new THREE.Mesh(gc.fp2 ||= (() => { const g = new THREE.SphereGeometry(.318, 20, 16, PI * .5 - .95, 1.9, PI * .5 - .92, 1.84); const p = g.attributes.position, u = g.attributes.uv; return g; })(), J.face.material); J.bface.position.set(0, .86, .2); J.bface.scale.set(1, .98, .74); g.add(fc, fr, J.bface); add('banana', g, J.torso, 0);
  }
  J.wear = list => { for (const k in J.items) J.items[k].visible = list.includes(k); const b = list.includes('banana'), hat = list.some(k => ['cap', 'top', 'prop', 'crown'].includes(k)); J.skull.visible = J.face.visible = !b; J.hairG.visible = !b && !list.includes('cap') && !list.includes('prop') && !list.includes('top'); if (list.includes('crown')) J.items.crown.position.y = .7; };
  J.wear(L.banana ? ['banana'] : L.hat ? [L.hat] : []); J.setFace = k => { if (J.face.material.map !== face(k)) { J.face.material.map = face(k); } }; J.root.traverse(o => { if (o.isMesh && o !== J.face && o !== J.bface) o.castShadow = true; }); return J;
}
// poses: a small set of procedural animations; p = phase in seconds
export function pose(J, act, p = 0, o = {}) {
  const S = Math.sin, C = Math.cos, set = (g, x = 0, y = 0, z = 0) => g.rotation.set(x, y, z); let by = .42, bx = 0, bz = 0, bry = 0, tx = 0, tz = 0, hx = 0, hy = 0, hz = 0, sq = 1;
  let aL = [0, 0, .12], aR = [0, 0, -.12], lL = [0, 0, 0], lR = [0, 0, 0];
  const br = S(p * 2.4) * .012;
  if (act === 'idle') { aL = [S(p * 1.7) * .06, 0, .12 + br * 3]; aR = [-S(p * 1.7) * .06, 0, -.12 - br * 3]; hy = S(p * .7) * .22; hz = S(p * .9) * .04; sq = 1 + br; }
  if (act === 'run') { const w = p * 11; lL = [S(w) * 1.05, 0, 0]; lR = [-S(w) * 1.05, 0, 0]; aL = [-S(w) * 1.15, 0, .16]; aR = [S(w) * 1.15, 0, -.16]; by += Math.abs(C(w)) * .11; bx = .16; bry = S(w) * .1; hx = -.08; tz = S(w) * .05; }
  if (act === 'walk') { const w = p * 7; lL = [S(w) * .6, 0, 0]; lR = [-S(w) * .6, 0, 0]; aL = [-S(w) * .55, 0, .12]; aR = [S(w) * .55, 0, -.12]; by += Math.abs(C(w)) * .045; tz = S(w) * .04; hz = -S(w) * .03; }
  if (act === 'jump') { const u = o.u ?? .5; lL = [-.75, 0, 0]; lR = [.55, 0, 0]; aL = [-2.5 + u * .5, 0, .25]; aR = [-1.7 - u * .5, 0, -.25]; bx = lerp(-.12, .2, u); }
  if (act === 'fall') { const w = p * 17; aL = [-2.7 + S(w) * .5, 0, .6]; aR = [-2.7 - S(w) * .5, 0, -.6]; lL = [S(w) * .8, 0, .15]; lR = [-S(w) * .8, 0, -.15]; bx = .15; }
  if (act === 'cheer') { const j = Math.abs(S(p * 6.5)); by += j * .34; aL = [0, 0, 2.6 + S(p * 13) * .22]; aR = [0, 0, -2.6 - S(p * 13) * .22]; lL = [-.2 * j, 0, .16 * j]; lR = [-.2 * j, 0, -.16 * j]; hx = -.15; sq = 1 - .06 * (1 - j); }
  if (act === 'wave') { aR = [0, 0, -2.6 + S(p * 9) * .38]; aL = [0, 0, .15]; hz = .1 + S(p * 4.5) * .05; tz = -.05; sq = 1 + br; }
  if (act === 'dance') { const w = p * 6.6, k = Math.floor(p * 1.05) % 2; by += Math.abs(S(w)) * .1; bz = S(w) * .06; bry = S(w / 2) * .5; aL = k ? [-1.5 + S(w) * .5, 0, .3] : [0, 0, 1.4 + S(w) * .9]; aR = k ? [-1.5 - S(w) * .5, 0, -.3] : [0, 0, -1.4 + S(w) * .9]; lL = [S(w) * .32, 0, .1]; lR = [-S(w) * .32, 0, -.1]; hz = -S(w) * .14; }
  if (act === 'floss') { const w = p * 7.5, x = S(w); aL = [x * .35, 0, .5 + x * .6]; aR = [-x * .35, 0, -.5 + x * .6]; bz = -x * .1; bry = x * .28; by -= Math.abs(C(w)) * .03; hz = x * .1; lL = [0, 0, .05 + x * .1]; lR = [0, 0, -.05 + x * .1]; }
  if (act === 'spinjoy') { by += Math.abs(S(p * 7)) * .2; bry = p * 9; aL = [0, 0, 1.55]; aR = [0, 0, -1.55]; }
  if (act === 'sit') { by = .3; lL = [-1.45, 0, .1]; lR = [-1.45, 0, -.1]; aL = [-1.05 + (o.steer || 0) * .5, 0, 0]; aR = [-1.05 - (o.steer || 0) * .5, 0, 0]; bz = -(o.steer || 0) * .16; hz = (o.steer || 0) * .1; }
  if (act === 'think') { aR = [-2.15, 0, .5]; aL = [-.6, 0, -.35]; hz = .12; hx = .05 + S(p * 2) * .03; }
  if (act === 'press') { const u = ss(o.u ?? 1); aR = [-1.6 * u, 0, -.02]; bx = .2 * u; aL = [.35 * u, 0, .2]; }
  if (act === 'climb') { const w = p * 9; aL = [-2.6 + S(w) * .45, 0, .1]; aR = [-2.6 - S(w) * .45, 0, -.1]; lL = [-.5 - S(w) * .5, 0, 0]; lR = [-.5 + S(w) * .5, 0, 0]; by += S(w * 2) * .03; }
  if (act === 'tpose') { aL = [0, 0, PI / 2]; aR = [0, 0, -PI / 2]; }
  if (act === 'hips') { aL = [.5, 0, 1.0]; aR = [.5, 0, -1.0]; J.armL.rotation.order = J.armR.rotation.order = 'XYZ'; hx = -.1; sq = 1 + br; }
  if (act === 'flex') { aL = [0, 0, 2.0]; aR = [0, 0, -2.0]; hx = -.12; sq = 1 + br * 2; by += Math.max(0, S(p * 5)) * .03; }
  if (act === 'splat') { by = .16; bx = PI / 2; aL = [0, 0, 1.6]; aR = [0, 0, -1.6]; lL = [0, 0, .5]; lR = [0, 0, -.5]; }
  if (act === 'cry') { aL = [-2.3, 0, -.45]; aR = [-2.3, 0, .45]; hx = .25 + S(p * 11) * .04; bx = .08; }
  if (act === 'statue') { aL = [0, 0, .7]; aR = [-.3, 0, -2.75]; hx = -.08; lL = [0, 0, .08]; lR = [0, 0, -.08]; }
  if (act === 'pushed') { bx = -.9; by = .55; aL = [-1.4, 0, .7]; aR = [-1.4, 0, -.7]; lL = [-1, 0, .1]; lR = [-.7, 0, -.1]; }
  J.body.position.set(0, by, 0); J.body.rotation.set(bx, bry, bz); J.body.scale.set(1 / Math.sqrt(sq), sq, 1 / Math.sqrt(sq)); set(J.torso, tx, 0, tz); set(J.head, hx + (o.hx || 0), hy + (o.hy || 0), hz); set(J.armL, ...aL); set(J.armR, ...aR); set(J.legL, ...lL); set(J.legR, ...lR);
  const pr = J.items.prop; if (pr) pr.getObjectByName('spin').rotation.y = p * 14; const wg = J.items.wings; if (wg) for (const s of [-1, 1]) wg.getObjectByName('wing' + s).rotation.y = s * (.25 + S(p * 6) * .32);
  if (o.face) J.setFace(o.face);
}
export const put = (J, x, y, z, ry = 0, s = 1) => { J.root.visible = true; J.root.position.set(x, y, z); J.root.rotation.set(0, ry, 0); J.root.scale.setScalar(s); return J; };

// ---------------------------------------------------------------- scenery
export function cloud(seed, s = 1) { const r = rng(seed), G = []; for (let i = 0; i < 7; i++) { const g = new THREE.IcosahedronGeometry(1, 3), k = (i === 0 ? 1.5 : .7 + r() * .6); g.scale(k * 1.15, k * .8, k); g.translate((r() - .5) * 4.4, (r() - .3) * .7, (r() - .5) * 1.6); G.push(g); } const m = mesh(mergeGeometries(G), mc.cloud ||= new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, emissive: 0xcfe2ff, emissiveIntensity: .28 })); m.scale.setScalar(s); m.castShadow = false; m.receiveShadow = false; return m; }
export function clouds(n, R0, R1, y0, y1, seed = 1) { const g = new THREE.Group(), r = rng(seed); for (let i = 0; i < n; i++) { const a = r() * 7, R = lerp(R0, R1, r()), c = cloud(seed * 31 + i, 1 + r() * 1.6); c.position.set(Math.cos(a) * R, lerp(y0, y1, r()), Math.sin(a) * R); c.rotation.y = r() * 7; g.add(c); } return g; }
export function tree(seed = 1, s = 1) { const r = rng(seed), t = 0x9a6238, c = [0x4fce5d, 0x35b866, 0x78dc4f, 0xff9ec4][seed % 4]; const g = grp(box(.32, 1.3, .32, t, [0, .6, 0], [0, 0, 0], .1), box(1.7, 1.0, 1.7, c, [0, 1.6, 0], [0, r(), 0], .34), box(1.2, .85, 1.2, c, [.05, 2.35, 0], [0, r() * 2, 0], .3), box(.62, .5, .62, c, [0, 2.95, 0], [0, r() * 2, 0], .2)); g.scale.setScalar(s); return g; }
export function island(R, col = 0x67d35a, o = {}) {       // rounded chunky island: grass cap, dirt, rock cone
  const n = o.n || 40, r = rng(o.seed || 3), prof = [[0, 0], [R * .97, 0], [R, -.12], [R, -.55], [R * .97, -.7]], prof2 = [[R * .95, -.6], [R * .93, -1.5], [R * .78, -R * .22 - 1.2], [R * .5, -R * .42 - 1.4], [R * .22, -R * .62 - 1.5], [0, -R * .75 - 1.5]];
  const L = (p, m, j) => { const g = new THREE.LatheGeometry(p.map(q => new THREE.Vector2(...q)).reverse(), n), P = g.attributes.position; if (j) for (let i = 0; i < P.count; i++) { const a = Math.atan2(P.getZ(i), P.getX(i)), k = 1 + j * Math.sin(a * 5 + P.getY(i)) + j * .7 * Math.sin(a * 9 + 2 + P.getY(i) * 2); P.setX(i, P.getX(i) * k); P.setZ(i, P.getZ(i) * k); } g.computeVertexNormals(); return mesh(g, m); };
  return grp(L(prof, mat(col, { roughness: .8, clearcoat: 0 })), L(prof2, new THREE.MeshStandardMaterial({ color: o.rock ?? 0xb57b4e, roughness: .9, flatShading: true }), .05));
}
const flowVS = 'varying vec3 p; varying vec2 u; #include <fog_pars_vertex>\nvoid main(){ u = uv; vec4 w = modelMatrix*vec4(position,1.0); p = w.xyz; vec4 mvPosition = viewMatrix*w; gl_Position = projectionMatrix*mvPosition; }';
const NO = 'float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); } float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); } float fb(vec2 p){ return n(p)*.55+n(p*2.1+3.1)*.3+n(p*4.3+7.7)*.15; }';
export const TIME = { value: 0 };
export const lavaMat = () => mc.lava ||= new THREE.ShaderMaterial({ uniforms: { t: TIME }, vertexShader: flowVS.replace('#include <fog_pars_vertex>\n', ''), fragmentShader: `uniform float t; varying vec3 p; ${NO} void main(){ vec2 q = p.xz*.32; float a = fb(q + vec2(t*.16, t*.09) + fb(q*1.7 - t*.12)*1.3); float v = smoothstep(.36,.62,a); vec3 c = mix(vec3(1.7,.42,.03), vec3(.62,.03,.03), v); c = mix(c, vec3(2.5,1.35,.18), smoothstep(.33,.2,a)); gl_FragColor = vec4(c, 1.0); }` });
export const waterMat = (a = .9) => mc['w' + a] ||= new THREE.ShaderMaterial({ transparent: true, uniforms: { t: TIME }, vertexShader: flowVS.replace('#include <fog_pars_vertex>\n', ''), fragmentShader: `uniform float t; varying vec3 p; ${NO} void main(){ vec2 q = p.xz*.55; float a = fb(q + vec2(t*.22, t*.13)), b = fb(q*1.4 - vec2(t*.18, -t*.1)); float f = smoothstep(.06,.0,abs(a-b)); vec3 c = mix(vec3(.02,.36,.72), vec3(.05,.62,.85), a); c = mix(c, vec3(.75,.97,1.0), f*.55); gl_FragColor = vec4(c, ${a.toFixed(2)}); }` });
export function coin(s = 1) { const m = mat(0xffc928, { metalness: .6, roughness: .25, emissive: 0xa86c00 }); const g = grp(cyl(.32, .32, .09, m, [0, 0, 0], [PI / 2, 0, 0]), box(.1, .3, .12, mat(0xfff0a0, { emissive: 0x554400 }), [0, 0, 0], [0, 0, 0], .03)); g.scale.setScalar(s); return g; }
// one shared pool of cube particles, filled every frame with C.puff / C.confetti
const PN = 2600, pool = new THREE.InstancedMesh(rboxG(1, 1, 1, .18, 1), new THREE.MeshStandardMaterial({ roughness: .6 }), PN), M4 = new THREE.Matrix4(), QQ = new THREE.Quaternion(), EU = new THREE.Euler(), CO = new THREE.Color(), V3 = new THREE.Vector3(), V4 = new THREE.Vector3(); let pn = 0; pool.frustumCulled = false; pool.setColorAt(0, CO.set(0xffffff)); scene.add(pool);
export const part = (x, y, z, s, col, rx = 0, ry = 0, sx = 1, sy = 1, sz = 1) => { if (pn >= PN || (x - camera.position.x) ** 2 + (y - camera.position.y) ** 2 + (z - camera.position.z) ** 2 < 5 + s * s * 9) return; pool.setMatrixAt(pn, M4.compose(V3.set(x, y, z), QQ.setFromEuler(EU.set(rx, ry, rx * .7)), V4.set(s * sx, s * sy, s * sz))); pool.setColorAt(pn++, CO.set(col)); };
export function burst(x, y, z, age, n = 24, o = {}) { if (age < 0 || age > (o.life || 1)) return; const r = rng(o.seed || 9), L = o.life || 1; for (let i = 0; i < n; i++) { const a = r() * 6.283, e = r() * (o.up ?? 1), v = (o.v || 4) * (.4 + r() * .8), s = (o.s || .16) * (.5 + r()) * (1 - ss(age / L)), c = (o.cols || [0xffffff])[Math.floor(r() * (o.cols || [0]).length)]; part(x + Math.cos(a) * v * age * (1 - .3 * age) * (1 - e * .4), y + (e * v * 1.3 * age - (o.g ?? 6) * age * age * .5), z + Math.sin(a) * v * age * (1 - .3 * age) * (1 - e * .4), s, c, age * 5 + i, i); } }
export const PARTY = [0xff4f6d, 0xffc928, 0x35c8ff, 0x3fe07a, 0xb06bff, 0xff8a3d];
export function confetti(cx, cy, cz, t, n = 500, R = 7, Ht = 7) { if (t < 0) return; const r = rng(17); for (let i = 0; i < n; i++) { const a = r() * 6.283, q = Math.sqrt(r()) * R, f = 1.1 + r() * 1.2, h = r() * Ht, ph = r() * 6; let y = Ht + h - t * f - (t < 1 ? 0 : 0); y = ((y % Ht) + Ht) % Ht; if (Ht + h - t * f * 2.2 > Ht) continue; part(cx + Math.cos(a) * q + Math.sin(t * 2 + ph) * .3, cy + y, cz + Math.sin(a) * q, .11, PARTY[i % 6], t * 4 + ph, ph + t * 3, 1, .18, .65); } }

// ---------------------------------------------------------------- post: bloom + depth of field + grade
let RT, Q = {}, qs, qc, tri; const VS = 'varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
(function post() {
  const rt = (w, h, o = {}) => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, ...o }); RT = rt(W, H, { samples: 4, depthTexture: new THREE.DepthTexture(W, H, THREE.UnsignedIntType) });
  for (const [k, d] of [['h1', 2], ['a', 4], ['b', 4], ['c', 8], ['d', 8]]) Q[k] = rt(W / d, H / d, { depthBuffer: false }); const T = () => ({ value: null }), M = (fs, un) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: fs, uniforms: un, depthTest: false, depthWrite: false }); tri = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); qs = new THREE.Scene(); qs.add(tri); qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  Q.down = M('uniform sampler2D s; uniform vec2 px; varying vec2 u; void main(){ gl_FragColor = min(vec4(12.0), .25*(texture2D(s,u+px*vec2(-.5,-.5))+texture2D(s,u+px*vec2(.5,-.5))+texture2D(s,u+px*vec2(-.5,.5))+texture2D(s,u+px*vec2(.5,.5)))); }', { s: T(), px: { value: new THREE.Vector2() } });
  Q.blur = M('uniform sampler2D s; uniform vec2 d; varying vec2 u; void main(){ vec4 c = texture2D(s,u)*.196; c += (texture2D(s,u+d*1.41)+texture2D(s,u-d*1.41))*.297; c += (texture2D(s,u+d*3.29)+texture2D(s,u-d*3.29))*.0945; c += (texture2D(s,u+d*5.2)+texture2D(s,u-d*5.2))*.0105; gl_FragColor = c; }', { s: T(), d: { value: new THREE.Vector2() } });
  Q.bright = M('uniform sampler2D s; uniform float th; varying vec2 u; void main(){ vec3 c = texture2D(s,u).rgb; float l = max(c.r,max(c.g,c.b)); gl_FragColor = vec4(c*smoothstep(th, th+.8, l), 1.0); }', { s: T(), th: { value: 1.35 } });
  const LZ = 'z = .1*600.0/(600.0 - texture2D(dz,u).x*599.9)';
  Q.wt = M(`uniform sampler2D s, dz; uniform float fd, fa; varying vec2 u; void main(){ float ${LZ}, k = smoothstep(0.0,.7,clamp(abs(z-fd)/max(z,.1)*fa - .08, 0.0, 1.0)) + .002; gl_FragColor = vec4(texture2D(s,u).rgb*k, k); }`, { s: T(), dz: T(), fd: { value: 10 }, fa: { value: 0 } });
  Q.fin = M(`uniform sampler2D s, dz, bl, gl; uniform float fd, fa, ex, sat, vig, bloom; uniform vec3 tint; varying vec2 u;
    vec3 aces(vec3 x){ const mat3 A = mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777), B = mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602); x = A*x; x = (x*(x+.0245786)-.000090537)/(x*(.983729*x+.432951)+.238081); return clamp(B*x, 0.0, 1.0); }
    void main(){ vec3 c = texture2D(s,u).rgb; float ${LZ}; if (fa > 0.0) { float k = clamp(abs(z-fd)/max(z,.1)*fa - .08, 0.0, 1.0); vec4 b = texture2D(bl,u); c = mix(c, b.rgb/max(b.a,.0001), smoothstep(0.0,.7,k)); }
      c += texture2D(gl,u).rgb*bloom; c = aces(c*ex*tint*1.4); float l = dot(c, vec3(.2126,.7152,.0722)); c = mix(vec3(l), c, sat); vec2 d = u-.5; c *= 1.0 - vig*dot(d,d); c = clamp(c,0.0,1.0); c = mix(c*12.92, 1.055*pow(c, vec3(1.0/2.4))-.055, step(.0031308, c)); gl_FragColor = vec4(c, 1.0); }`, { s: T(), dz: T(), bl: T(), gl: T(), fd: { value: 10 }, fa: { value: 0 }, ex: { value: 1 }, sat: { value: 1.18 }, vig: { value: .5 }, bloom: { value: .38 }, tint: { value: new THREE.Vector3(1, 1, 1) } });
})();
const pass = (m, to) => { tri.material = m; renderer.setRenderTarget(to); renderer.render(qs, qc); };
function draw() {
  const F = Q.fin.uniforms, fa = C.dof ? C.dof[1] : 0; renderer.setRenderTarget(RT); renderer.render(scene, camera); renderer.shadowMap.autoUpdate = false;
  const dn = (a, b, w, h) => { Q.down.uniforms.s.value = a.texture; Q.down.uniforms.px.value.set(1 / w, 1 / h); pass(Q.down, b); }, bl = (a, b, w, h) => { const U = Q.blur.uniforms; U.s.value = a.texture; U.d.value.set(1 / w, 0); pass(Q.blur, b); U.s.value = b.texture; U.d.value.set(0, 1 / h); pass(Q.blur, a); };
  dn(RT, Q.h1, W, H); dn(Q.h1, Q.a, W / 2, H / 2); Q.bright.uniforms.s.value = Q.a.texture; Q.bright.uniforms.th.value = C.look.th ?? 1.35; pass(Q.bright, Q.c); bl(Q.c, Q.d, W / 8, H / 8); bl(Q.c, Q.d, W / 16, H / 16);
  if (fa) { const w = Q.wt.uniforms; w.s.value = Q.a.texture; w.dz.value = RT.depthTexture; w.fd.value = C.dof[0]; w.fa.value = fa; pass(Q.wt, Q.b); bl(Q.b, Q.a, W / 4, H / 4); if (fa > .8) bl(Q.b, Q.a, W / 6, H / 6); }
  F.s.value = RT.texture; F.dz.value = RT.depthTexture; F.bl.value = Q.b.texture; F.gl.value = Q.c.texture; F.fd.value = C.dof ? C.dof[0] : 10; F.fa.value = fa; F.ex.value = C.look.exp ?? 1; F.sat.value = C.look.sat ?? 1.32; F.tint.value.set(...(C.look.tint || [1, 1, 1])); F.bloom.value = C.look.bloom ?? .38; pass(Q.fin, null); renderer.shadowMap.autoUpdate = true;
}
// ---------------------------------------------------------------- world plumbing
export const LOOK = {
  day: { hdr: 'kloofendal_48d_partly_cloudy_puresky', env: .55, sky: ['#1674ee', '#52b0ff', '#b4e1ff'], sun: 0xfff3dd, si: 3.0, off: [18, 34, 16], hemi: .55, fog: [0xbfe4ff, 70, 330], exp: .84 },
  sunset: { hdr: 'belfast_sunset_puresky', env: .45, sky: ['#4a3fd0', '#ff86ae', '#ffe2c4'], sun: 0xffc38a, si: 2.3, off: [-26, 20, 22], hemi: .5, fog: [0xffb7b0, 80, 360], exp: .76, th: 1.7, bloom: .3 },
  lava: { hdr: 'kloofendal_48d_partly_cloudy_puresky', env: .4, sky: ['#3a1d6e', '#b1417c', '#ff9a56'], sun: 0xffe0c0, si: 2.9, off: [14, 32, 18], hemi: .5, ground: 0xff6a20, fog: [0xe0605a, 60, 260], exp: .95 },
  night: { hdr: 'dikhololo_night', env: .3, sky: ['#0b0f3a', '#2a2a86', '#7a4fc0'], sun: 0xcfd8ff, si: 1.9, off: [-14, 34, 18], hemi: .55, fog: [0x2c2a80, 60, 300], exp: 1.05, th: 1.1, bloom: .5 },
  storm: { hdr: 'kloofendal_overcast_puresky', env: .5, sky: ['#39466b', '#7487a8', '#b9c6d6'], sun: 0xe8eeff, si: 2.0, off: [16, 32, 14], hemi: .6, fog: [0x8c9bb5, 60, 260], exp: .95 },
  studio: { hdr: 'kloofendal_48d_partly_cloudy_puresky', env: .5, sky: ['#7a4dff', '#7a4dff', '#7a4dff'], sun: 0xfff6ea, si: 2.6, off: [5, 11, 9], hemi: .6, fog: [0x7a4dff, 200, 400], exp: .92 },
};
export const C = { look: LOOK.day, dof: null, scr: {}, focus: [0, 0, 0], half: 14 }; let sun, fill, sky, world;
C.cam = (p, l, fov = 35, roll = 0) => { camera.position.set(...p); camera.up.set(0, 1, 0); camera.lookAt(...l); if (roll) camera.rotateZ(roll * PI / 180); camera.fov = fov; camera.updateProjectionMatrix(); camera.updateMatrixWorld(true); C.focus = l; };
C.shake = (t, a) => { camera.position.x += Math.sin(t * 61) * a; camera.position.y += Math.sin(t * 73 + 1) * a; camera.rotation.z += Math.sin(t * 57) * a * .12; camera.updateMatrixWorld(true); };
C.proj = (x, y, z) => { V3.set(x, y, z).project(camera); return [Math.round((V3.x * .5 + .5) * W), Math.round((.5 - V3.y * .5) * H), V3.z < 1 ? 1 : 0]; };
C.sky = cols => { const g = sky.material.map.image.getContext('2d'), G = g.createLinearGradient(0, 0, 0, 512); G.addColorStop(0, cols[0]); G.addColorStop(.42, cols[1]); G.addColorStop(.56, cols[2]); G.addColorStop(1, cols[2]); g.fillStyle = G; g.fillRect(0, 0, 8, 512); sky.material.map.needsUpdate = true; };
window.setup = async cfg => {
  await new FontFace('Lilita', 'url(LilitaOne-Regular.ttf)').load().then(f => document.fonts.add(f)); const L = C.look = LOOK[cfg.look || 'day'];
  const env = await new RGBELoader().loadAsync(`assets/${L.hdr}.hdr`); env.mapping = THREE.EquirectangularReflectionMapping; scene.environment = env; scene.environmentIntensity = L.env;
  sky = new THREE.Mesh(new THREE.SphereGeometry(480, 24, 24), new THREE.MeshBasicMaterial({ map: canvasTex(8, 512, () => { }), color: new THREE.Color(1.22, 1.22, 1.22), side: THREE.BackSide, fog: false })); sky.castShadow = false; scene.add(sky); C.sky(L.sky); scene.fog = new THREE.Fog(...L.fog);
  scene.add(new THREE.HemisphereLight(0xffffff, L.ground ?? 0xb9d7a0, L.hemi * 2)); sun = new THREE.DirectionalLight(L.sun, L.si); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -.0003; sun.shadow.normalBias = .03; sun.shadow.radius = 4; fill = new THREE.DirectionalLight(0xffffff, .55); scene.add(sun, sun.target, fill, fill.target); C.sun = sun;
  world = await import(`./w_${cfg.world}.js`); await world.build(cfg); return 1;
};
window.renderFrame = s => {
  TIME.value = s.t0 != null ? s.t0 + s.t : s.t; pn = 0; C.dof = null; C.scr = {}; C.half = 14; world.frame(s); if (s.shake) C.shake(s.t, s.shake);
  const f = C.focus, L = C.look, h = C.half; sun.target.position.set(...f); sun.position.set(f[0] + L.off[0], f[1] + L.off[1], f[2] + L.off[2]); Object.assign(sun.shadow.camera, { left: -h, right: h, top: h, bottom: -h, near: 1, far: 110 }); sun.shadow.camera.updateProjectionMatrix(); fill.position.copy(camera.position).add(V3.set(-3, 3, 0)); fill.target.position.set(...f); sky.position.copy(camera.position);
  pool.count = pn; pool.instanceMatrix.needsUpdate = true; pool.instanceColor.needsUpdate = true; draw(); return { img: s.noimg ? '' : renderer.domElement.toDataURL('image/jpeg', .93), scr: C.scr };
};
