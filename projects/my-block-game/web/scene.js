// BLOCKLANDS 3D: renders one frame from a state sent by the Python scenes.
// window.setup(style) once (async), then window.renderFrame(state) -> {img, scr}
// style = {look: void|flat|gray|pro|cave|dusk, world: "worlds/x.json"}
import * as THREE from 'three';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const W = 1920, H = 1080;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H); renderer.setPixelRatio(1);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(50, W / H, 0.1, 1200);
let LOOK = 'pro', PRO = true, composer = null, sun = null, hemi = null, sky = null, clouds = null, water = null, waterTex = null;
let world = null, meshes = {}, base = {}, player = null, mobs = [], fxMesh = null, plights = [], lantern = null, voidCube = null, lavaTex = [];
let titan = null, gloops = [], rocks = [];

function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
function canvasTex(w, h, draw, opts = {}) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = opts.linear ? THREE.NoColorSpace : THREE.SRGBColorSpace; t.anisotropy = 4;
  if (opts.nearest) { t.magFilter = THREE.NearestFilter; }
  if (opts.repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...opts.repeat); }
  return t;
}

// ------------------------------------------------------------------ block textures (soft, painted, bevelled)
const T = { AIR: 0, GRASS: 1, DIRT: 2, STONE: 3, SAND: 4, LOG: 5, LEAVES: 6, PLANKS: 7, SNOW: 8, CRYSTAL: 9, LAVA: 10, DARK: 11, COBBLE: 12, GLASS: 13, BRICK: 14, GOLD: 15, TORCH: 16, FLOWER_R: 17, FLOWER_Y: 18, TABLE: 19 };
const FLAT = { 1: [0x5fbf3f, 0x86593a], 2: [0x86593a], 3: [0x8a8f96], 4: [0xe3d391], 5: [0x6b4a2b, 0xa98250], 6: [0x3c9a36], 7: [0xc28d52], 8: [0xf2f6ff], 9: [0x56e0f0],
  10: [0xff6a1a], 11: [0x4b4f59], 12: [0x7d8189], 13: [0xbfe6ff], 14: [0xb0503c], 15: [0xf2c536], 19: [0xc28d52, 0x8a5a30] };
const hx = c => '#' + c.toString(16).padStart(6, '0');
function shade(g, w, h, r, base, blots, seed) {
  g.fillStyle = base; g.fillRect(0, 0, w, h);
  const R = rng(seed);
  for (let i = 0; i < blots; i++) {
    const x = R() * w, y = R() * h, rr = 6 + R() * 22;
    const gr = g.createRadialGradient(x, y, 0, x, y, rr);
    const l = R() < 0.5 ? '255,255,255' : '0,0,0';
    gr.addColorStop(0, `rgba(${l},${0.05 + R() * 0.08})`); gr.addColorStop(1, `rgba(${l},0)`);
    g.fillStyle = gr; g.fillRect(x - rr, y - rr, rr * 2, rr * 2);
  }
}
function bevel(g, w, h, k = 1) {
  const e = 12;
  const grd = (x0, y0, x1, y1, a) => { const gr = g.createLinearGradient(x0, y0, x1, y1); gr.addColorStop(0, `rgba(${a > 0 ? '255,255,255' : '0,0,0'},${Math.abs(a) * k})`); gr.addColorStop(1, 'rgba(0,0,0,0)'); return gr; };
  g.fillStyle = grd(0, 0, 0, e, 0.28); g.fillRect(0, 0, w, e);
  g.fillStyle = grd(0, 0, e, 0, 0.18); g.fillRect(0, 0, e, h);
  g.fillStyle = grd(0, h, 0, h - e, -0.32); g.fillRect(0, h - e, w, e);
  g.fillStyle = grd(w, 0, w - e, 0, -0.24); g.fillRect(w - e, 0, e, h);
  g.strokeStyle = 'rgba(0,0,0,0.25)'; g.lineWidth = 2; g.strokeRect(1, 1, w - 2, h - 2);
}
function blockTex(kind) {
  return canvasTex(128, 128, (g, w, h) => {
    const S = (b, n, s) => shade(g, w, h, 0, b, n, s);
    if (kind === 'grass_top') { S('#74c94e', 40, 1); for (let i = 0, R = rng(2); i < 60; i++) { g.fillStyle = `rgba(150,220,90,${0.25 * R()})`; g.beginPath(); g.ellipse(R() * w, R() * h, 2 + R() * 3, 6 + R() * 6, R() * 3, 0, 7); g.fill(); } }
    else if (kind === 'grass_side') {
      S('#8a5b3b', 30, 3);
      for (let i = 0, R = rng(4); i < 14; i++) { g.fillStyle = 'rgba(60,35,20,0.35)'; g.beginPath(); g.ellipse(R() * w, 50 + R() * 78, 4 + R() * 4, 3 + R() * 3, 0, 0, 7); g.fill(); }
      g.fillStyle = '#6cc247'; g.beginPath(); g.moveTo(0, 0); g.lineTo(w, 0);
      for (let x = w; x >= 0; x -= 8) g.lineTo(x, 34 + 9 * Math.sin(x * 0.19) + 5 * Math.sin(x * 0.53 + 1));
      g.closePath(); g.fill();
      g.fillStyle = 'rgba(255,255,255,0.12)'; g.fillRect(0, 0, w, 10);
    }
    else if (kind === 'dirt') { S('#8a5b3b', 30, 3); for (let i = 0, R = rng(5); i < 18; i++) { g.fillStyle = 'rgba(60,35,20,0.35)'; g.beginPath(); g.ellipse(R() * w, R() * h, 4 + R() * 4, 3 + R() * 3, 0, 0, 7); g.fill(); } }
    else if (kind === 'stone' || kind === 'dark') {
      S(kind === 'stone' ? '#8d939b' : '#50545e', 40, 6);
      g.strokeStyle = 'rgba(40,42,48,0.35)'; g.lineWidth = 2.5; const R = rng(kind === 'stone' ? 7 : 8);
      for (let i = 0; i < 4; i++) { g.beginPath(); let x = R() * w, y = R() * h; g.moveTo(x, y); for (let j = 0; j < 4; j++) { x += (R() - 0.5) * 50; y += (R() - 0.5) * 50; g.lineTo(x, y); } g.stroke(); }
    }
    else if (kind === 'cobble') {
      S('#6f747c', 10, 9); const R = rng(10);
      for (let i = 0; i < 16; i++) { const x = (i % 4) * 32 + 16 + (R() - 0.5) * 8, y = Math.floor(i / 4) * 32 + 16 + (R() - 0.5) * 8; const v = 120 + R() * 40;
        g.fillStyle = `rgb(${v},${v + 3},${v + 8})`; g.beginPath(); g.ellipse(x, y, 13 + R() * 3, 11 + R() * 3, R(), 0, 7); g.fill();
        g.fillStyle = 'rgba(255,255,255,0.15)'; g.beginPath(); g.ellipse(x - 3, y - 4, 7, 4, 0, 0, 7); g.fill(); }
    }
    else if (kind === 'sand') { S('#e6d699', 50, 11); }
    else if (kind === 'snow') { S('#f4f7ff', 30, 12); g.fillStyle = 'rgba(160,190,230,0.25)'; g.fillRect(0, h - 30, w, 30); }
    else if (kind === 'log_side') { S('#6d4a2c', 10, 13); for (let x = 6; x < w; x += 14) { g.fillStyle = 'rgba(40,25,12,0.45)'; g.fillRect(x + Math.sin(x) * 3, 0, 4, h); } }
    else if (kind === 'log_top') { S('#b48a55', 10, 14); g.strokeStyle = 'rgba(110,75,40,0.6)'; g.lineWidth = 3; for (let r = 10; r < 60; r += 12) { g.beginPath(); g.arc(64, 64, r, 0, 7); g.stroke(); } g.strokeStyle = '#6d4a2c'; g.lineWidth = 10; g.strokeRect(5, 5, w - 10, h - 10); }
    else if (kind === 'leaves') { S('#3a9437', 10, 15); const R = rng(16); for (let i = 0; i < 40; i++) { g.fillStyle = `rgba(${R() < 0.5 ? '120,200,90' : '20,80,30'},0.45)`; g.beginPath(); g.ellipse(R() * w, R() * h, 6 + R() * 8, 4 + R() * 5, R() * 3, 0, 7); g.fill(); } }
    else if (kind === 'planks') { S('#c48f55', 20, 17); for (let y = 0; y < h; y += 32) { g.fillStyle = 'rgba(90,55,25,0.55)'; g.fillRect(0, y, w, 3); const o = (y / 32 % 2) * 48 + 24; g.fillRect(o, y, 3, 32); g.fillRect(o + 64, y, 3, 32); } }
    else if (kind === 'brick') { S('#b4553f', 10, 18); g.fillStyle = 'rgba(230,220,200,0.7)'; for (let y = 0; y < h; y += 32) { g.fillRect(0, y, w, 4); const o = (y / 32 % 2) * 32; for (let x = o; x < w; x += 64) g.fillRect(x, y, 4, 32); } }
    else if (kind === 'crystal') {
      S('#5a5f6a', 30, 19); const R = rng(20);
      for (let i = 0; i < 5; i++) { const x = 20 + R() * 88, y = 20 + R() * 88, s = 9 + R() * 9; g.fillStyle = i % 2 ? '#7ff6ff' : '#c08bff'; g.beginPath(); g.moveTo(x, y - s * 1.4); g.lineTo(x + s, y); g.lineTo(x, y + s * 1.4); g.lineTo(x - s, y); g.closePath(); g.fill(); g.fillStyle = 'rgba(255,255,255,0.7)'; g.beginPath(); g.moveTo(x, y - s * 1.2); g.lineTo(x + s * 0.4, y - s * 0.2); g.lineTo(x, y); g.closePath(); g.fill(); }
    }
    else if (kind === 'crystal_e') {
      g.fillStyle = '#000'; g.fillRect(0, 0, w, h); const R = rng(20);
      for (let i = 0; i < 5; i++) { const x = 20 + R() * 88, y = 20 + R() * 88, s = 9 + R() * 9; g.fillStyle = i % 2 ? '#6ff0ff' : '#b07cff'; g.beginPath(); g.moveTo(x, y - s * 1.4); g.lineTo(x + s, y); g.lineTo(x, y + s * 1.4); g.lineTo(x - s, y); g.closePath(); g.fill(); }
    }
    else if (kind === 'gold') { S('#8d939b', 30, 21); const R = rng(22); for (let i = 0; i < 7; i++) { g.fillStyle = '#ffd23a'; g.beginPath(); g.ellipse(15 + R() * 98, 15 + R() * 98, 7, 5, R() * 3, 0, 7); g.fill(); g.fillStyle = '#fff3a8'; g.fillRect(15 + R() * 98, 15 + R() * 98, 3, 3); } }
    else if (kind === 'lava') {
      g.fillStyle = '#ff7a1a'; g.fillRect(0, 0, w, h); const R = rng(23);
      for (let i = 0; i < 30; i++) { const x = R() * w, y = R() * h, rr = 8 + R() * 20; const gr = g.createRadialGradient(x, y, 0, x, y, rr); gr.addColorStop(0, R() < 0.6 ? 'rgba(255,230,120,0.9)' : 'rgba(150,30,0,0.7)'); gr.addColorStop(1, 'rgba(255,120,20,0)'); g.fillStyle = gr; g.fillRect(x - rr, y - rr, 2 * rr, 2 * rr); }
      return;
    }
    else if (kind === 'table_top') { S('#c48f55', 20, 24); g.strokeStyle = '#5a3a1c'; g.lineWidth = 5; g.strokeRect(14, 14, 100, 100); g.beginPath(); g.moveTo(47, 14); g.lineTo(47, 114); g.moveTo(81, 14); g.lineTo(81, 114); g.moveTo(14, 47); g.lineTo(114, 47); g.moveTo(14, 81); g.lineTo(114, 81); g.stroke(); }
    else if (kind === 'table_side') { S('#a8743f', 20, 25); g.fillStyle = '#6b6f78'; g.fillRect(30, 40, 26, 10); g.fillStyle = '#7a4f28'; g.fillRect(40, 50, 6, 40); g.fillStyle = '#b8bec8'; g.fillRect(76, 36, 8, 46); g.fillStyle = '#7a4f28'; g.fillRect(72, 80, 16, 6); }
    if (!SEAM.has(kind)) bevel(g, w, h);
  });
}
const SEAM = new Set(['grass_top', 'sand', 'snow']);
function bevelNormal() {
  // height field: plateau with rounded edges -> normal map
  const n = 128, e = 10, hgt = new Float32Array(n * n);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const d = Math.min(x, y, n - 1 - x, n - 1 - y);
    hgt[y * n + x] = d >= e ? 1 : Math.sin(d / e * Math.PI / 2);
  }
  return canvasTex(n, n, (g) => {
    const im = g.createImageData(n, n);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const hL = hgt[y * n + Math.max(0, x - 1)], hR = hgt[y * n + Math.min(n - 1, x + 1)];
      const hU = hgt[Math.max(0, y - 1) * n + x], hD = hgt[Math.min(n - 1, y + 1) * n + x];
      let nx = (hL - hR) * 3, ny = (hD - hU) * 3, nz = 1; const l = Math.hypot(nx, ny, nz); nx /= l; ny /= l; nz /= l;
      const i = (y * n + x) * 4; im.data[i] = (nx * 0.5 + 0.5) * 255; im.data[i + 1] = (ny * 0.5 + 0.5) * 255; im.data[i + 2] = (nz * 0.5 + 0.5) * 255; im.data[i + 3] = 255;
    }
    g.putImageData(im, 0, 0);
  }, { linear: true });
}

