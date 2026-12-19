// Pixel Strikers 3D: renders one frame from a state sent by the Python simulation.
// window.setup(style) once, then window.renderFrame(state) -> {img, scr}
import * as THREE from './node_modules/three/build/three.module.js';

const W = 1920, H = 1080, PW = 105, PH = 68;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H); renderer.setPixelRatio(1);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(30, W / H, 0.5, 3000);
const X = x => x - PW / 2, Z = y => y - PH / 2;
let GRAY = false, STYLE = null, players = [], ball, ballShadow, marker, rain, crowdTex = [], lights = {};

function canvasTex(w, h, draw, opts = {}) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  if (opts.repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...opts.repeat); }
  return t;
}
function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }

// ------------------------------------------------------------------ pitch
function pitchTexture(style) {
  const k = 32; // px per metre
  return canvasTex(Math.round((PW + 8) * k), Math.round((PH + 8) * k), (g, w, h) => {
    const o = 4 * k;
    const base = style === 'empty' ? '#3aa64a' : style === 'proto' ? '#3c9a48' : '#3f9b45';
    g.fillStyle = base; g.fillRect(0, 0, w, h);
    if (style === 'pro' || style === 'night') {
      for (let j = 0; j < 18; j++) if (j % 2 === 0) { g.fillStyle = '#4aa851'; g.fillRect(o + j * PW * k / 18, 0, PW * k / 18, h); }
      const r = rng(5);
      for (let i = 0; i < 60000; i++) { g.fillStyle = `rgba(${r() < .5 ? '20,60,20' : '120,190,110'},${0.05 + r() * 0.08})`; g.fillRect(r() * w, r() * h, 2 + r() * 3, 2 + r() * 3); }
    }
    if (style === 'empty') return;
    g.strokeStyle = 'rgba(245,250,245,0.95)'; g.lineWidth = 0.14 * k; g.fillStyle = g.strokeStyle;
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
    }
  });
}

function goal(side) {
  const grp = new THREE.Group();
  const white = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.4 });
  const d = side ? 1 : -1, gx = side ? PW : 0;
  const post = new THREE.CylinderGeometry(0.07, 0.07, 2.44, 10);
  for (const yy of [PH / 2 - 3.66, PH / 2 + 3.66]) { const m = new THREE.Mesh(post, white); m.position.set(X(gx), 1.22, Z(yy)); m.castShadow = true; grp.add(m); }
  const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 7.32, 10), white);
  bar.rotation.x = Math.PI / 2; bar.position.set(X(gx), 2.44, 0); bar.castShadow = true; grp.add(bar);
  const net = canvasTex(256, 256, (g, w, h) => { g.strokeStyle = 'rgba(255,255,255,0.85)'; g.lineWidth = 2; for (let i = 0; i <= w; i += 16) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, h); g.stroke(); g.beginPath(); g.moveTo(0, i); g.lineTo(w, i); g.stroke(); } }, { repeat: [6, 2] });
  const nm = new THREE.MeshBasicMaterial({ map: net, transparent: true, side: THREE.DoubleSide, depthWrite: false });
  if (GRAY) return grp;
  const back = new THREE.Mesh(new THREE.PlaneGeometry(7.32, 2.44), nm); back.rotation.y = Math.PI / 2; back.position.set(X(gx + d * 2.2), 1.22, 0); grp.add(back);
  const top = new THREE.Mesh(new THREE.PlaneGeometry(2.2, 7.32), nm); top.rotation.x = -Math.PI / 2; top.position.set(X(gx + d * 1.1), 2.44, 0); grp.add(top);
  for (const s of [-1, 1]) { const sd = new THREE.Mesh(new THREE.PlaneGeometry(2.2, 2.44), nm); sd.position.set(X(gx + d * 1.1), 1.22, s * 3.66); grp.add(sd); }
  return grp;
}

