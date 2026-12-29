// Pixel Strikers 3D: renders one frame from a state sent by the Python simulation.
// window.setup(style) once (async), then window.renderFrame(state) -> {img, scr}
import * as THREE from 'three';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const W = 1920, H = 1080, PW = 105, PH = 68;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H); renderer.setPixelRatio(1);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(30, W / H, 0.3, 3000);
const X = x => x - PW / 2, Z = y => y - PH / 2;
let GRAY = false, STYLE = null, players = [], ball, ballShadow, marker, rain, lights = {}, composer = null, fans = null, sun = null, adTex = null;

function canvasTex(w, h, draw, opts = {}) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = opts.linear ? THREE.NoColorSpace : THREE.SRGBColorSpace; t.anisotropy = 4;
  if (opts.repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...opts.repeat); }
  return t;
}
function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
const hex = c => '#' + c.toString(16).padStart(6, '0');

// ------------------------------------------------------------------ pitch
function pitchTexture(style) {
  const pro = style === 'pro' || style === 'night';
  const k = pro ? 40 : 24;
  return canvasTex(Math.round((PW + 8) * k), Math.round((PH + 8) * k), (g, w, h) => {
    const o = 4 * k;
    const base = style === 'empty' ? '#3aa64a' : style === 'proto' ? '#3c9a48' : pro ? '#3b8f3f' : '#3f9b45';
    g.fillStyle = base; g.fillRect(0, 0, w, h);
    if (pro) {
      // mowing: wide stripes across the length + a fainter checker, darker worn goal mouths
      for (let j = 0; j < 20; j++) if (j % 2 === 0) { g.fillStyle = 'rgba(120,190,100,0.28)'; g.fillRect(o + j * PW * k / 20, 0, PW * k / 20, h); }
      for (let j = 0; j < 12; j++) if (j % 2 === 0) { g.fillStyle = 'rgba(255,255,255,0.035)'; g.fillRect(0, o + j * PH * k / 12, w, PH * k / 12); }
      const r = rng(5);
      for (let i = 0; i < 140000; i++) { g.fillStyle = `rgba(${r() < .5 ? '25,60,25' : '130,195,110'},${0.04 + r() * 0.07})`; g.fillRect(r() * w, r() * h, 1 + r() * 3, 1 + r() * 3); }
      for (const s of [0, 1]) {
        const gx = o + (s ? PW : 0) * k, gy = o + PH / 2 * k;
        const grd = g.createRadialGradient(gx, gy, 0, gx, gy, 9 * k);
        grd.addColorStop(0, 'rgba(110,95,60,0.35)'); grd.addColorStop(1, 'rgba(110,95,60,0)');
        g.fillStyle = grd; g.fillRect(gx - 9 * k, gy - 9 * k, 18 * k, 18 * k);
      }
    }
    if (style === 'empty') return;
    g.strokeStyle = 'rgba(248,250,248,0.93)'; g.lineWidth = 0.12 * k; g.fillStyle = g.strokeStyle; g.lineCap = 'round';
    const L = (x0, y0, x1, y1) => { g.beginPath(); g.moveTo(o + x0 * k, o + y0 * k); g.lineTo(o + x1 * k, o + y1 * k); g.stroke(); };
    g.strokeRect(o, o, PW * k, PH * k); L(PW / 2, 0, PW / 2, PH);
    g.beginPath(); g.arc(o + PW / 2 * k, o + PH / 2 * k, 9.15 * k, 0, 7); g.stroke();
    g.beginPath(); g.arc(o + PW / 2 * k, o + PH / 2 * k, 0.3 * k, 0, 7); g.fill();
    for (const s of [0, 1]) {
      const x0 = s ? PW : 0, d = s ? -1 : 1;
      g.strokeRect(o + Math.min(x0, x0 + d * 16.5) * k, o + (PH / 2 - 20.16) * k, 16.5 * k, 40.32 * k);
      g.strokeRect(o + Math.min(x0, x0 + d * 5.5) * k, o + (PH / 2 - 9.16) * k, 5.5 * k, 18.32 * k);
      g.beginPath(); g.arc(o + (x0 + d * 11) * k, o + PH / 2 * k, 0.3 * k, 0, 7); g.fill();
      g.beginPath(); g.arc(o + (x0 + d * 11) * k, o + PH / 2 * k, 9.15 * k, s ? Math.PI - 0.93 : -0.93, s ? Math.PI + 0.93 : 0.93); g.stroke();
      for (const yy of [0, PH]) { g.beginPath(); g.arc(o + x0 * k, o + yy * k, 1 * k, 0, 7); g.stroke(); }
    }
  });
}
function grassBump() {
  return canvasTex(512, 512, (g, w, h) => {
    g.fillStyle = '#808080'; g.fillRect(0, 0, w, h);
    const r = rng(9);
    for (let i = 0; i < 26000; i++) { const v = Math.floor(60 + r() * 140); g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(r() * w, r() * h, 1, 2 + r() * 4); }
  }, { repeat: [70, 45], linear: true });
}