let NORMAL = null; const texCache = {};
const tex = k => texCache[k] || (texCache[k] = blockTex(k));
function mat(kind, extra = {}) {
  if (!PRO) {
    const col = { grass_top: FLAT[1][0], grass_side: FLAT[1][1], dirt: FLAT[2][0], stone: FLAT[3][0], sand: FLAT[4][0], log_side: FLAT[5][0], log_top: FLAT[5][1], leaves: FLAT[6][0],
      planks: FLAT[7][0], snow: FLAT[8][0], crystal: FLAT[9][0], lava: FLAT[10][0], dark: FLAT[11][0], cobble: FLAT[12][0], brick: FLAT[14][0], gold: FLAT[15][0], table_top: FLAT[19][0], table_side: FLAT[19][1] }[kind];
    const m = new THREE.MeshLambertMaterial({ color: col });
    if (kind === 'lava' || kind === 'crystal') { m.emissive = new THREE.Color(col); m.emissiveIntensity = kind === 'lava' ? 0.8 : 0.3; }
    return m;
  }
  const m = new THREE.MeshStandardMaterial({ map: tex(kind), normalMap: SEAM.has(kind) ? null : NORMAL, normalScale: new THREE.Vector2(0.7, 0.7), roughness: 0.85, ...extra });
  if (kind === 'crystal') { m.emissiveMap = tex('crystal_e'); m.emissive = new THREE.Color(0xffffff); m.emissiveIntensity = 1.6; m.roughness = 0.4; }
  if (kind === 'gold') { m.metalness = 0.2; m.roughness = 0.5; }
  if (kind === 'lava') { m.emissiveMap = m.map; m.emissive = new THREE.Color(0xffffff); m.emissiveIntensity = 0.75; m.normalMap = null; lavaTex.push(m.map); m.map.wrapS = m.map.wrapT = THREE.RepeatWrapping; }
  if (kind === 'snow') m.roughness = 0.6;
  return m;
}
function blockMats(t) {
  const six = k => mat(k);
  switch (t) {
    case 1: { const s = mat('grass_side'), tp = mat('grass_top'), d = mat('dirt'); return [s, s, tp, d, s, s]; }
    case 5: { const s = mat('log_side'), tp = mat('log_top'); return [s, s, tp, tp, s, s]; }
    case 19: { const s = mat('table_side'), tp = mat('table_top'), d = mat('planks'); return [s, s, tp, d, s, s]; }
    default: return six({ 2: 'dirt', 3: 'stone', 4: 'sand', 6: 'leaves', 7: 'planks', 8: 'snow', 9: 'crystal', 10: 'lava', 11: 'dark', 12: 'cobble', 14: 'brick', 15: 'gold' }[t] || 'stone');
  }
}