function crowdTexture(seed) {
  return canvasTex(2048, 512, (g, w, h) => {
    const r = rng(seed);
    g.fillStyle = '#23262f'; g.fillRect(0, 0, w, h);
    const cols = ['#e33b3b', '#2f6fef', '#f2f2f2', '#f5c430', '#2b2b35', '#3fbf6a', '#c04fd0', '#ff8a2a'];
    for (let row = 0; row < 16; row++) {
      const y = 16 + row * 31;
      g.fillStyle = '#2e323d'; g.fillRect(0, y + 14, w, 6);
      for (let x = 6; x < w; x += 15) {
        if (r() < 0.1) continue;
        const c = cols[Math.floor(r() * cols.length)], jy = (r() - 0.5) * 6;
        g.fillStyle = c; g.fillRect(x - 5, y + jy - 2, 10, 14);
        g.fillStyle = ['#f1c7a3', '#c68c5a', '#8a5a36', '#e8b48a'][Math.floor(r() * 4)];
        g.beginPath(); g.arc(x, y + jy - 7, 4.2, 0, 7); g.fill();
        if (r() < 0.12) { g.fillStyle = c; g.fillRect(x + 4, y + jy - 16, 3, 12); }
      }
    }
  }, { repeat: [3, 1] });
}

function stadium(night) {
  const grp = new THREE.Group();
  crowdTex = [crowdTexture(1), crowdTexture(2)];
  const mat = new THREE.MeshStandardMaterial({ map: crowdTex[0], roughness: 1, emissive: 0xffffff, emissiveMap: crowdTex[0], emissiveIntensity: night ? 0.25 : 0.05 });
  lights.crowdMat = mat;
  const mk = (len, depth, rise, x, z, rotY) => {
    const geo = new THREE.PlaneGeometry(len, Math.hypot(depth, rise));
    const m = new THREE.Mesh(geo, mat);
    m.rotation.order = 'YXZ'; m.rotation.y = rotY; m.rotation.x = -Math.atan2(depth, rise);
    m.position.set(x, rise / 2 + 1.2, z); grp.add(m);
    const back = new THREE.Mesh(new THREE.BoxGeometry(len + 30, rise + 14, 1), new THREE.MeshStandardMaterial({ color: night ? 0x151821 : 0x5b6170 }));
    back.rotation.y = rotY; const off = depth / 2 + 0.5;
    back.position.set(x + Math.sin(rotY) * -off * 0 + (rotY === 0 ? 0 : 0), rise / 2 + 6, z); grp.add(back);
    return m;
  };
  const dep = 26, rise = 16, gap = 7;
  const s1 = mk(PW + 30, dep, rise, 0, -(PH / 2 + gap + dep / 2), 0);
  const s2 = mk(PW + 30, dep, rise * 0.55, 0, (PH / 2 + gap + dep / 2), Math.PI); s2.position.y += 3.2;
  const s3 = mk(PH + 20, dep, rise, -(PW / 2 + gap + dep / 2), 0, Math.PI / 2);
  const s4 = mk(PH + 20, dep, rise, (PW / 2 + gap + dep / 2), 0, -Math.PI / 2);
  // remove the odd back boxes, build clean outer walls + roofs instead
  grp.children = grp.children.filter(c => c.material === mat);
  const wallMat = new THREE.MeshStandardMaterial({ color: night ? 0x10131a : 0x4a505e, roughness: 0.9 });
  const roofMat = new THREE.MeshStandardMaterial({ color: night ? 0x0c0e14 : 0x9aa2b0, roughness: 0.6, metalness: 0.3 });
  const ring = [[0, -(PH / 2 + gap + dep), PW + 2 * (gap + dep), 0], [0, PH / 2 + gap + dep, PW + 2 * (gap + dep), 0], [-(PW / 2 + gap + dep), 0, PH + 2 * (gap + dep), 1], [PW / 2 + gap + dep, 0, PH + 2 * (gap + dep), 1]];
  for (const [x, z, len, rot] of ring) {
    if (z > 0) continue;
    const wall = new THREE.Mesh(new THREE.BoxGeometry(rot ? 1 : len, rise + 10, rot ? len : 1), wallMat); wall.position.set(x, (rise + 10) / 2, z); grp.add(wall);
    const roof = new THREE.Mesh(new THREE.BoxGeometry(rot ? 18 : len, 0.8, rot ? len : 18), roofMat);
    roof.position.set(x - (rot ? Math.sign(x) * 8 : 0), rise + 9, z - (rot ? 0 : Math.sign(z) * 8)); grp.add(roof);
  }
  // corner fillers
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    const f = new THREE.Mesh(new THREE.BoxGeometry(gap + dep, rise, gap + dep), wallMat);
    f.position.set(sx * (PW / 2 + (gap + dep) / 2), rise / 2, sz * (PH / 2 + (gap + dep) / 2)); grp.add(f);
  }
  // podium wall under the near stand, with the tunnel opening in the middle
  const zf = PH / 2 + gap, half = (PW + 30) / 2;
  for (const sx of [-1, 1]) {
    const w = new THREE.Mesh(new THREE.BoxGeometry(half - 3, 4.4, 0.6), wallMat); w.position.set(sx * (3 + (half - 3) / 2), 2.2, zf); w.receiveShadow = true; grp.add(w);
  }
  const lintel = new THREE.Mesh(new THREE.BoxGeometry(6, 0.9, 0.6), wallMat); lintel.position.set(0, 3.95, zf); grp.add(lintel);
  const tunMat = new THREE.MeshStandardMaterial({ color: night ? 0x1a1d24 : 0x3a3e46, roughness: 0.8 });
  const tl = 40;
  for (const sx of [-1, 1]) { const w = new THREE.Mesh(new THREE.BoxGeometry(0.4, 3.5, tl), tunMat); w.position.set(sx * 3, 1.75, zf + tl / 2); grp.add(w); }
  const ceil = new THREE.Mesh(new THREE.BoxGeometry(6.4, 0.4, tl), tunMat); ceil.position.set(0, 3.7, zf + tl / 2); grp.add(ceil);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(6, tl), new THREE.MeshStandardMaterial({ color: 0x2a2c30, roughness: 0.5 })); floor.rotation.x = -Math.PI / 2; floor.position.set(0, 0.01, zf + tl / 2); grp.add(floor);
  const endw = new THREE.Mesh(new THREE.BoxGeometry(6, 3.5, 0.4), tunMat); endw.position.set(0, 1.75, zf + tl); grp.add(endw);
  for (let k = 0; k < 6; k++) {
    const strip = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.05, 0.4), new THREE.MeshBasicMaterial({ color: 0xffffff })); strip.position.set(0, 3.48, zf + 4 + k * 6); grp.add(strip);
    if (k % 2 === 0) { const pl = new THREE.PointLight(0xfff3e0, 18, 14, 1.5); pl.position.set(0, 3.1, zf + 4 + k * 6); grp.add(pl); }
  }
  // advertising boards
  const adTex = canvasTex(2048, 64, (g, w, h) => {
    g.fillStyle = '#121a4a'; g.fillRect(0, 0, w, h);
    g.font = 'bold 40px sans-serif'; g.textBaseline = 'middle';
    const words = ['PIXEL STRIKERS', 'MADE WITH AI', 'PLAY  CREATE  SCORE'];
    for (let i = 0, x = 20; x < w; i++, x += 360) { g.fillStyle = i % 2 ? '#ffd23c' : '#ffffff'; g.fillText(words[i % 3], x, h / 2); }
  }, { repeat: [2, 1] });
  const adMat = new THREE.MeshStandardMaterial({ map: adTex, emissive: 0xffffff, emissiveMap: adTex, emissiveIntensity: 0.6 });
  for (const [x, z, len, rot] of [[0, -(PH / 2 + 3.5), PW + 6, 0], [-(PW + 6) / 4 - 2.5, PH / 2 + 3.5, (PW + 6) / 2 - 5, 0], [(PW + 6) / 4 + 2.5, PH / 2 + 3.5, (PW + 6) / 2 - 5, 0]]) {
    const b = new THREE.Mesh(new THREE.BoxGeometry(len, 0.9, 0.15), adMat); b.position.set(x, 0.45, z); grp.add(b);
  }
  // floodlight towers
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    const tx = sx * (PW / 2 + gap + dep + 2), tz = sz * (PH / 2 + gap + dep + 2);
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.6, 0.9, 44, 8), wallMat); pole.position.set(tx, 22, tz); grp.add(pole);
    const panel = new THREE.Mesh(new THREE.BoxGeometry(8, 5, 1), new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff4d6, emissiveIntensity: night ? 3 : 0.8 }));
    panel.position.set(tx, 45, tz); panel.lookAt(0, 0, 0); grp.add(panel);
  }
  return grp;
}