function goal(side) {
  const grp = new THREE.Group();
  const white = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.3, metalness: 0.1 });
  const d = side ? 1 : -1, gx = side ? PW : 0;
  const post = new THREE.CylinderGeometry(0.06, 0.06, 2.44, 16);
  for (const yy of [PH / 2 - 3.66, PH / 2 + 3.66]) { const m = new THREE.Mesh(post, white); m.position.set(X(gx), 1.22, Z(yy)); m.castShadow = true; grp.add(m); }
  const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 7.44, 16), white);
  bar.rotation.x = Math.PI / 2; bar.position.set(X(gx), 2.44, 0); bar.castShadow = true; grp.add(bar);
  const support = new THREE.MeshStandardMaterial({ color: 0xdddddd, roughness: 0.5 });
  for (const s of [-1, 1]) {
    const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 2.9, 8), support);
    rod.position.set(X(gx + d * 1.0), 1.25, s * 3.66); rod.rotation.z = d * 0.68; grp.add(rod);
  }
  if (GRAY) return grp;
  const net = canvasTex(256, 256, (g, w, h) => { g.strokeStyle = 'rgba(255,255,255,0.9)'; g.lineWidth = 2.5; for (let i = 0; i <= w; i += 12) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, h); g.stroke(); g.beginPath(); g.moveTo(0, i); g.lineTo(w, i); g.stroke(); } }, { repeat: [8, 3] });
  const nm = new THREE.MeshStandardMaterial({ map: net, transparent: true, side: THREE.DoubleSide, depthWrite: false, roughness: 0.9, alphaTest: 0.05 });
  const back = new THREE.Mesh(new THREE.PlaneGeometry(7.32, 2.44), nm); back.rotation.y = Math.PI / 2; back.position.set(X(gx + d * 2.0), 1.22, 0); grp.add(back);
  const top = new THREE.Mesh(new THREE.PlaneGeometry(2.0, 7.32), nm); top.rotation.x = -Math.PI / 2; top.position.set(X(gx + d * 1.0), 2.44, 0); grp.add(top);
  for (const s of [-1, 1]) { const sd = new THREE.Mesh(new THREE.PlaneGeometry(2.0, 2.44), nm); sd.position.set(X(gx + d * 1.0), 1.22, s * 3.66); grp.add(sd); }
  return grp;
}