// ------------------------------------------------------------------ sky
const SkyShader = {
  uniforms: { day: { value: 1 }, sunDir: { value: new THREE.Vector3(0, 1, 0) }, uFlat: { value: 0 }, cave: { value: 0 } },
  vertexShader: 'varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `uniform float day, uFlat, cave; uniform vec3 sunDir; varying vec3 vP;
    float hash(vec3 p){ p = fract(p*0.3183099+.1); p *= 17.0; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
    void main(){
      float h = max(vP.y, 0.0);
      float sunset = clamp(1.0 - abs(day - 0.5) * 3.2, 0.0, 1.0);
      vec3 topD = vec3(0.16,0.42,0.9), horD = vec3(0.6,0.8,1.0);
      vec3 topS = vec3(0.24,0.25,0.52), horS = vec3(1.0,0.56,0.32);
      vec3 topN = vec3(0.01,0.02,0.07), horN = vec3(0.05,0.08,0.2);
      float dn = smoothstep(0.2, 0.75, day);
      vec3 top = mix(topN, topD, dn), hor = mix(horN, horD, dn);
      top = mix(top, topS, sunset * 0.7); hor = mix(hor, horS, sunset);
      vec3 c = mix(hor, top, pow(h, 0.55));
      if (uFlat < 0.5) {
        float sd = max(dot(normalize(vP), normalize(sunDir)), 0.0);
        c += vec3(1.0,0.85,0.6) * (pow(sd, 900.0) * 3.0 + pow(sd, 12.0) * 0.25 * (0.4 + sunset)) * step(0.0, sunDir.y + 0.05);
        float st = step(0.997, hash(floor(vP * 420.0))) * (1.0 - dn) * h;
        c += vec3(st);
        float md = max(dot(normalize(vP), normalize(vec3(-sunDir.x, -sunDir.y, -sunDir.z) + vec3(0.0,0.25,0.0))), 0.0);
        c += vec3(0.75,0.8,1.0) * pow(md, 2000.0) * 2.0 * (1.0 - dn);
      }
      c = mix(c, vec3(0.0), cave);
      gl_FragColor = vec4(c, 1.0);
    }`,
};
function skyColor(day) {     // horizon colour for fog, same formula as the shader
  const sunset = Math.max(0, 1 - Math.abs(day - 0.5) * 3.2);
  const dn = THREE.MathUtils.smoothstep(day, 0.2, 0.75);
  const c = new THREE.Color(0.05, 0.08, 0.2).lerp(new THREE.Color(0.6, 0.8, 1.0), dn);
  return c.lerp(new THREE.Color(1.0, 0.56, 0.32), sunset * 0.8);
}

// ------------------------------------------------------------------ characters
function faceTex(kind) {
  return canvasTex(128, 128, (g, w, h) => {
    if (kind === 'bit') {
      g.fillStyle = '#f2c29b'; g.fillRect(0, 0, w, h);
      g.fillStyle = 'rgba(255,140,120,0.45)'; g.beginPath(); g.ellipse(24, 84, 12, 8, 0, 0, 7); g.ellipse(104, 84, 12, 8, 0, 0, 7); g.fill();
      for (const x of [40, 88]) { g.fillStyle = '#1b1b24'; g.beginPath(); g.ellipse(x, 62, 11, 15, 0, 0, 7); g.fill(); g.fillStyle = '#fff'; g.beginPath(); g.arc(x + 4, 56, 4.5, 0, 7); g.fill(); }
      g.strokeStyle = '#5a3520'; g.lineWidth = 5; g.lineCap = 'round';
      g.beginPath(); g.moveTo(28, 40); g.lineTo(50, 37); g.moveTo(78, 37); g.lineTo(100, 40); g.stroke();
      g.fillStyle = '#7a2a26'; g.beginPath(); g.moveTo(50, 92); g.quadraticCurveTo(64, 112, 78, 92); g.closePath(); g.fill();
      g.fillStyle = '#fff'; g.fillRect(56, 92, 16, 5);
    } else if (kind === 'skin') { g.fillStyle = '#f2c29b'; g.fillRect(0, 0, w, h); }
    else if (kind === 'hoodie') { g.fillStyle = '#1fa396'; g.fillRect(0, 0, w, h); g.fillStyle = 'rgba(255,255,255,0.12)'; g.fillRect(0, 0, w, 14); g.fillStyle = '#17867b'; g.fillRect(28, 70, 72, 30); g.strokeStyle = '#ffffff'; g.lineWidth = 4; g.beginPath(); g.moveTo(54, 0); g.lineTo(52, 40); g.moveTo(74, 0); g.lineTo(76, 40); g.stroke(); }
    else if (kind === 'titan_face') {
      g.fillStyle = '#7d828b'; g.fillRect(0, 0, w, h); shade(g, w, h, 0, 'rgba(0,0,0,0)', 30, 31);
      g.fillStyle = '#2b2d33'; g.fillRect(14, 30, 100, 14);
      for (const x of [38, 90]) { const gr = g.createRadialGradient(x, 64, 0, x, 64, 16); gr.addColorStop(0, '#fff6c0'); gr.addColorStop(0.4, '#ff9a1a'); gr.addColorStop(1, 'rgba(255,80,0,0)'); g.fillStyle = gr; g.fillRect(x - 16, 48, 32, 32); }
      g.fillStyle = '#2b2d33'; g.fillRect(36, 96, 56, 12); g.fillStyle = '#ff8a1a'; g.fillRect(40, 99, 48, 5);
    } else if (kind === 'titan_e') {
      g.fillStyle = '#000'; g.fillRect(0, 0, w, h);
      for (const x of [38, 90]) { const gr = g.createRadialGradient(x, 64, 0, x, 64, 16); gr.addColorStop(0, '#fff6c0'); gr.addColorStop(0.4, '#ff9a1a'); gr.addColorStop(1, 'rgba(255,80,0,0)'); g.fillStyle = gr; g.fillRect(x - 16, 48, 32, 32); }
      g.fillStyle = '#ff8a1a'; g.fillRect(40, 99, 48, 5);
    } else if (kind === 'cracks' || kind === 'cracks_e') {
      g.fillStyle = kind === 'cracks' ? '#7d828b' : '#000'; g.fillRect(0, 0, w, h);
      if (kind === 'cracks') shade(g, w, h, 0, 'rgba(0,0,0,0)', 30, 33);
      g.strokeStyle = '#ff8a1a'; g.lineWidth = 3; const R = rng(34);
      for (let i = 0; i < 3; i++) { g.beginPath(); let x = R() * w, y = R() * h; g.moveTo(x, y); for (let j = 0; j < 5; j++) { x += (R() - 0.5) * 40; y += (R() - 0.5) * 40; g.lineTo(x, y); } g.stroke(); }
      if (kind === 'cracks') bevel(g, w, h, 0.8);
    }
  });
}
function box(w, h, d, m, x = 0, y = 0, z = 0, parent = null, cast = true) {
  const me = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); me.position.set(x, y, z); me.castShadow = cast; me.receiveShadow = true;
  if (parent) parent.add(me);
  return me;
}
function std(col, o = {}) { return PRO ? new THREE.MeshStandardMaterial({ color: col, roughness: 0.75, normalMap: o.noBevel ? null : NORMAL, normalScale: new THREE.Vector2(0.5, 0.5), ...o.m }) : new THREE.MeshLambertMaterial({ color: col }); }

function tool(kind) {
  const g = new THREE.Group();
  const wood = std(0x8a5a30), iron = std(0xcfd6e0, { m: { metalness: 0.6, roughness: 0.3 } });
  if (kind === 1 || kind === 3) {              // pickaxe / crystal pickaxe
    box(0.08, 0.9, 0.08, wood, 0, 0.35, 0, g);
    const head = kind === 3 ? new THREE.MeshStandardMaterial({ color: 0x6ff0ff, emissive: 0x38c8ff, emissiveIntensity: 1.4, roughness: 0.2, metalness: 0.3 }) : iron;
    const h1 = box(0.62, 0.12, 0.1, head, 0, 0.78, 0, g); h1.rotation.z = 0;
    box(0.12, 0.16, 0.12, head, -0.32, 0.72, 0, g); box(0.12, 0.16, 0.12, head, 0.32, 0.72, 0, g);
  } else if (kind === 2) {                     // sword
    box(0.08, 0.3, 0.08, wood, 0, 0.1, 0, g); box(0.34, 0.07, 0.1, std(0xffc43a), 0, 0.27, 0, g);
    box(0.12, 0.85, 0.04, iron, 0, 0.72, 0, g); const tip = box(0.085, 0.085, 0.04, iron, 0, 1.15, 0, g); tip.rotation.z = Math.PI / 4;
  } else if (kind === 4) {                     // block in hand
    const b = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.34, 0.34), blockMats(7)); b.position.y = 0.2; b.castShadow = true; g.add(b);
  } else if (kind === 5) {                     // torch
    box(0.08, 0.6, 0.08, wood, 0, 0.3, 0, g); box(0.14, 0.14, 0.14, new THREE.MeshBasicMaterial({ color: 0xffc860 }), 0, 0.66, 0, g);
  }
  return g;
}

function makeBit() {
  const P = { root: new THREE.Group(), tools: {} };
  const hood = PRO ? new THREE.MeshStandardMaterial({ map: faceTex('hoodie'), roughness: 0.85, normalMap: NORMAL, normalScale: new THREE.Vector2(0.4, 0.4) }) : new THREE.MeshLambertMaterial({ color: 0x1fa396 });
  const skin = std(0xf2c29b), pants = std(0x2b3556), boot = std(0x5a3a22), scarf = std(0xff8a2a), hat = std(0xe8483c), pack = std(0x8a5a30);
  const face = PRO ? new THREE.MeshStandardMaterial({ map: faceTex('bit'), roughness: 0.7 }) : new THREE.MeshLambertMaterial({ map: faceTex('bit') });
  const hip = new THREE.Group(); hip.position.y = 0.62; P.root.add(hip); P.hip = hip;
  const torso = new THREE.Group(); hip.add(torso); P.torso = torso;
  box(0.56, 0.6, 0.34, hood, 0, 0.3, 0, torso);
  box(0.4, 0.46, 0.18, pack, 0, 0.32, -0.25, torso); box(0.42, 0.1, 0.2, std(0x6b4423), 0, 0.58, -0.25, torso);
  box(0.6, 0.12, 0.38, scarf, 0, 0.6, 0, torso);
  const tail = box(0.14, 0.34, 0.06, scarf, 0.14, 0.42, 0.21, torso); tail.rotation.x = -0.2; P.scarf = tail;
  const neck = new THREE.Group(); neck.position.y = 0.66; torso.add(neck); P.head = neck;
  const headM = [skin, skin, skin, skin, face, skin];
  const head = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.58, 0.58), headM); head.position.y = 0.3; head.castShadow = true; neck.add(head);
  box(0.66, 0.2, 0.62, hat, 0, 0.62, -0.01, neck); box(0.68, 0.08, 0.64, std(0xf4f0e8), 0, 0.52, -0.01, neck);
  const pom = new THREE.Mesh(new THREE.SphereGeometry(0.1, 12, 10), std(0xf4f0e8, { noBevel: true })); pom.position.set(0, 0.78, -0.05); neck.add(pom);
  box(0.66, 0.46, 0.1, std(0x5a3520), 0, 0.3, -0.27, neck);           // hair at the back
  P.arms = [];
  for (const s of [-1, 1]) {
    const sh = new THREE.Group(); sh.position.set(s * 0.37, 0.52, 0); torso.add(sh);
    box(0.18, 0.5, 0.2, hood, 0, -0.2, 0, sh); box(0.17, 0.12, 0.19, skin, 0, -0.5, 0, sh);
    P.arms.push(sh);
    if (s === 1) { const hand = new THREE.Group(); hand.position.set(0, -0.52, 0.06); sh.add(hand); P.hand = hand; }
  }
  P.legs = [];
  for (const s of [-1, 1]) {
    const lg = new THREE.Group(); lg.position.set(s * 0.14, 0, 0); hip.add(lg);
    box(0.22, 0.5, 0.24, pants, 0, -0.27, 0, lg); box(0.24, 0.14, 0.32, boot, 0, -0.55, 0.04, lg);
    P.legs.push(lg);
  }
  for (const k of [1, 2, 3, 4, 5]) { const t = tool(k); t.rotation.x = Math.PI / 2; t.position.z = 0; t.visible = false; P.hand.add(t); P.tools[k] = t; }
  P.mats = [];
  P.root.traverse(o => { if (o.isMesh) { const ms = Array.isArray(o.material) ? o.material : [o.material]; ms.forEach(m => { if (m.emissive && !P.mats.includes(m)) P.mats.push(m); }); } });
  P.root.scale.setScalar(1.0);
  return P;
}
function poseBit(P, q, t) {
  // q = [x, y, z, yaw, walk, swing, tool, hurt, anim]
  const [x, y, z, yaw, walk, swing, tl, hurt, anim] = q;
  P.root.position.set(x, y + 0.04, z); P.root.rotation.set(0, yaw, 0);
  const wk = Math.min(1, Math.abs(walk) > 0.001 ? 1 : 0), ph = walk * 2.2;
  const sw = Math.sin(ph) * 0.8 * wk;
  P.legs[0].rotation.x = sw; P.legs[1].rotation.x = -sw;
  P.arms[0].rotation.set(-sw * 0.8, 0, -0.08); P.arms[1].rotation.set(sw * 0.8, 0, 0.08);
  P.hip.position.y = 0.62 + Math.abs(Math.sin(ph)) * 0.05 * wk + Math.sin(t * 2) * 0.008;
  P.torso.rotation.set(0.06 * wk, 0, 0); P.head.rotation.set(-0.06 * wk, 0, 0);
  P.scarf.rotation.x = -0.2 - 0.5 * wk + Math.sin(t * 9) * 0.1 * wk;
  if (swing > 0) {               // overhead chop: raise then strike
    const u = swing, a = u < 0.35 ? -2.6 * (u / 0.35) : -2.6 + 3.3 * Math.min(1, (u - 0.35) / 0.3);
    P.arms[1].rotation.set(a, 0, 0.12); P.torso.rotation.y = -0.25 * Math.sin(u * Math.PI);
  } else if (tl) P.arms[1].rotation.x = -0.5 + sw * 0.3;
  if (anim === 1) {               // celebrate
    const b = Math.sin(t * 10);
    P.arms[0].rotation.set(-2.9, 0, -0.35 + b * 0.1); P.arms[1].rotation.set(-2.9, 0, 0.35 - b * 0.1);
    P.hip.position.y = 0.62 + Math.max(0, Math.sin(t * 10)) * 0.25;
  } else if (anim === 2) {        // knocked out
    P.root.rotation.set(-Math.PI / 2 * Math.min(1, hurt > 0 ? 1 : 1), yaw, 0); P.root.position.y = y + 0.25;
  } else if (anim === 3) {        // jump pose
    P.legs[0].rotation.x = -0.7; P.legs[1].rotation.x = 0.3; P.arms[0].rotation.set(-2.2, 0, -0.4);
  }
  for (const k in P.tools) P.tools[k].visible = (+k === tl);
  P.mats.forEach(m => { m.emissive.setRGB(hurt * 0.9, 0, 0); });
}

function makeGloop() {
  const g = { root: new THREE.Group() };
  const body = new THREE.Mesh(new RoundedBoxGeometry(1, 1, 1, 3, 0.28),
    PRO ? new THREE.MeshPhysicalMaterial({ color: 0x9a4cf0, roughness: 0.25, clearcoat: 1, clearcoatRoughness: 0.15, emissive: 0x3a0a6a, emissiveIntensity: 0.6, transparent: true, opacity: 0.93 })
      : new THREE.MeshLambertMaterial({ color: 0x9a4cf0 }));
  body.castShadow = true; body.position.y = 0.5; g.root.add(body); g.body = body; g.mat = body.material;
  const core = new THREE.Mesh(new THREE.BoxGeometry(0.45, 0.45, 0.45), new THREE.MeshBasicMaterial({ color: 0x5a1aa8 })); core.position.y = 0.45; if (PRO) g.root.add(core);
  const eyeW = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.3 }), eyeB = new THREE.MeshBasicMaterial({ color: 0x111111 });
  for (const s of [-1, 1]) {
    const e = new THREE.Mesh(new THREE.SphereGeometry(0.15, 14, 12), eyeW); e.position.set(s * 0.2, 0.62, 0.47); body.add(e); e.position.y -= 0.5;
    const p = new THREE.Mesh(new THREE.SphereGeometry(0.075, 10, 8), eyeB); p.position.set(s * 0.18, 0.6 - 0.5, 0.6); body.add(p);
    const br = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.06, 0.04), eyeB); br.position.set(s * 0.2, 0.83 - 0.5, 0.52); br.rotation.z = s * 0.45; body.add(br);
  }
  return g;
}
function poseGloop(G, q, t) {
  // [1, x, y, z, yaw, hop(0..1), hurt, scale]
  const [, x, y, z, yaw, hop, hurt, sc] = q;
  const air = Math.sin(Math.PI * hop);
  const sq = hop < 0.12 ? (1 - hop / 0.12) : hop > 0.88 ? (hop - 0.88) / 0.12 : 0;
  G.root.position.set(x, y + air * 1.1, z); G.root.rotation.set(0, yaw, 0);
  const s = sc || 1;
  G.root.scale.set(s * (1 + 0.25 * sq - 0.1 * air), s * (1 - 0.3 * sq + 0.15 * air), s * (1 + 0.25 * sq - 0.1 * air));
  if (G.mat.emissive) G.mat.emissive.setRGB(0.23 + hurt * 0.8, 0.04 + hurt * 0.5, 0.42 + hurt * 0.5);
}

function makeTitan() {
  const T_ = { root: new THREE.Group() };
  const stoneM = PRO ? new THREE.MeshStandardMaterial({ map: faceTex('cracks'), emissiveMap: faceTex('cracks_e'), emissive: new THREE.Color(0xffffff), emissiveIntensity: 1.2, normalMap: NORMAL, roughness: 0.9 })
    : new THREE.MeshLambertMaterial({ color: 0x7d828b });
  const faceM = PRO ? new THREE.MeshStandardMaterial({ map: faceTex('titan_face'), emissiveMap: faceTex('titan_e'), emissive: new THREE.Color(0xffffff), emissiveIntensity: 2.0, roughness: 0.9 }) : stoneM;
  const moss = std(0x4f9a3a), crys = new THREE.MeshStandardMaterial({ color: 0x6ff0ff, emissive: 0x38c8ff, emissiveIntensity: 1.5, roughness: 0.2 });
  T_.mats = [stoneM, faceM, moss];
  const hip = new THREE.Group(); hip.position.y = 2.6; T_.root.add(hip); T_.hip = hip;
  T_.legs = [];
  for (const s of [-1, 1]) { const l = new THREE.Group(); l.position.set(s * 0.9, 0, 0); hip.add(l); box(1.1, 2.0, 1.1, stoneM, 0, -1.2, 0, l); box(1.3, 0.5, 1.5, stoneM, 0, -2.35, 0.15, l); T_.legs.push(l); }
  const torso = new THREE.Group(); hip.add(torso); T_.torso = torso;
  box(3.0, 2.6, 1.9, stoneM, 0, 1.4, 0, torso); box(2.2, 0.8, 1.6, stoneM, 0, 0.2, 0, torso);
  box(1.0, 0.5, 1.0, moss, -1.1, 2.75, 0.2, torso); box(0.8, 0.35, 0.8, moss, 1.2, 2.72, -0.3, torso);
  for (let i = 0; i < 5; i++) { const c = box(0.35, 0.9 + (i % 2) * 0.5, 0.35, crys, -0.9 + i * 0.45, 2.9, -0.7, torso); c.rotation.z = (i - 2) * 0.2; c.rotation.x = -0.3; }
  const neck = new THREE.Group(); neck.position.y = 2.8; torso.add(neck); T_.head = neck;
  const head = new THREE.Mesh(new THREE.BoxGeometry(1.5, 1.4, 1.4), [stoneM, stoneM, stoneM, stoneM, faceM, stoneM]); head.position.set(0, 0.55, 0.35); head.castShadow = true; neck.add(head);
  T_.arms = [];
  for (const s of [-1, 1]) {
    const sh = new THREE.Group(); sh.position.set(s * 1.95, 2.3, 0); torso.add(sh);
    box(1.0, 1.0, 1.0, stoneM, 0, 0, 0, sh); box(0.85, 1.7, 0.85, stoneM, 0, -1.2, 0, sh);
    const el = new THREE.Group(); el.position.y = -2.0; sh.add(el);
    box(0.8, 1.4, 0.8, stoneM, 0, -0.6, 0, el); box(1.3, 1.1, 1.3, stoneM, 0, -1.6, 0, el);
    sh.userData.el = el; T_.arms.push(sh);
  }
  return T_;
}
function poseTitan(T_, q, t) {
  // [2, x, y, z, yaw, walk, smash, throw, hurt, dead, rise]
  const [, x, y, z, yaw, walk, smash, thr, hurt, dead, rise] = q;
  T_.root.position.set(x, y - 9 * (1 - (rise ?? 1)), z); T_.root.rotation.set(0, yaw, 0);
  const ph = walk * 1.4, wk = Math.abs(walk) > 0.001 ? 1 : 0;
  T_.legs[0].rotation.x = Math.sin(ph) * 0.45 * wk; T_.legs[1].rotation.x = -Math.sin(ph) * 0.45 * wk;
  T_.hip.position.y = 2.6 + Math.abs(Math.cos(ph)) * 0.15 * wk + Math.sin(t * 1.5) * 0.04;
  T_.torso.rotation.set(0.08 * wk, Math.sin(ph) * 0.1 * wk, 0);
  T_.head.rotation.set(0, Math.sin(t * 0.7) * 0.15, 0);
  for (const [i, a] of T_.arms.entries()) { a.rotation.set(-Math.sin(ph) * (i ? 1 : -1) * 0.4 * wk, 0, (i ? 1 : -1) * 0.12); a.userData.el.rotation.x = -0.3; }
  if (smash > 0) {     // both fists up, then slam down
    const u = smash, up = u < 0.55 ? u / 0.55 : Math.max(0, 1 - (u - 0.55) / 0.12);
    const down = u > 0.55 ? Math.min(1, (u - 0.55) / 0.12) : 0;
    for (const a of T_.arms) { a.rotation.x = -3.0 * up - 1.3 * down; a.userData.el.rotation.x = -0.6 * up; }
    T_.torso.rotation.x = -0.25 * up + 0.5 * down; T_.head.rotation.x = -0.2 * up;
  }
  if (thr > 0) { const u = thr; const a = T_.arms[1]; a.rotation.x = u < 0.6 ? -2.8 * u / 0.6 : -2.8 + 3.6 * Math.min(1, (u - 0.6) / 0.2); T_.torso.rotation.y = -0.4 * Math.sin(u * Math.PI); }
  if (dead > 0) { const d = THREE.MathUtils.smootherstep(dead, 0, 1); T_.root.rotation.x = d * 1.45; T_.root.position.y -= d * 0.6; for (const a of T_.arms) a.rotation.x = -0.5 * d; }
  T_.mats.forEach((m, i) => { if (m.emissive && i < 2) m.emissiveIntensity = (i ? 2.0 : 1.2) * (1 - (dead || 0)) + hurt * 3; if (m.color && hurt) m.color.setRGB(1 + hurt, 1 - hurt * 0.5, 1 - hurt * 0.5); else if (m.color) m.color.setRGB(1, 1, 1); });
}

// ------------------------------------------------------------------ setup
const GradeShader = {
  uniforms: { tDiffuse: { value: null }, vig: { value: 0.35 }, sat: { value: 1.1 }, warm: { value: 0.02 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float vig, sat, warm; varying vec2 vUv;
    void main(){ vec4 c = texture2D(tDiffuse, vUv);
      float l = dot(c.rgb, vec3(0.2126,0.7152,0.0722));
      c.rgb = mix(vec3(l), c.rgb, sat);
      c.rgb += vec3(warm, warm*0.3, -warm);
      vec2 d = vUv - 0.5; c.rgb *= 1.0 - vig * dot(d*vec2(1.0,0.8), d*vec2(1.0,0.8)) * 1.6;
      gl_FragColor = c; }`,
};
const v = new THREE.Vector3(), M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), S3 = new THREE.Vector3(), E = new THREE.Euler(), ZERO = new THREE.Matrix4().makeScale(0, 0, 0);
const key = (x, y, z) => (x * 64 + y) * 4096 + z;
const DYN = 600;
let bloom = null, grade = null, decoMesh = null, flowerMeshes = null, torchMeshes = null;