// ------------------------------------------------------------------ players
const SKIN = [0xf1c7a3, 0xc68c5a, 0x8a5a36, 0xe8b48a, 0xd9a27a];
const HAIR = [0x1d1a17, 0x4a2c16, 0x101010, 0xc9a050, 0x2a1a10];
function numberTex(n, col) {
  return canvasTex(128, 128, (g) => { g.fillStyle = col; g.fillRect(0, 0, 128, 128); g.fillStyle = '#fff'; g.font = 'bold 92px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(String(n), 64, 70); });
}
function makePlayer(team, i, detailed) {
  const kit = team === 0 ? (i === 0 ? 0x22c47a : 0x2f6fef) : (i === 0 ? 0xf5b021 : 0xe23440);
  const shorts = team === 0 ? 0xffffff : 0x1a1a1f;
  const M = (c, r = 0.7) => detailed ? new THREE.MeshStandardMaterial({ color: c, roughness: r }) : new THREE.MeshLambertMaterial({ color: c });
  const root = new THREE.Group(), body = new THREE.Group(); root.add(body);
  const skin = M(SKIN[(i * 3 + team * 2) % 5], 0.6);
  const parts = {};
  if (!detailed) {
    const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.42, 1.0, 4, 10), M(kit)); torso.position.y = 0.95; body.add(torso);
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.3, 10, 8), skin); head.position.y = 2.0; body.add(head);
    root.traverse(o => { if (o.isMesh) o.castShadow = true; });
    root.scale.setScalar(1.2);
    return { root, body, parts, detailed };
  }
  const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.27, 0.45, 4, 12), M(kit)); torso.position.y = 1.32; torso.scale.set(1.15, 1, 0.8); body.add(torso);
  const num = new THREE.Mesh(new THREE.PlaneGeometry(0.34, 0.34), new THREE.MeshBasicMaterial({ map: numberTex([1, 4, 5, 8, 9, 11][i], '#' + kit.toString(16).padStart(6, '0')) }));
  num.position.set(0, 1.38, -0.225); num.rotation.y = Math.PI; body.add(num);
  const hips = new THREE.Mesh(new THREE.CylinderGeometry(0.27, 0.25, 0.3, 12), M(shorts)); hips.position.y = 0.92; hips.scale.z = 0.8; body.add(hips);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.15, 14, 10), skin); head.position.y = 1.86; body.add(head);
  const hair = new THREE.Mesh(new THREE.SphereGeometry(0.155, 14, 10, 0, Math.PI * 2, 0, Math.PI * 0.55), M(HAIR[(i + team * 3) % 5], 0.9)); hair.position.y = 1.88; body.add(hair);
  const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.07, 0.1, 8), skin); neck.position.y = 1.72; body.add(neck);
  const limb = (r, len, mat, px, py) => {
    const pivot = new THREE.Group(); pivot.position.set(px, py, 0);
    const m = new THREE.Mesh(new THREE.CapsuleGeometry(r, len, 4, 8), mat); m.position.y = -len / 2 - r * 0.5; pivot.add(m); body.add(pivot); return pivot;
  };
  const sock = M(team === 0 ? 0x2f6fef : 0xe23440);
  parts.legL = limb(0.09, 0.62, skin, -0.13, 0.86); parts.legR = limb(0.09, 0.62, skin, 0.13, 0.86);
  for (const lg of [parts.legL, parts.legR]) {
    const s = new THREE.Mesh(new THREE.CapsuleGeometry(0.095, 0.3, 4, 8), sock); s.position.y = -0.62; lg.add(s);
    const boot = new THREE.Mesh(new THREE.BoxGeometry(0.13, 0.09, 0.28), M(0x111111, 0.4)); boot.position.set(0, -0.86, 0.06); lg.add(boot);
  }
  parts.armL = limb(0.065, 0.5, M(kit), -0.36, 1.58); parts.armR = limb(0.065, 0.5, M(kit), 0.36, 1.58);
  for (const a of [parts.armL, parts.armR]) { const hnd = new THREE.Mesh(new THREE.SphereGeometry(0.07, 8, 6), skin); hnd.position.y = -0.66; a.add(hnd); }
  root.traverse(o => { if (o.isMesh) o.castShadow = true; });
  root.scale.setScalar(1.25);
  return { root, body, parts, detailed };
}