// ------------------------------------------------------------------ stadium with 3D fans
const FAN_COLS = [0x2f6fef, 0x2f6fef, 0x2f6fef, 0xf2f2f2, 0xe23440, 0xe23440, 0x1d1f27, 0xf5c430, 0x3a3f4a, 0x7a8696];
const SKINS = [0xf1c7a3, 0xc68c5a, 0x8a5a36, 0xe8b48a, 0xd9a27a, 0x6b4428];
function stadium(night) {
  const grp = new THREE.Group();
  const concrete = new THREE.MeshStandardMaterial({ color: night ? 0x2a2e38 : 0x8c919c, roughness: 0.92 });
  const seatMat = new THREE.MeshStandardMaterial({ color: night ? 0x1b2a5c : 0x2448a8, roughness: 0.7 });
  const wallMat = new THREE.MeshStandardMaterial({ color: night ? 0x151821 : 0x5a606d, roughness: 0.85 });
  const roofMat = new THREE.MeshStandardMaterial({ color: night ? 0x1a1d24 : 0xc9ced8, roughness: 0.35, metalness: 0.6 });
  const gap = 7, rowD = 1.25, rowH = 0.62;
  const fanPos = [];
  // stand: rows going away from the pitch along `out` (unit vector), length along `along`
  const stand = (cx, cz, ox, oz, len, rows, y0, base = 0) => {
    const ax = Math.abs(oz) > 0 ? 1 : 0, az = 1 - ax;          // along direction
    for (let r = 0; r < rows; r++) {
      const dist = r * rowD + rowD / 2, y = y0 + r * rowH;
      const step = new THREE.Mesh(new THREE.BoxGeometry(ax ? len : rowD, y + rowH - base, az ? len : rowD), concrete);
      step.position.set(cx + ox * dist, (y + rowH + base) / 2, cz + oz * dist); step.receiveShadow = true; grp.add(step);
      const seat = new THREE.Mesh(new THREE.BoxGeometry(ax ? len : 0.45, 0.35, az ? len : 0.45), seatMat);
      seat.position.set(cx + ox * (dist + rowD * 0.15), y + rowH + 0.17, cz + oz * (dist + rowD * 0.15)); grp.add(seat);
      for (let s = -len / 2 + 0.4; s < len / 2; s += 0.62) {
        fanPos.push([cx + ox * (dist + 0.1) + ax * s, y + rowH, cz + oz * (dist + 0.1) + az * s, Math.atan2(-ox, -oz)]);
      }
    }
    const bh = y0 + rows * rowH + 7 - base;
    const back = new THREE.Mesh(new THREE.BoxGeometry(ax ? len : 1, bh, az ? len : 1), wallMat);
    back.position.set(cx + ox * (rows * rowD + 0.5), base + bh / 2, cz + oz * (rows * rowD + 0.5)); grp.add(back);
    return rows * rowD;
  };
  const far = stand(0, -(PH / 2 + gap), 0, -1, PW + 26, 22, 1.0);
  stand(-(PW / 2 + gap), 0, -1, 0, PH + 10, 20, 1.0);
  stand(PW / 2 + gap, 0, 1, 0, PH + 10, 20, 1.0);
  stand(0, PH / 2 + gap + 0.6, 0, 1, PW + 26, 10, 4.6, 4.05);          // near stand sits above the tunnel
  // roofs over far + ends (none on the camera side)
  for (const [x, z, sx, sz] of [[0, -(PH / 2 + gap + far * 0.55), PW + 40, 22], [-(PW / 2 + gap + far * 0.5), 0, 22, PH + 30], [PW / 2 + gap + far * 0.5, 0, 22, PH + 30]]) {
    const roof = new THREE.Mesh(new THREE.BoxGeometry(sx, 0.5, sz), roofMat); roof.position.set(x, 1 + 22 * rowH + 6.5, z); grp.add(roof);
    const edge = new THREE.Mesh(new THREE.BoxGeometry(sx === 22 ? 0.6 : sx, 1.4, sz === 22 ? 0.6 : sz), wallMat);
    edge.position.set(x + (sx === 22 ? -Math.sign(x) * 11 : 0), roof.position.y - 0.4, z + (sz === 22 ? -Math.sign(z) * 11 : 0)); grp.add(edge);
  }
  // corners
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    const f = new THREE.Mesh(new THREE.BoxGeometry(gap + far, 16, gap + far), wallMat);
    f.position.set(sx * (PW / 2 + (gap + far) / 2), 8, sz * (PH / 2 + (gap + far) / 2)); grp.add(f);
  }
  // instanced fans: body + head, coloured, animated in renderFrame
  const n = fanPos.length, r = rng(3);
  const bodyGeo = new THREE.CapsuleGeometry(0.2, 0.45, 1, 5); bodyGeo.translate(0, 0.55, 0);
  const headGeo = new THREE.IcosahedronGeometry(0.13, 0); headGeo.translate(0, 1.07, 0);
  const bodies = new THREE.InstancedMesh(bodyGeo, new THREE.MeshStandardMaterial({ roughness: 0.85 }), n);
  const heads = new THREE.InstancedMesh(headGeo, new THREE.MeshStandardMaterial({ roughness: 0.7 }), n);
  const m = new THREE.Matrix4(), c = new THREE.Color();
  const meta = [];
  for (let i = 0; i < n; i++) {
    const [x, y, z, ry] = fanPos[i];
    if (r() < 0.06) { meta.push(null); m.makeScale(0, 0, 0); bodies.setMatrixAt(i, m); heads.setMatrixAt(i, m); continue; }
    const s = 0.9 + r() * 0.2;
    meta.push([x, y, z, ry, s, r() * 6.28, 0.6 + r() * 0.8]);
    bodies.setColorAt(i, c.setHex(FAN_COLS[Math.floor(r() * FAN_COLS.length)]));
    heads.setColorAt(i, c.setHex(SKINS[Math.floor(r() * SKINS.length)]));
  }
  bodies.frustumCulled = heads.frustumCulled = false;
  grp.add(bodies); grp.add(heads);
  fans = { bodies, heads, meta };
  // podium wall with tunnel under the near stand
  const zf = PH / 2 + gap, half = (PW + 26) / 2;
  for (const sx of [-1, 1]) {
    const w = new THREE.Mesh(new THREE.BoxGeometry(half - 3, 4.6, 0.6), wallMat); w.position.set(sx * (3 + (half - 3) / 2), 2.3, zf); w.receiveShadow = true; grp.add(w);
  }
  const lintel = new THREE.Mesh(new THREE.BoxGeometry(6, 0.9, 0.6), wallMat); lintel.position.set(0, 4.15, zf); grp.add(lintel);
  const tunMat = new THREE.MeshStandardMaterial({ color: night ? 0x22262e : 0x484d57, roughness: 0.6 });
  const tl = 40;
  for (const sx of [-1, 1]) { const w = new THREE.Mesh(new THREE.BoxGeometry(0.4, 3.7, tl), tunMat); w.position.set(sx * 3, 1.85, zf + tl / 2); grp.add(w); }
  const ceil = new THREE.Mesh(new THREE.BoxGeometry(6.4, 0.4, tl), tunMat); ceil.position.set(0, 3.8, zf + tl / 2); grp.add(ceil);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(6, tl), new THREE.MeshStandardMaterial({ color: 0x30333a, roughness: 0.25, metalness: 0.2 }));
  floor.rotation.x = -Math.PI / 2; floor.position.set(0, 0.01, zf + tl / 2); grp.add(floor);
  const endw = new THREE.Mesh(new THREE.BoxGeometry(6, 3.7, 0.4), tunMat); endw.position.set(0, 1.85, zf + tl); grp.add(endw);
  for (let k = 0; k < 7; k++) {
    const strip = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.05, 0.35), new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff4e0, emissiveIntensity: 3 }));
    strip.position.set(0, 3.58, zf + 3 + k * 5.5); grp.add(strip);
    if (k % 2 === 0) { const pl = new THREE.PointLight(0xfff3e0, 14, 12, 1.5); pl.position.set(0, 3.2, zf + 3 + k * 5.5); grp.add(pl); }
  }
  // LED advertising boards (scroll in renderFrame)
  adTex = canvasTex(2048, 64, (g, w, h) => {
    g.fillStyle = '#0d1440'; g.fillRect(0, 0, w, h);
    g.font = 'bold 42px sans-serif'; g.textBaseline = 'middle';
    const words = ['PIXEL STRIKERS', 'MADE WITH AI', 'PLAY  CREATE  SCORE'];
    for (let i = 0, x = 20; x < w; i++, x += 360) { g.fillStyle = i % 2 ? '#ffd23c' : '#ffffff'; g.fillText(words[i % 3], x, h / 2); }
  }, { repeat: [2, 1] });
  const adMat = new THREE.MeshStandardMaterial({ map: adTex, emissive: 0xffffff, emissiveMap: adTex, emissiveIntensity: night ? 1.4 : 0.9, roughness: 0.4 });
  for (const [x, z, len] of [[0, -(PH / 2 + 3.5), PW + 6], [-(PW + 6) / 4 - 2.5, PH / 2 + 3.5, (PW + 6) / 2 - 5], [(PW + 6) / 4 + 2.5, PH / 2 + 3.5, (PW + 6) / 2 - 5]]) {
    const b = new THREE.Mesh(new THREE.BoxGeometry(len, 0.9, 0.15), adMat); b.position.set(x, 0.45, z); b.castShadow = true; grp.add(b);
  }
  // dugouts
  for (const sx of [-1, 1]) {
    const dug = new THREE.Mesh(new THREE.BoxGeometry(9, 2.2, 2.2), new THREE.MeshStandardMaterial({ color: 0x9fb4d0, transparent: true, opacity: 0.55, roughness: 0.1, metalness: 0.3 }));
    dug.position.set(sx * 12, 1.1, PH / 2 + 5.2); grp.add(dug);
  }
  // floodlight towers
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    const tx = sx * (PW / 2 + gap + far + 2), tz = sz * (PH / 2 + gap + far + 2);
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.6, 0.9, 46, 10), wallMat); pole.position.set(tx, 23, tz); grp.add(pole);
    const panel = new THREE.Mesh(new THREE.BoxGeometry(9, 5, 1), new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff4d6, emissiveIntensity: night ? 6 : 1.2 }));
    panel.position.set(tx, 47, tz); panel.lookAt(0, 0, 0); grp.add(panel);
  }
  return grp;
}