window.setup = async (style) => {
  LOOK = style.look; const GRAY = LOOK === 'gray';
  PRO = LOOK !== 'flat' && LOOK !== 'void';
  NORMAL = bevelNormal();
  renderer.shadowMap.enabled = PRO;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMappingExposure = LOOK === 'cave' ? 1.1 : PRO ? 0.85 : 1.0;
  if (LOOK === 'void') {
    scene.background = canvasTex(64, 64, (g, w, h) => { const gr = g.createRadialGradient(32, 28, 2, 32, 32, 46); gr.addColorStop(0, '#2a3350'); gr.addColorStop(1, '#07080d'); g.fillStyle = gr; g.fillRect(0, 0, w, h); });
    voidCube = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), blockMats(1)); scene.add(voidCube);
    scene.add(new THREE.HemisphereLight(0xdde8ff, 0x303030, 1.4));
    const d = new THREE.DirectionalLight(0xffffff, 1.6); d.position.set(3, 5, 4); scene.add(d);
    return true;
  }
  if (PRO) {
    const tx = await new RGBELoader().loadAsync('assets/kloofendal_48d_partly_cloudy_puresky.hdr');
    tx.mapping = THREE.EquirectangularReflectionMapping; scene.environment = tx; scene.environmentIntensity = 0.6;
  }
  sky = new THREE.Mesh(new THREE.SphereGeometry(600, 32, 16), new THREE.ShaderMaterial({ ...SkyShader, uniforms: THREE.UniformsUtils.clone(SkyShader.uniforms), side: THREE.BackSide, depthWrite: false, fog: false }));
  sky.material.uniforms.uFlat.value = PRO ? 0 : 1; sky.material.uniforms.cave.value = LOOK === 'cave' ? 1 : 0;
  scene.add(sky);
  // ---- world
  world = await (await fetch(style.world)).json();
  const N = world.N, b = world.b;
  const byType = {};
  for (let i = 0; i < b.length; i += 4) (byType[b[i + 3]] = byType[b[i + 3]] || []).push([b[i], b[i + 1], b[i + 2]]);
  const geo = new THREE.BoxGeometry(1, 1, 1), leafGeo = new THREE.BoxGeometry(1.0, 1.0, 1.0);
  const col = new THREE.Color();
  for (const ts of Object.keys(FLAT).map(Number)) {
    if (ts === T.GLASS) continue;
    const list = byType[ts] || [];
    const m = new THREE.InstancedMesh(ts === T.LEAVES ? leafGeo : geo, blockMats(ts), list.length + DYN);
    m.castShadow = PRO && ts !== T.LAVA; m.receiveShadow = PRO;
    const R = rng(ts * 77);
    const pos = new Int16Array((list.length) * 3);
    list.forEach(([x, y, z], i) => {
      M4.makeTranslation(x + 0.5, y + 0.5, z + 0.5); m.setMatrixAt(i, M4);
      const k = PRO ? 0.9 + R() * 0.16 : 1; col.setRGB(k, k, k); m.setColorAt(i, col);
      pos[i * 3] = x; pos[i * 3 + 1] = y; pos[i * 3 + 2] = z;
      base[key(x, y, z)] = [ts, i];
    });
    for (let i = list.length; i < list.length + DYN; i++) { m.setColorAt(i, col.setRGB(1, 1, 1)); }
    m.count = list.length; m.userData = { n: list.length, pos };
    m.frustumCulled = false;
    meshes[ts] = m; scene.add(m);
  }
  // flowers + torches (decorations)
  const fl = (byType[T.FLOWER_R] || []).map(p => [...p, 0]).concat((byType[T.FLOWER_Y] || []).map(p => [...p, 1]));
  if (fl.length) {
    const stem = new THREE.InstancedMesh(new THREE.BoxGeometry(0.06, 0.42, 0.06), std(0x3c8a2e, { noBevel: true }), fl.length);
    const head = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(0.13, 0), PRO ? new THREE.MeshStandardMaterial({ roughness: 0.6 }) : new THREE.MeshLambertMaterial(), fl.length);
    fl.forEach(([x, y, z, c], i) => {
      const R = rng(x * 131 + z), ox = 0.3 + R() * 0.4, oz = 0.3 + R() * 0.4;
      M4.makeTranslation(x + ox, y + 0.21, z + oz); stem.setMatrixAt(i, M4);
      M4.makeTranslation(x + ox, y + 0.46, z + oz); head.setMatrixAt(i, M4);
      head.setColorAt(i, col.set(c ? 0xffd23a : 0xff4a5a));
    });
    stem.castShadow = head.castShadow = PRO; scene.add(stem); scene.add(head); decoMesh = [stem, head];
  }
  torchMeshes = { stick: new THREE.InstancedMesh(new THREE.BoxGeometry(0.12, 0.6, 0.12), std(0x7a4f28), 40), flame: new THREE.InstancedMesh(new THREE.BoxGeometry(0.2, 0.2, 0.2), new THREE.MeshBasicMaterial({ color: 0xffd070 }), 40) };
  torchMeshes.stick.count = torchMeshes.flame.count = 0; scene.add(torchMeshes.stick); scene.add(torchMeshes.flame);
  // ---- water
  if (world.water > 0) {
    waterTex = PRO ? canvasTex(256, 256, (g, w, h) => {
      const im = g.createImageData(w, h);
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
        const a = Math.sin(x / w * 6.283 * 3 + Math.sin(y / h * 6.283 * 2) * 1.5), c = Math.cos(y / h * 6.283 * 4 + Math.sin(x / w * 6.283) * 2);
        const i = (y * w + x) * 4; im.data[i] = 128 + a * 50; im.data[i + 1] = 128 + c * 50; im.data[i + 2] = 255; im.data[i + 3] = 255;
      }
      g.putImageData(im, 0, 0);
    }, { linear: true, repeat: [N * 8 / 6, N * 8 / 6] }) : null;
    const wm = PRO ? new THREE.MeshStandardMaterial({ color: 0x2f9ad0, roughness: 0.06, metalness: 0.15, transparent: true, opacity: 0.8, normalMap: waterTex, normalScale: new THREE.Vector2(0.35, 0.35), envMapIntensity: 1.4 })
      : new THREE.MeshLambertMaterial({ color: 0x3a6fe0, transparent: true, opacity: 0.85 });
    water = new THREE.Mesh(new THREE.PlaneGeometry(N * 8, N * 8), wm); water.rotation.x = -Math.PI / 2; water.position.set(N / 2, world.water - 0.12, N / 2); water.receiveShadow = PRO; scene.add(water);
  }
  // ---- clouds
  if (PRO && LOOK !== 'cave') {
    const R = rng(3), pieces = [];
    for (let c = 0; c < 28; c++) { const cx = R() * 260 - 70, cz = R() * 260 - 70, cy = 52 + R() * 8; for (let k = 0; k < 5 + R() * 6; k++) pieces.push([cx + (R() - 0.5) * 16, cy + R() * 2, cz + (R() - 0.5) * 10, 4 + R() * 6, 1.6 + R() * 1.4, 3 + R() * 5]); }
    clouds = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, emissive: 0xffffff, emissiveIntensity: 0.25, transparent: true, opacity: 0.92 }), pieces.length);
    clouds.userData.p = pieces; clouds.frustumCulled = false; scene.add(clouds);
  }
  // ---- lights
  hemi = new THREE.HemisphereLight(0xdbe9ff, 0x4a5a3a, 0.6); scene.add(hemi);
  sun = new THREE.DirectionalLight(0xfff1dc, 3.0); sun.castShadow = PRO;
  sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03; sun.shadow.radius = 3;
  scene.add(sun); scene.add(sun.target);
  if (!PRO) { hemi.intensity = 1.5; sun.intensity = 1.6; }
  for (let i = 0; i < 4; i++) { const pl = new THREE.PointLight(0xff9a40, 0, 18, 1.6); scene.add(pl); plights.push(pl); }
  lantern = new THREE.PointLight(0xffc890, 0, 14, 1.5); scene.add(lantern);
  if (LOOK === 'cave') {
    const lava = byType[T.LAVA] || [], cr = byType[T.CRYSTAL] || [];
    let cx = 0, cy = 0, cz = 0; lava.forEach(p => { cx += p[0]; cy += p[1]; cz += p[2]; });
    const fixed = [];
    if (lava.length) fixed.push([cx / lava.length + 0.5, cy / lava.length + 2.5, cz / lava.length + 0.5, 0xff7a2a, 70, 26]);
    const R = rng(4);
    for (let i = 0; i < 3 && cr.length; i++) { const p = cr[Math.floor(R() * cr.length)]; fixed.push([p[0] + 0.5, p[1] + 0.5, p[2] + 0.5, 0x5ad8ff, 40, 14]); }
    fixed.forEach((f, i) => { plights[i].position.set(f[0], f[1], f[2]); plights[i].color.set(f[3]); plights[i].intensity = f[4]; plights[i].distance = f[5]; });
    scene.fog = new THREE.Fog(0x0a0a14, 6, 46);
    hemi.color.set(0x6a7aa8); hemi.groundColor.set(0x1a1020); hemi.intensity = 0.18; sun.intensity = 0; sun.castShadow = false;
    scene.environmentIntensity = 0.12;
  } else if (PRO) scene.fog = new THREE.Fog(0xcfe6ff, 70, 230);
  // ---- characters
  player = makeBit(); scene.add(player.root); player.root.visible = false;
  for (let i = 0; i < 8; i++) { const g = makeGloop(); g.root.visible = false; scene.add(g.root); gloops.push(g); }
  if (style.titan) { titan = makeTitan(); titan.root.visible = false; scene.add(titan.root); }
  for (let i = 0; i < 4; i++) { const r = new THREE.Mesh(new THREE.BoxGeometry(1.1, 1.1, 1.1), blockMats(T.COBBLE)); r.castShadow = PRO; r.visible = false; scene.add(r); rocks.push(r); }
  fxMesh = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), PRO ? new THREE.MeshStandardMaterial({ roughness: 0.8 }) : new THREE.MeshLambertMaterial(), 2000);
  fxMesh.count = 0; fxMesh.frustumCulled = false; fxMesh.castShadow = PRO; scene.add(fxMesh);
  fxMesh.setColorAt(0, col.set(0xffffff));
  if (GRAY) { sky.visible = false; scene.background = new THREE.Color(0xb9c6d6); scene.overrideMaterial = new THREE.MeshStandardMaterial({ color: 0xc9ccd1, roughness: 0.85, normalMap: NORMAL, normalScale: new THREE.Vector2(0.6, 0.6) }); scene.fog = new THREE.Fog(0xb9c6d6, 60, 170); }
  if (PRO) {
    const rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 });
    composer = new EffectComposer(renderer, rt);
    composer.addPass(new RenderPass(scene, camera));
    if (!GRAY && (LOOK === 'cave' || LOOK === 'dusk' || style.bloom)) { bloom = new UnrealBloomPass(new THREE.Vector2(W / 2, H / 2), 0.5, 0.5, 0.82); composer.addPass(bloom); }
    grade = new ShaderPass(GradeShader);
    grade.uniforms.vig.value = 0.38; grade.uniforms.sat.value = GRAY ? 1.0 : 1.14; grade.uniforms.warm.value = LOOK === 'dusk' ? 0.03 : 0.012;
    composer.addPass(new OutputPass()); composer.addPass(grade);
  }
  return true;
};