function ballTexture() {
  return canvasTex(512, 256, (g, w, h) => {
    g.fillStyle = '#fafafa'; g.fillRect(0, 0, w, h); g.fillStyle = '#151515';
    const pts = [[64, 64], [192, 64], [320, 64], [448, 64], [0, 192], [128, 192], [256, 192], [384, 192], [512, 192], [128, 128], [384, 128]];
    for (const [x, y] of pts) { g.beginPath(); for (let k = 0; k < 5; k++) { const a = k * 1.2566 - 1.57; g.lineTo(x + 26 * Math.cos(a), y + 26 * Math.sin(a)); } g.fill(); }
  });
}

// ------------------------------------------------------------------ setup
window.setup = (style) => {
  GRAY = style === 'graybox';
  if (GRAY) style = 'pro';
  STYLE = style;
  const pro = style === 'pro' || style === 'night', night = style === 'night';
  renderer.shadowMap.enabled = style !== 'proto' && style !== 'empty';
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMappingExposure = night ? 1.15 : 1.0;
  scene.background = new THREE.Color(night ? 0x060914 : pro ? 0x9ec9f0 : style === 'basic' ? 0x2a2f3a : 0x1c1f26);
  if (pro && !night) scene.fog = new THREE.Fog(0x9ec9f0, 260, 600);
  if (night) scene.fog = new THREE.Fog(0x060914, 200, 500);
  const pitch = new THREE.Mesh(new THREE.PlaneGeometry(PW + 8, PH + 8), new THREE.MeshStandardMaterial({ map: pitchTexture(style), roughness: 0.95 }));
  pitch.rotation.x = -Math.PI / 2; pitch.receiveShadow = true; scene.add(pitch);
  const around = new THREE.Mesh(new THREE.PlaneGeometry(400, 300), new THREE.MeshStandardMaterial({ color: pro ? 0x2f7a35 : 0x23262e, roughness: 1 }));
  around.rotation.x = -Math.PI / 2; around.position.y = -0.02; around.receiveShadow = true; scene.add(around);
  if (style !== 'empty') { scene.add(goal(0)); scene.add(goal(1)); }
  if (pro) scene.add(stadium(night));
  const hemi = new THREE.HemisphereLight(night ? 0x8aa0ff : 0xdbe9ff, night ? 0x0a120a : 0x3a5a2a, night ? 0.55 : pro ? 1.0 : 1.4);
  scene.add(hemi);
  const sun = new THREE.DirectionalLight(night ? 0xfff2dd : 0xfff6e8, night ? 2.4 : pro ? 2.6 : 1.6);
  sun.position.set(night ? -10 : -35, 90, night ? 10 : 45);
  sun.castShadow = renderer.shadowMap.enabled;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -70, right: 70, top: 50, bottom: -50, near: 10, far: 200 });
  sun.shadow.bias = -0.0005; sun.shadow.radius = 3;
  scene.add(sun);
  if (night) for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    const pl = new THREE.PointLight(0xfff0d0, 900, 160, 1.6); pl.position.set(sx * 60, 40, sz * 45); scene.add(pl);
  }
  if (GRAY) {
    scene.overrideMaterial = new THREE.MeshStandardMaterial({ color: 0xc9ccd1, roughness: 0.85 });
    scene.background = new THREE.Color(0xa9c4e0); scene.fog = null;
  }
  if (style !== 'empty') {
    for (const tm of [0, 1]) for (let i = 0; i < 6; i++) { const p = makePlayer(tm, i, pro || style === 'basic'); players.push(p); scene.add(p.root); }
    const br = 0.3;
    ball = new THREE.Mesh(new THREE.SphereGeometry(br, 24, 16), new THREE.MeshStandardMaterial({ map: ballTexture(), roughness: 0.4 }));
    ball.castShadow = true; scene.add(ball);
    ballShadow = new THREE.Mesh(new THREE.CircleGeometry(0.32, 20), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.35, depthWrite: false }));
    ballShadow.rotation.x = -Math.PI / 2; ballShadow.position.y = 0.02; scene.add(ballShadow);
    marker = new THREE.Group();
    const cone = new THREE.Mesh(new THREE.ConeGeometry(0.35, 0.6, 3), new THREE.MeshBasicMaterial({ color: 0xffe12a }));
    cone.rotation.x = Math.PI; cone.position.y = 3.0; marker.add(cone);
    const ringM = new THREE.Mesh(new THREE.RingGeometry(0.7, 0.9, 32), new THREE.MeshBasicMaterial({ color: 0xffe12a, transparent: true, opacity: 0.9, side: THREE.DoubleSide }));
    ringM.rotation.x = -Math.PI / 2; ringM.position.y = 0.04; marker.add(ringM);
    marker.visible = false; scene.add(marker);
    const N = 5000, pos = new Float32Array(N * 6);
    rain = new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(pos, 3)),
      new THREE.LineBasicMaterial({ color: 0xaac4ff, transparent: true, opacity: 0.45 }));
    rain.visible = false; rain.frustumCulled = false; scene.add(rain);
  }
  return true;
};