// ------------------------------------------------------------------ players
const HAIR = [0x1d1a17, 0x4a2c16, 0x101010, 0xc9a050, 0x2a1a10, 0x6b3a1f];
const NUMS = [1, 4, 5, 8, 9, 11];
function shirtTexture(kit, accent, num, gk) {
  return canvasTex(512, 256, (g, w, h) => {
    g.fillStyle = hex(kit); g.fillRect(0, 0, w, h);
    const grd = g.createLinearGradient(0, 0, 0, h); grd.addColorStop(0, 'rgba(255,255,255,0.10)'); grd.addColorStop(1, 'rgba(0,0,0,0.18)');
    g.fillStyle = grd; g.fillRect(0, 0, w, h);
    if (!gk) {                                   // thin pinstripes + shoulder panel
      g.fillStyle = 'rgba(255,255,255,0.07)'; for (let x = 0; x < w; x += 22) g.fillRect(x, 0, 6, h);
    } else { g.fillStyle = 'rgba(0,0,0,0.18)'; for (let y = 0; y < h; y += 30) g.fillRect(0, y, w, 12); }
    g.fillStyle = hex(accent); g.fillRect(0, h * 0.86, w, h * 0.06);
    // number on the back (u = 0.5)
    g.font = 'bold 120px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.lineWidth = 8; g.strokeStyle = hex(accent); g.strokeText(String(num), w * 0.5, h * 0.48);
    g.fillStyle = '#ffffff'; g.fillText(String(num), w * 0.5, h * 0.48);
    // small front number + crest (front is u = 0 / 1)
    g.font = 'bold 40px sans-serif'; g.fillText(String(num), 0, h * 0.4); g.fillText(String(num), w, h * 0.4);
    g.beginPath(); g.arc(w * 0.9, h * 0.28, 12, 0, 7); g.fillStyle = hex(accent); g.fill();
  });
}