// ------------------------------------------------------------------ frame
function project(x, y, z) { v.set(x, y, z).project(camera); return [Math.round((v.x + 1) / 2 * W), Math.round((1 - v.y) / 2 * H), v.z < 1 && v.z > -1 ? 1 : 0]; }
const FXCOL = { 1: 0x5fae3e, 2: 0x8a5b3b, 3: 0x8d939b, 4: 0xe6d699, 5: 0x6d4a2c, 6: 0x3a9437, 7: 0xc48f55, 8: 0xf4f7ff, 9: 0x7ff6ff, 10: 0xff7a1a, 11: 0x50545e, 12: 0x7d8189, 14: 0xb4553f, 15: 0xffd23a, 19: 0xc48f55,
  50: 0xb27aff, 51: 0xffffff, 52: 0xa89a88, 53: 0xffe36a, 54: 0xff5a5a, 55: 0x7ff6ff };
let hidden = [], prevEd = null;

function applyEdits(ed) {
  for (const [m, i, x, y, z] of hidden) { M4.makeTranslation(x + 0.5, y + 0.5, z + 0.5); m.setMatrixAt(i, M4); m.instanceMatrix.needsUpdate = true; }
  hidden = [];
  for (const ts in meshes) meshes[ts].count = meshes[ts].userData.n;
  const fin = new Map();
  for (const e of ed || []) fin.set(key(e[0], e[1], e[2]), e);
  let nt = 0;
  for (const [k, e] of fin) {
    const [x, y, z, t] = e;
    const bs = base[k];
    if (bs && bs[0] === t) continue;
    if (bs) { const m = meshes[bs[0]]; m.setMatrixAt(bs[1], ZERO); m.instanceMatrix.needsUpdate = true; hidden.push([m, bs[1], x, y, z]); }
    if (t === T.TORCH) {
      if (nt < 40) { M4.makeTranslation(x + 0.5, y + 0.3, z + 0.5); torchMeshes.stick.setMatrixAt(nt, M4); M4.makeTranslation(x + 0.5, y + 0.66, z + 0.5); torchMeshes.flame.setMatrixAt(nt, M4); nt++; }
      continue;
    }
    if (t > 0 && meshes[t]) {
      const m = meshes[t]; if (m.count >= m.userData.n + DYN) continue;
      M4.makeTranslation(x + 0.5, y + 0.5, z + 0.5); m.setMatrixAt(m.count, M4); m.count++; m.instanceMatrix.needsUpdate = true;
    }
  }
  torchMeshes.stick.count = torchMeshes.flame.count = nt;
  torchMeshes.stick.instanceMatrix.needsUpdate = torchMeshes.flame.instanceMatrix.needsUpdate = true;
  return [...fin.values()].filter(e => e[3] === T.TORCH);
}