// ------------------------------------------------------------------ frame
const v = new THREE.Vector3();
function project(x, y, z) { v.set(x, y, z).project(camera); return [Math.round((v.x + 1) / 2 * W), Math.round((1 - v.y) / 2 * H), v.z < 1 ? 1 : 0]; }

window.renderFrame = (s) => {
  const c = s.cam;
  camera.position.set(X(c.p[0]), c.p[1], Z(c.p[2]));
  camera.lookAt(X(c.l[0]), c.l[1], Z(c.l[2]));
  camera.fov = c.fov; camera.updateProjectionMatrix();
  const scr = { p: [], b: null };
  if (s.p && players.length) {
    s.p.forEach((q, k) => {
      const [x, y, dir, spd, ph, kick, cel, dive] = q;
      const P = players[k];
      P.root.position.set(X(x), 0, Z(y));
      P.root.rotation.set(0, Math.PI / 2 - dir, 0);
      const run = Math.min(1, spd / 7);
      P.body.position.y = cel > 0 ? Math.abs(Math.sin(s.t * 9 + k)) * 0.35 : Math.abs(Math.sin(ph)) * 0.06 * run;
      P.body.rotation.x = 0.12 * run;
      P.body.rotation.z = dive ? dive * 1.25 : 0;
      if (dive) P.body.position.y = 0.5;
      if (P.parts.legL) {
        const sw = Math.sin(ph) * 0.9 * run;
        P.parts.legL.rotation.x = sw; P.parts.legR.rotation.x = -sw;
        if (kick > 0) P.parts.legR.rotation.x = -1.6 * Math.sin(kick * Math.PI);
        P.parts.armL.rotation.x = -sw * 0.8; P.parts.armR.rotation.x = sw * 0.8;
        P.parts.armL.rotation.z = -0.15; P.parts.armR.rotation.z = 0.15;
        if (cel > 0) { P.parts.armL.rotation.set(0, 0, -2.7); P.parts.armR.rotation.set(0, 0, 2.7); }
        if (dive) { P.parts.armL.rotation.set(0, 0, -2.9); P.parts.armR.rotation.set(0, 0, 2.9); }
      }
      scr.p.push(project(X(x), 2.25, Z(y)).concat(project(X(x), 0, Z(y)).slice(0, 2)));
    });
    const [bx, by, bz, roll] = s.b;
    ball.position.set(X(bx), 0.3 + bz, Z(by)); ball.rotation.set(roll, roll * 0.3, 0);
    ballShadow.position.set(X(bx), 0.02, Z(by)); ballShadow.visible = !renderer.shadowMap.enabled;
    scr.b = project(X(bx), 0.3 + bz, Z(by));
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
  if (lights.crowdMat) {
    const k = Math.floor(s.t * 5) % 2;
    lights.crowdMat.map = crowdTex[k]; lights.crowdMat.emissiveMap = crowdTex[k];
    crowdTex[k].offset.y = (s.hype || 0) * 0.006 * Math.sin(s.t * 20);
  }
  renderer.render(scene, camera);
  return { img: renderer.domElement.toDataURL('image/jpeg', 0.92), scr };
};