function makePlayer(team, i, detailed) {
  const gk = i === 0;
  const kit = team === 0 ? (gk ? 0x1fbf73 : 0x2f6fef) : (gk ? 0xf5b021 : 0xe23440);
  const accent = team === 0 ? 0xffffff : 0x111111;
  const shortsC = team === 0 ? 0xffffff : 0x17171c;
  const sockC = team === 0 ? 0x2f6fef : 0xe23440;
  const r = rng(team * 31 + i * 7 + 3);
  const Mt = (c, rough = 0.7, extra = {}) => detailed ? new THREE.MeshStandardMaterial(Object.assign({ color: c, roughness: rough }, extra)) : new THREE.MeshLambertMaterial({ color: c });
  const root = new THREE.Group();
  const P = { root, detailed, k: {} };
  if (!detailed) {
    const body = new THREE.Group(); root.add(body);
    const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.42, 1.0, 4, 10), Mt(kit)); torso.position.y = 0.95; body.add(torso);
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.3, 10, 8), Mt(SKINS[(i + team) % 6])); head.position.y = 2.0; body.add(head);
    root.traverse(o => { if (o.isMesh) o.castShadow = true; });
    root.scale.setScalar(1.2); P.body = body; return P;
  }
  const skin = Mt(SKINS[(i * 3 + team * 2) % 6], 0.55);
  const hairM = Mt(HAIR[(i + team * 3) % 6], 0.85);
  const shirt = Mt(0xffffff, 0.62, { map: shirtTexture(kit, accent, NUMS[i], gk) });
  const kitM = Mt(kit, 0.62), accM = Mt(accent, 0.6), shortsM = Mt(shortsC, 0.6), sockM = Mt(sockC, 0.7);
  const bootM = Mt([0x111111, 0xf2f2f2, 0xff5a1f, 0x19d3ff, 0xd6ff3a][Math.floor(r() * 5)], 0.35);
  const gloveM = Mt(0xf0f0f0, 0.6);
  const add = (parent, geo, mat, x = 0, y = 0, z = 0) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); parent.add(m); return m; };
  const G = (parent, x = 0, y = 0, z = 0) => { const g = new THREE.Group(); g.position.set(x, y, z); parent.add(g); return g; };

  const pelvis = G(root, 0, 0.97, 0);
  // shorts
  const shortsGeo = new THREE.LatheGeometry([[0.0, -0.16], [0.165, -0.15], [0.175, -0.05], [0.165, 0.06], [0.15, 0.1], [0.0, 0.1]].map(p => new THREE.Vector2(p[0], p[1])), 20);
  const sh = add(pelvis, shortsGeo, shortsM); sh.scale.set(1.12, 1, 0.82);
  const spine = G(pelvis, 0, 0.08, 0);
  const torsoGeo = new THREE.LatheGeometry([[0.0, -0.02], [0.155, -0.02], [0.16, 0.08], [0.175, 0.2], [0.195, 0.33], [0.2, 0.42], [0.17, 0.5], [0.09, 0.55], [0.0, 0.56]].map(p => new THREE.Vector2(p[0], p[1])), 28);
  const torso = add(spine, torsoGeo, shirt); torso.scale.set(1.2, 1, 0.78);
  const collar = add(spine, new THREE.TorusGeometry(0.068, 0.016, 8, 20), accM, 0, 0.55, 0); collar.rotation.x = Math.PI / 2;
  const neck = G(spine, 0, 0.55, 0);
  add(neck, new THREE.CylinderGeometry(0.052, 0.058, 0.12, 12), skin, 0, 0.05, 0);
  const head = G(neck, 0, 0.12, 0.01);
  const skull = add(head, new THREE.SphereGeometry(0.11, 24, 18), skin, 0, 0.11, 0); skull.scale.set(0.92, 1.1, 1.0);
  const jaw = add(head, new THREE.SphereGeometry(0.075, 16, 12), skin, 0, 0.045, 0.03); jaw.scale.set(1.05, 0.9, 1.0);
  for (const s of [-1, 1]) {
    const ear = add(head, new THREE.SphereGeometry(0.025, 8, 6), skin, s * 0.1, 0.1, -0.005); ear.scale.set(0.5, 1, 0.8);
    const eyeW = add(head, new THREE.SphereGeometry(0.017, 10, 8), Mt(0xf4f1ea, 0.3), s * 0.037, 0.122, 0.098); eyeW.scale.set(1, 0.7, 0.5);
    add(head, new THREE.SphereGeometry(0.009, 8, 6), Mt(0x1a120c, 0.2), s * 0.037, 0.122, 0.106);
    const brow = add(head, new THREE.BoxGeometry(0.04, 0.009, 0.012), hairM, s * 0.038, 0.148, 0.104); brow.rotation.z = s * -0.12;
  }
  const mouth = add(head, new THREE.SphereGeometry(0.02, 12, 8), Mt(0x4a1c1a, 0.5), 0, 0.052, 0.098); mouth.scale.set(1.3, 0.7, 0.4);
  const nose = add(head, new THREE.ConeGeometry(0.016, 0.045, 8), skin, 0, 0.1, 0.11); nose.rotation.x = Math.PI / 2;
  const style = Math.floor(r() * 5);
  if (style === 0) { const h = add(head, new THREE.SphereGeometry(0.118, 24, 12, 0, Math.PI * 2, 0, Math.PI * 0.52), hairM, 0, 0.115, -0.006); h.scale.set(0.95, 1.12, 1.03); h.rotation.x = -0.55; }
  else if (style === 1) { const h = add(head, new THREE.SphereGeometry(0.113, 24, 12, 0, Math.PI * 2, 0, Math.PI * 0.45), hairM, 0, 0.12, -0.002); h.scale.set(0.95, 1.1, 1.02); h.rotation.x = -0.5; }
  else if (style === 2) { const h = add(head, new THREE.IcosahedronGeometry(0.15, 2), hairM, 0, 0.19, -0.035); h.scale.set(1.0, 0.8, 0.95); }
  else if (style === 3) {
    const h = add(head, new THREE.SphereGeometry(0.118, 24, 12, 0, Math.PI * 2, 0, Math.PI * 0.5), hairM, 0, 0.115, -0.006); h.scale.set(0.95, 1.12, 1.03); h.rotation.x = -0.55;
    const q = add(head, new THREE.BoxGeometry(0.12, 0.05, 0.09), hairM, 0, 0.23, 0.04); q.rotation.x = -0.35;
  } else { const h = add(head, new THREE.SphereGeometry(0.115, 24, 12, 0, Math.PI * 2, 0, Math.PI * 0.35), hairM, 0, 0.125, -0.01); h.scale.set(0.95, 1.1, 1.0); h.rotation.x = -0.4; }
  if (gk) { const cap = add(head, new THREE.SphereGeometry(0.12, 16, 8, 0, Math.PI * 2, 0, Math.PI * 0.3), hairM, 0, 0.13, -0.01); }
  // arms
  const arms = [];
  for (const s of [-1, 1]) {
    const sho = G(spine, s * 0.215, 0.47, 0);
    add(sho, new THREE.SphereGeometry(0.068, 14, 10), kitM);
    const sleeve = add(sho, new THREE.CylinderGeometry(0.066, 0.06, gk ? 0.3 : 0.17, 14), gk ? kitM : kitM, 0, gk ? -0.15 : -0.09, 0);
    if (!gk) add(sho, new THREE.TorusGeometry(0.06, 0.01, 6, 14), accM, 0, -0.175, 0).rotation.x = Math.PI / 2;
    add(sho, new THREE.CapsuleGeometry(0.048, 0.2, 4, 10), gk ? kitM : skin, 0, -0.16, 0);
    const elb = G(sho, 0, -0.29, 0);
    add(elb, new THREE.CapsuleGeometry(0.042, 0.19, 4, 10), gk ? kitM : skin, 0, -0.12, 0);
    const hand = add(elb, new THREE.SphereGeometry(gk ? 0.065 : 0.045, 12, 8), gk ? gloveM : skin, 0, -0.27, 0); hand.scale.set(0.8, 1.2, 1.0);
    arms.push({ sho, elb });
  }
  // legs
  const legs = [];
  for (const s of [-1, 1]) {
    const hip = G(pelvis, s * 0.095, -0.06, 0);
    add(hip, new THREE.CylinderGeometry(0.088, 0.083, 0.17, 14), shortsM, 0, -0.06, 0);
    add(hip, new THREE.CapsuleGeometry(0.07, 0.28, 4, 12), skin, 0, -0.22, 0);
    const knee = G(hip, 0, -0.43, 0);
    add(knee, new THREE.CapsuleGeometry(0.06, 0.3, 4, 12), sockM, 0, -0.19, 0);
    add(knee, new THREE.CylinderGeometry(0.064, 0.064, 0.04, 14), accM, 0, -0.02, 0);
    const ankle = G(knee, 0, -0.42, 0);
    const boot = add(ankle, new THREE.CapsuleGeometry(0.045, 0.15, 4, 10), bootM, 0, -0.01, 0.05); boot.rotation.x = Math.PI / 2; boot.scale.set(1.05, 1, 0.75);
    add(ankle, new THREE.BoxGeometry(0.085, 0.015, 0.25), Mt(0x222222, 0.6), 0, -0.045, 0.05);
    legs.push({ hip, knee, ankle });
  }
  root.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  root.scale.setScalar(1.18);
  Object.assign(P.k, { pelvis, spine, neck, head, arms, legs });
  P.style = i % 3;
  return P;
}