function rise(r, cx, cz, R) {
  for (const ts in meshes) {
    const m = meshes[ts], { n, pos } = m.userData;
    for (let i = 0; i < n; i++) {
      const x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2];
      const d = Math.hypot(x - cx, z - cz) / R + y * 0.004;
      const k = Math.min(1, Math.max(0, (r - d) * 5));
      if (k <= 0) { m.setMatrixAt(i, ZERO); continue; }
      const e = 1 - Math.pow(1 - k, 3);
      M4.makeTranslation(x + 0.5, y + 0.5 + (1 - e) * 14, z + 0.5);
      if (k < 1) { S3.setScalar(0.3 + 0.7 * e); M4.scale(S3); }
      m.setMatrixAt(i, M4);
    }
    m.instanceMatrix.needsUpdate = true;
  }
}

window.renderFrame = (s) => {
  const c = s.cam;
  camera.position.set(...c.p); camera.lookAt(...c.l); camera.fov = c.fov || 50; camera.updateProjectionMatrix();
  if (c.roll) camera.rotateZ(c.roll);
  const scr = { p: null, m: [], q: [] };
  if (LOOK === 'void') {
    voidCube.rotation.set(0.5, s.spin || s.t * 0.6, 0.15); voidCube.position.y = Math.sin(s.t * 1.5) * 0.08;
    renderer.render(scene, camera);
    return { img: renderer.domElement.toDataURL('image/jpeg', 0.92), scr };
  }
  // ---- time of day
  const day = s.day ?? 1;
  const el = THREE.MathUtils.lerp(-0.35, 1.05, day), az = 0.9;
  const sd = new THREE.Vector3(Math.cos(az) * Math.cos(el), Math.sin(el), Math.sin(az) * Math.cos(el));
  if (LOOK !== 'cave') {
    sky.material.uniforms.day.value = day; sky.material.uniforms.sunDir.value.copy(sd);
    const fc = skyColor(day);
    if (scene.fog && LOOK !== 'gray') scene.fog.color.copy(fc);
    if (s.fog) { scene.fog.near = s.fog[0]; scene.fog.far = s.fog[1]; }
    const sunset = Math.max(0, 1 - Math.abs(day - 0.5) * 3.2), dn = THREE.MathUtils.smoothstep(day, 0.25, 0.7);
    const moon = day < 0.4;
    const ldir = moon ? new THREE.Vector3(-sd.x, 0.9, -sd.z).normalize() : sd.clone();
    if (ldir.y < 0.12) ldir.y = 0.12;
    sun.userData.dir = ldir.normalize();
    sun.color.setRGB(1, 0.95 - sunset * 0.3, 0.86 - sunset * 0.45);
    if (moon) sun.color.setRGB(0.6, 0.7, 1.0);
    sun.intensity = PRO ? (moon ? 0.9 * (1 - day / 0.4) + 0.1 : 3.0 * dn + 1.2 * sunset) : (moon ? 0.7 : 1.6 * Math.max(0.3, dn));
    hemi.intensity = PRO ? 0.3 + 0.35 * dn : 0.7 + 0.8 * dn;
    hemi.color.setRGB(0.5 + 0.36 * dn, 0.55 + 0.36 * dn, 0.9 + 0.1 * dn);
    if (PRO) scene.environmentIntensity = 0.08 + 0.55 * dn;
    if (LOOK === 'gray') { scene.environmentIntensity = 0.6; }
    if (bloom) bloom.strength = 0.18 + 0.45 * (1 - dn);
  }
  if (sun.castShadow) {
    const tx = c.l[0], ty = c.l[1], tz = c.l[2];
    const dist = Math.hypot(c.p[0] - tx, c.p[1] - ty, c.p[2] - tz);
    const half = Math.max(14, Math.min(70, dist * 0.9));
    sun.target.position.set(tx, ty, tz); sun.position.copy(sun.target.position).addScaledVector(sun.userData.dir || new THREE.Vector3(0.3, 1, 0.4).normalize(), 90);
    Object.assign(sun.shadow.camera, { left: -half, right: half, top: half, bottom: -half, near: 1, far: 220 });
    sun.shadow.camera.updateProjectionMatrix();
  }
  // ---- world edits / reveal
  const torches = applyEdits(s.ed);
  if (s.rise != null) { rise(s.rise, s.rc[0], s.rc[1], s.rc[2]); if (water) water.visible = s.rise > 1.05; if (decoMesh) decoMesh.forEach(m => m.visible = s.rise > 1.1); }
  if (LOOK !== 'cave') {
    plights.forEach((pl, i) => { const tt = torches[i]; if (tt && day < 0.6) { pl.position.set(tt[0] + 0.5, tt[1] + 1.0, tt[2] + 0.5); pl.intensity = (PRO ? 5 : 3) * (1 - day / 0.6) * (0.9 + 0.1 * Math.sin(s.t * 13 + i)); pl.color.set(0xffa050); } else pl.intensity = 0; });
  }
  lavaTex.forEach((t, i) => { t.offset.set(Math.sin(s.t * 0.3) * 0.05, s.t * 0.02); });
  if (waterTex) waterTex.offset.set(s.t * 0.012, s.t * 0.008);
  if (clouds) {
    const P = clouds.userData.p;
    for (let i = 0; i < P.length; i++) { const p = P[i]; M4.compose(v.set(((p[0] + s.t * 0.8 + 70) % 260) - 70, p[1], p[2]), Q.identity(), S3.set(p[3], p[4], p[5])); clouds.setMatrixAt(i, M4); }
    clouds.instanceMatrix.needsUpdate = true;
    clouds.material.color.setScalar(0.25 + 0.75 * THREE.MathUtils.smoothstep(day, 0.2, 0.7));
    clouds.material.emissive.setRGB(0.25 * Math.max(0.1, day), 0.2 * Math.max(0.1, day), 0.2 * Math.max(0.1, day));
  }
  // ---- player
  if (s.p) {
    player.root.visible = true; poseBit(player, s.p, s.t);
    scr.p = project(s.p[0], s.p[1] + 2.1, s.p[2]).concat(project(s.p[0], s.p[1], s.p[2]).slice(0, 2));
    if (LOOK === 'cave') { lantern.position.set(s.p[0], s.p[1] + 2.2, s.p[2]); lantern.intensity = 6; }
  } else player.root.visible = false;
  // ---- mobs
  let gi = 0, ri = 0;
  gloops.forEach(g => g.root.visible = false); rocks.forEach(r => r.visible = false);
  if (titan) titan.root.visible = false;
  for (const q of s.m || []) {
    if (q[0] === 1 && gi < gloops.length) { const g = gloops[gi++]; g.root.visible = true; poseGloop(g, q, s.t); scr.m.push(project(q[1], q[2] + 1.6, q[3])); }
    else if (q[0] === 2 && titan) { titan.root.visible = true; poseTitan(titan, q, s.t); scr.m.push(project(q[1], q[2] + 8.6, q[3])); }
    else if (q[0] === 3 && ri < rocks.length) { const r = rocks[ri++]; r.visible = true; r.position.set(q[1], q[2], q[3]); r.rotation.set(s.t * 5, s.t * 3, 0); scr.m.push(project(q[1], q[2], q[3])); }
  }
  // ---- particles: [type, x, y, z, age, a]
  let n = 0;
  for (const f of s.fx || []) {
    const [ty, x, y, z, age, a] = f;
    const R = rng(Math.floor(x * 73 + y * 151 + z * 37 + (a || 0) * 11));
    if (ty === 'b' || ty === 'p' || ty === 's' || ty === 'c') {     // debris / poof / sparkle / confetti
      const cnt = ty === 'b' ? 14 : ty === 'p' ? 18 : ty === 'c' ? 40 : 10;
      for (let k = 0; k < cnt && n < 2000; k++) {
        const vx = (R() - 0.5) * (ty === 'p' ? 3 : 4.5), vy = ty === 'c' ? 6 + R() * 6 : 2 + R() * 4, vz = (R() - 0.5) * (ty === 'p' ? 3 : 4.5);
        const g = ty === 'p' ? -1.5 : ty === 'c' ? -6 : -14;
        const px = x + vx * age, py = Math.max(ty === 'b' ? y - 0.45 : -99, y + vy * age + 0.5 * g * age * age), pz = z + vz * age;
        const life = ty === 'b' ? 0.9 : ty === 'p' ? 0.8 : ty === 'c' ? 2.4 : 0.5;
        const sc = (ty === 'b' ? 0.16 + R() * 0.1 : ty === 'p' ? 0.28 + age * 0.6 : ty === 'c' ? 0.16 : 0.12) * Math.max(0, 1 - age / life);
        if (sc <= 0.01) continue;
        E.set(age * 6 * R(), age * 5, 0); Q.setFromEuler(E);
        M4.compose(v.set(px, py, pz), Q, S3.setScalar(ty === 'c' ? 1 : sc)); if (ty === 'c') M4.scale(S3.set(0.25, 0.05, 0.15));
        fxMesh.setMatrixAt(n, M4);
        const cc = ty === 'c' ? [0xff4a5a, 0xffd23a, 0x5ad8ff, 0x7ae05a, 0xc08bff][k % 5] : FXCOL[ty === 'p' ? 50 : ty === 's' ? 53 : a] || 0xffffff;
        fxMesh.setColorAt(n, new THREE.Color(cc)); n++;
      }
    } else if (ty === 'd') {        // dust ring from a big impact
      for (let k = 0; k < 36 && n < 2000; k++) {
        const ang = k / 36 * 6.283 + R() * 0.2, r = 1 + age * 9, sc = (0.5 + R() * 0.5) * Math.max(0, 1 - age / 1.1) * 1.2;
        if (sc <= 0.01) continue;
        M4.compose(v.set(x + Math.cos(ang) * r, y + 0.3 + age * 1.2 * R(), z + Math.sin(ang) * r), Q.identity(), S3.setScalar(sc));
        fxMesh.setMatrixAt(n, M4); fxMesh.setColorAt(n, new THREE.Color(FXCOL[52])); n++;
      }
    }
  }
  fxMesh.count = n; fxMesh.instanceMatrix.needsUpdate = true; if (fxMesh.instanceColor) fxMesh.instanceColor.needsUpdate = true;
  for (const q of s.pts || []) scr.q.push(project(q[0], q[1], q[2]));
  if (composer) composer.render(); else renderer.render(scene, camera);
  return { img: renderer.domElement.toDataURL('image/jpeg', 0.92), scr };
};