function pose(P, q, t, k) {
  const [x, y, dir, spd, ph, kick, cel, dive] = q;
  const K = P.k;
  if (!P.detailed) {
    P.body.position.y = cel > 0 ? Math.abs(Math.sin(t * 9 + k)) * 0.35 : Math.abs(Math.sin(ph)) * 0.06 * Math.min(1, spd / 7);
    P.body.rotation.z = dive ? dive * 1.25 : 0;
    return;
  }
  const run = Math.min(1, spd / 7.5), walk = Math.min(1, spd / 2);
  const amp = 0.25 * walk + 0.6 * run;
  const s1 = Math.sin(ph), c1 = Math.cos(ph);
  // reset
  K.pelvis.position.set(0, 0.97 - 0.05 * run + Math.abs(s1) * 0.05 * run, 0);
  K.pelvis.rotation.set(0, -s1 * 0.12 * run, 0);
  K.spine.rotation.set(0.05 + 0.22 * run, s1 * 0.22 * run, 0);
  K.neck.rotation.set(-0.15 * run, -s1 * 0.1 * run, 0);
  K.head.rotation.set(0, 0, 0);
  for (let j = 0; j < 2; j++) {
    const sg = j ? -1 : 1, ph2 = j ? ph + Math.PI : ph;
    const L = K.legs[j], A = K.arms[j];
    const sw = Math.sin(ph2), cw = Math.cos(ph2);
    L.hip.rotation.set(-sw * amp - 0.05 * run, 0, sg * -0.04);
    L.knee.rotation.set(0.15 * walk + (0.3 + 1.25 * run) * Math.max(0, cw) * walk, 0, 0);
    L.ankle.rotation.set(-0.2 * Math.max(0, -sw) * run, 0, 0);
    A.sho.rotation.set(sw * (0.25 * walk + 0.55 * run), 0, sg * -(0.12 + 0.1 * run));
    A.elb.rotation.set(-(0.35 + 1.1 * run), 0, 0);
  }
  // breathing when idle
  if (spd < 0.5) { K.spine.rotation.x = 0.04 + Math.sin(t * 2 + k) * 0.015; for (const A of K.arms) A.elb.rotation.x = -0.25; }
  if (kick > 0) {
    const u = kick, L = K.legs[1], Pl = K.legs[0];
    if (u < 0.45) { const v = u / 0.45; L.hip.rotation.x = 0.7 * v; L.knee.rotation.x = 1.7 * v; }
    else { const v = Math.min(1, (u - 0.45) / 0.35); L.hip.rotation.x = 0.7 - 2.1 * v; L.knee.rotation.x = 1.7 * (1 - v) + 0.1; }
    Pl.knee.rotation.x = 0.35; Pl.hip.rotation.x = -0.15;
    K.arms[0].sho.rotation.set(-0.3, 0, 0.9); K.arms[1].sho.rotation.set(0.4, 0, -0.7);
    K.spine.rotation.x = -0.12 + 0.3 * Math.max(0, u - 0.45);
    K.spine.rotation.y = 0.25 * (1 - u);
  }
  if (cel > 0) {
    const b = Math.abs(Math.sin(t * 8 + k));
    K.pelvis.position.y = 0.97 + b * 0.25;
    for (const L of K.legs) { L.hip.rotation.x = -0.5 * (1 - b); L.knee.rotation.x = 1.0 * (1 - b); }
    if (P.style === 0) { K.arms[0].sho.rotation.set(-0.2, 0, -2.7); K.arms[1].sho.rotation.set(-0.2, 0, 2.7); K.arms[0].elb.rotation.x = -0.3; K.arms[1].elb.rotation.x = -0.3; }
    else if (P.style === 1) { K.arms[0].sho.rotation.set(-2.8 + 0.4 * b, 0, -0.2); K.arms[0].elb.rotation.x = -1.2; K.arms[1].sho.rotation.set(0.3, 0, 0.2); }
    else { K.arms[0].sho.rotation.set(0, 0, -1.5); K.arms[1].sho.rotation.set(0, 0, 1.5); K.arms[0].elb.rotation.x = 0; K.arms[1].elb.rotation.x = 0; K.spine.rotation.z = Math.sin(t * 3 + k) * 0.25; }
    K.neck.rotation.x = -0.35;
  }
  if (dive) {
    K.pelvis.position.y = 0.55;
    K.pelvis.rotation.z = dive * 1.3;
    K.spine.rotation.set(0, 0, dive * 0.15);
    K.arms[0].sho.rotation.set(0, 0, -2.9); K.arms[1].sho.rotation.set(0, 0, 2.9);
    K.arms[0].elb.rotation.x = 0; K.arms[1].elb.rotation.x = 0;
    for (const L of K.legs) { L.hip.rotation.x = 0.1; L.knee.rotation.x = 0.3; }
  }
}

function ballTexture() {
  return canvasTex(1024, 512, (g, w, h) => {
    g.fillStyle = '#fbfbfb'; g.fillRect(0, 0, w, h);
    const pts = [[128, 110], [384, 110], [640, 110], [896, 110], [0, 380], [256, 380], [512, 380], [768, 380], [1024, 380], [256, 250], [768, 250], [0, 250], [512, 250]];
    for (const [x, y] of pts) {
      g.beginPath(); for (let k = 0; k < 5; k++) { const a = k * 1.2566 - 1.57; g.lineTo(x + 46 * Math.cos(a), y + 46 * Math.sin(a)); }
      g.closePath(); g.fillStyle = '#16161c'; g.fill(); g.lineWidth = 4; g.strokeStyle = '#d33'; g.stroke();
    }
    g.strokeStyle = 'rgba(0,0,0,0.25)'; g.lineWidth = 2;
    for (let y = 0; y < h; y += 64) { g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke(); }
  });
}

// ------------------------------------------------------------------ post-processing
const GradeShader = {
  uniforms: { tDiffuse: { value: null }, vig: { value: 0.35 }, sat: { value: 1.12 }, warm: { value: 0.02 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float vig, sat, warm; varying vec2 vUv;
    void main(){ vec4 c = texture2D(tDiffuse, vUv);
      float l = dot(c.rgb, vec3(0.2126,0.7152,0.0722));
      c.rgb = mix(vec3(l), c.rgb, sat);
      c.rgb += vec3(warm, warm*0.3, -warm);
      vec2 d = vUv - 0.5; c.rgb *= 1.0 - vig * dot(d*vec2(1.0,0.8), d*vec2(1.0,0.8)) * 1.6;
      gl_FragColor = c; }`,
};

// ------------------------------------------------------------------ setup
window.setup = async (style) => {
  GRAY = style === 'graybox';
  if (GRAY) style = 'pro';
  STYLE = style;
  const pro = style === 'pro' || style === 'night', night = style === 'night';
  renderer.shadowMap.enabled = style !== 'proto' && style !== 'empty';
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMappingExposure = night ? 1.0 : pro ? 0.95 : 1.0;
  scene.background = new THREE.Color(night ? 0x060914 : pro ? 0x9ec9f0 : style === 'basic' ? 0x2a2f3a : 0x1c1f26);
  if (pro) {
    const tex = await new RGBELoader().loadAsync(night ? 'assets/dikhololo_night.hdr' : 'assets/kloofendal_48d_partly_cloudy_puresky.hdr');
    tex.mapping = THREE.EquirectangularReflectionMapping;
    scene.environment = tex; scene.environmentIntensity = night ? 0.35 : 0.85;
    scene.background = tex; scene.backgroundIntensity = night ? 0.5 : 1.0; scene.backgroundBlurriness = night ? 0.0 : 0.02;
    scene.fog = new THREE.Fog(night ? 0x0a0f1c : 0xb8d2ea, 220, 700);
  }
  const pmat = new THREE.MeshStandardMaterial({ map: pitchTexture(style), roughness: 0.9 });
  if (pro) { pmat.bumpMap = grassBump(); pmat.bumpScale = 0.6; }
  const pitch = new THREE.Mesh(new THREE.PlaneGeometry(PW + 8, PH + 8), pmat);
  pitch.rotation.x = -Math.PI / 2; pitch.receiveShadow = true; scene.add(pitch);
  const around = new THREE.Mesh(new THREE.PlaneGeometry(400, 300), new THREE.MeshStandardMaterial({ color: pro ? 0x2c6e31 : 0x23262e, roughness: 1 }));
  around.rotation.x = -Math.PI / 2; around.position.y = -0.02; around.receiveShadow = true; scene.add(around);
  if (style !== 'empty') { scene.add(goal(0)); scene.add(goal(1)); }
  if (pro) scene.add(stadium(night));
  const hemi = new THREE.HemisphereLight(night ? 0x8aa0ff : 0xdbe9ff, night ? 0x0a120a : 0x3a5a2a, night ? 0.35 : pro ? 0.25 : 1.4);
  scene.add(hemi);
  sun = new THREE.DirectionalLight(night ? 0xfff2dd : 0xfff1dc, night ? 2.2 : pro ? 3.2 : 1.6);
  sun.castShadow = renderer.shadowMap.enabled;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.bias = -0.0003; sun.shadow.normalBias = 0.02; sun.shadow.radius = 2;
  sun.userData.off = night ? new THREE.Vector3(-8, 80, 12) : new THREE.Vector3(-40, 75, 45);
  scene.add(sun); scene.add(sun.target);
  if (night) {
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
      const sp = new THREE.SpotLight(0xfff0d8, 2200, 260, 0.55, 0.6, 1.6);
      sp.position.set(sx * 80, 47, sz * 62); sp.target.position.set(sx * 15, 0, sz * 8); scene.add(sp); scene.add(sp.target);
    }
  }
  if (GRAY) {
    scene.overrideMaterial = new THREE.MeshStandardMaterial({ color: 0xc9ccd1, roughness: 0.85 });
    scene.background = new THREE.Color(0xa9c4e0); scene.fog = null; fans = null;
  }
  if (style !== 'empty') {
    for (const tm of [0, 1]) for (let i = 0; i < 6; i++) { const p = makePlayer(tm, i, style !== 'proto'); players.push(p); scene.add(p.root); }
    ball = new THREE.Mesh(new THREE.SphereGeometry(0.22, 32, 24), new THREE.MeshStandardMaterial({ map: ballTexture(), roughness: 0.35 }));
    ball.castShadow = true; scene.add(ball);
    ballShadow = new THREE.Mesh(new THREE.CircleGeometry(0.24, 20), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.35, depthWrite: false }));
    ballShadow.rotation.x = -Math.PI / 2; ballShadow.position.y = 0.02; scene.add(ballShadow);
    marker = new THREE.Group();
    const cone = new THREE.Mesh(new THREE.ConeGeometry(0.3, 0.5, 3), new THREE.MeshBasicMaterial({ color: 0xffe12a }));
    cone.rotation.x = Math.PI; cone.position.y = 2.95; marker.add(cone);
    const ringM = new THREE.Mesh(new THREE.RingGeometry(0.62, 0.78, 40), new THREE.MeshBasicMaterial({ color: 0xffe12a, transparent: true, opacity: 0.85, side: THREE.DoubleSide }));
    ringM.rotation.x = -Math.PI / 2; ringM.position.y = 0.04; marker.add(ringM);
    marker.visible = false; scene.add(marker);
    const N = 6000, pos = new Float32Array(N * 6);
    rain = new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(pos, 3)),
      new THREE.LineBasicMaterial({ color: 0xaac4ff, transparent: true, opacity: 0.45 }));
    rain.visible = false; rain.frustumCulled = false; scene.add(rain);
  }
  if (style !== 'empty' && style !== 'proto') {
    const rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 });
    composer = new EffectComposer(renderer, rt);
    composer.addPass(new RenderPass(scene, camera));
    if (night && !GRAY) composer.addPass(new UnrealBloomPass(new THREE.Vector2(W / 2, H / 2), night ? 0.32 : 0.16, 0.45, night ? 0.92 : 0.96));
    const grade = new ShaderPass(GradeShader);
    grade.uniforms.vig.value = pro ? 0.4 : 0.25; grade.uniforms.sat.value = GRAY ? 1.0 : pro ? 1.12 : 1.05; grade.uniforms.warm.value = night ? -0.01 : pro ? 0.015 : 0;
    composer.addPass(new OutputPass());
    composer.addPass(grade);
  }
  return true;
};

// ------------------------------------------------------------------ frame
const v = new THREE.Vector3(), M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), S3 = new THREE.Vector3(), E = new THREE.Euler();
function project(x, y, z) { v.set(x, y, z).project(camera); return [Math.round((v.x + 1) / 2 * W), Math.round((1 - v.y) / 2 * H), v.z < 1 ? 1 : 0]; }

window.renderFrame = (s) => {
  const c = s.cam;
  camera.position.set(X(c.p[0]), c.p[1], Z(c.p[2]));
  camera.lookAt(X(c.l[0]), c.l[1], Z(c.l[2]));
  camera.fov = c.fov; camera.updateProjectionMatrix();
  if (sun) {   // keep the shadow map tight around what the camera looks at
    const tx = Math.max(-PW / 2, Math.min(PW / 2, X(c.l[0]))), tz = Math.max(-PH / 2, Math.min(PH / 2, Z(c.l[2])));
    const dist = Math.hypot(camera.position.x - tx, camera.position.y, camera.position.z - tz);
    const half = Math.max(22, Math.min(75, dist * 0.55 * Math.tan(c.fov * Math.PI / 360) * 3));
    sun.target.position.set(tx, 0, tz); sun.position.copy(sun.target.position).add(sun.userData.off);
    Object.assign(sun.shadow.camera, { left: -half, right: half, top: half, bottom: -half, near: 10, far: 220 });
    sun.shadow.camera.updateProjectionMatrix();
  }
  const scr = { p: [], b: null };
  if (s.p && players.length) {
    s.p.forEach((q, k) => {
      const [x, y, dir] = q;
      const P = players[k];
      P.root.position.set(X(x), 0, Z(y));
      P.root.rotation.set(0, Math.PI / 2 - dir, 0);
      pose(P, q, s.t, k);
      scr.p.push(project(X(x), 2.35, Z(y)).concat(project(X(x), 0, Z(y)).slice(0, 2)));
    });
    const [bx, by, bz, roll] = s.b;
    ball.position.set(X(bx), 0.22 + bz, Z(by)); ball.rotation.set(roll, roll * 0.3, 0);
    ballShadow.position.set(X(bx), 0.02, Z(by)); ballShadow.visible = !renderer.shadowMap.enabled;
    scr.b = project(X(bx), 0.22 + bz, Z(by));
    if (s.u != null && s.u >= 0) { marker.visible = true; const q = s.p[s.u]; marker.position.set(X(q[0]), 0, Z(q[1])); } else marker.visible = false;
    if (s.rain > 0) {
      rain.visible = true; rain.material.opacity = 0.45 * s.rain;
      const a = rain.geometry.attributes.position.array, r = rng(Math.floor(s.t * 30));
      const cx = X(c.l[0]), cz = Z(c.l[2]);
      for (let i = 0; i < a.length; i += 6) {
        const x = cx + (r() - 0.5) * 120, z = cz + (r() - 0.5) * 90, y = r() * 30;
        a[i] = x; a[i + 1] = y; a[i + 2] = z; a[i + 3] = x - 0.15; a[i + 4] = y - 1.4; a[i + 5] = z + 0.1;
      }
      rain.geometry.attributes.position.needsUpdate = true;
    } else rain.visible = false;
  }
  if (fans) {     // fans bounce and wave more when the game gets exciting
    const hype = s.hype || 0.15;
    const { bodies, heads, meta } = fans;
    for (let i = 0; i < meta.length; i++) {
      const f = meta[i]; if (!f) continue;
      const [x, y, z, ry, sc, phs, fr] = f;
      const jump = Math.max(0, Math.sin(s.t * 6 * fr + phs)) * 0.35 * hype * hype + Math.sin(s.t * 1.3 + phs) * 0.02;
      E.set(0, ry, Math.sin(s.t * 2 * fr + phs) * 0.06 * (0.3 + hype)); Q.setFromEuler(E); S3.set(sc, sc, sc);
      M4.compose(v.set(x, y + jump, z), Q, S3);
      bodies.setMatrixAt(i, M4); heads.setMatrixAt(i, M4);
    }
    bodies.instanceMatrix.needsUpdate = true; heads.instanceMatrix.needsUpdate = true;
  }
  if (adTex) adTex.offset.x = (s.t * 0.04) % 1;
  if (composer) composer.render(); else renderer.render(scene, camera);
  return { img: renderer.domElement.toDataURL('image/jpeg', 0.92), scr };
};
