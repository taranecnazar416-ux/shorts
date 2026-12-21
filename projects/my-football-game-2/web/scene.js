// PIXEL STRIKERS II: renders one frame from a state made by Python.
// window.setup(cfg) once, then window.renderFrame(state) -> {img, scr}
import * as THREE from 'three';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { loadRig, RIG, makePlayer, preload, canvasTex } from './player.js';
import { computePose, applyPose } from './pose.js';
import { buildStadium, PW, PH } from './stadium.js';
let W = 1920, H = 1080;
const rng = s => { s >>>= 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); };
const X = x => x - PW / 2, Z = y => y - PH / 2, clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true }); document.body.append(renderer.domElement);
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, W / H, .15, 900);
let ST, sun, ball, marker, cast = [], blobs = [], blades, snow, conf, trophy, dayl, CFG, nets = [];
const LOOK = {
  day: { hdr: 'kloofendal_48d_partly_cloudy_puresky', env: .75, bg: .9, sun: 0xfff0d8, si: 3.4, off: [-38, 62, 44], hemi: .25, exp: .82, fog: 0xb9d3ec, crowd: [.95, .93, .9], sat: 1.12, tint: [1.0, 1.0, .98] },
  sunset: { hdr: 'belfast_sunset_puresky', env: .62, bg: .85, sun: 0xffa45c, si: 2.9, off: [-70, 30, 26], hemi: .28, exp: .95, fog: 0xd99a78, crowd: [.9, .66, .52], sat: 1.14, tint: [1.05, .98, .94] },
  night: { hdr: 'dikhololo_night', env: .22, bg: .35, sun: 0xf4f6ff, si: 2.7, off: [-14, 70, 30], hemi: .3, exp: .95, fog: 0x0a0f1e, crowd: [.27, .29, .38], sat: 1.14, tint: [.98, 1.0, 1.05] },
  snow: { hdr: 'kloofendal_overcast_puresky', env: .95, bg: .75, sun: 0xeaf0ff, si: 1.5, off: [-30, 70, 40], hemi: .4, exp: .8, fog: 0xc4ceda, crowd: [.72, .75, .8], sat: .98, tint: [.97, 1.0, 1.04] },
};
// ------------------------------------------------------------------ pitch
function pitch(style, grass, nor, snowT) {
  const k = 30, w = (PW + 14) * k, h = (PH + 14) * k, o = 7 * k;
  const lines = canvasTex(w, h, g => {                      // r = lines, g = mowing pattern, b = wear
    g.fillStyle = '#000'; g.fillRect(0, 0, w, h); g.globalCompositeOperation = 'lighter';
    g.fillStyle = '#009900'; for (let j = 0; j < 18; j += 2) g.fillRect(o + j * PW * k / 18, 0, PW * k / 18, h); g.fillStyle = '#003300'; for (let j = 0; j < 12; j += 2) g.fillRect(0, o + j * PH * k / 12, w, PH * k / 12);
    for (const [x, y, r] of [[0, 34, 9], [PW, 34, 9], [PW / 2, 34, 6], [11, 34, 3], [PW - 11, 34, 3], [6, 34, 6], [PW - 6, 34, 6]]) { const G = g.createRadialGradient(o + x * k, o + y * k, 0, o + x * k, o + y * k, r * k); G.addColorStop(0, '#000088'); G.addColorStop(1, '#000000'); g.fillStyle = G; g.fillRect(o + (x - r) * k, o + (y - r) * k, 2 * r * k, 2 * r * k); }
    const c = '#ff0000'; g.strokeStyle = c; g.fillStyle = c; g.lineWidth = .13 * k; const L = (a, b, c, d) => { g.beginPath(); g.moveTo(o + a * k, o + b * k); g.lineTo(o + c * k, o + d * k); g.stroke(); }, A = (x, y, r, a, b) => { g.beginPath(); g.arc(o + x * k, o + y * k, r * k, a, b); g.stroke(); }, D = (x, y) => { g.beginPath(); g.arc(o + x * k, o + y * k, .22 * k, 0, 7); g.fill(); };
    g.strokeRect(o, o, PW * k, PH * k); L(PW / 2, 0, PW / 2, PH); A(PW / 2, 34, 9.15, 0, 7); D(PW / 2, 34);
    for (const s of [0, 1]) { const x0 = s ? PW : 0, d = s ? -1 : 1; g.strokeRect(o + Math.min(x0, x0 + d * 16.5) * k, o + (34 - 20.16) * k, 16.5 * k, 40.32 * k); g.strokeRect(o + Math.min(x0, x0 + d * 5.5) * k, o + (34 - 9.16) * k, 5.5 * k, 18.32 * k); D(x0 + d * 11, 34); A(x0 + d * 11, 34, 9.15, s ? Math.PI - .925 : -.925, s ? Math.PI + .925 : .925); A(x0, 0, 1, s ? Math.PI / 2 : 0, s ? Math.PI : Math.PI / 2); A(x0, PH, 1, s ? Math.PI : -Math.PI / 2, s ? Math.PI * 1.5 : 0); }
  }, true); lines.anisotropy = 16;
  const m = new THREE.MeshStandardMaterial({ roughness: .95, map: grass, normalMap: nor, normalScale: new THREE.Vector2(.8, .8) });
  const g = new THREE.PlaneGeometry(PW + 14, PH + 14), uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * (PW + 14) / 2.6, uv.getY(i) * (PH + 14) / 2.6);
  m.onBeforeCompile = s => { s.uniforms.lines = { value: lines }; s.uniforms.snowT = { value: snowT }; s.uniforms.snowy = { value: style === 'snow' ? 1 : 0 }; s.uniforms.grassAvg = { value: new THREE.Color(.105, .165, .035) };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vP; varying float vD;').replace('#include <project_vertex>', `#include <project_vertex>\nvP = vec2(uv.x*2.6/${(PW + 14).toFixed(1)}, uv.y*2.6/${(PH + 14).toFixed(1)}); vD = -mvPosition.z;`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec2 vP; varying float vD; uniform sampler2D lines, snowT; uniform float snowy; uniform vec3 grassAvg;
      float h2(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5); } float ns(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.0-2.0*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y); }`)
      .replace('#include <map_fragment>', `vec4 tx = texture2D(map, vMapUv); float lum = dot(tx.rgb, vec3(.3,.6,.1)); vec3 L = texture2D(lines, vP).rgb; vec2 wp = vP*vec2(${(PW + 14).toFixed(1)}, ${(PH + 14).toFixed(1)});
        float n = ns(wp*.35)*.5 + ns(wp*1.7)*.3 + ns(wp*7.0)*.2; float det = mix(clamp(lum/.12, .35, 2.0), 1.0, smoothstep(12.0, 70.0, vD));
        vec3 gr = vec3(.043,.128,.026)*mix(.72, 1.24, L.g/.8)*(.82+.36*n)*mix(.7, det, .95); gr = mix(gr, vec3(.17,.15,.06)*(.7+.5*n), L.b*.55*smoothstep(.35,.7,n+L.b*.4));
        vec3 sn = texture2D(snowT, vMapUv*.5).rgb*.92; gr = mix(gr, sn, snowy*smoothstep(.22,.46,n)*.93); float ln = smoothstep(.25,.6,L.r)*(.86+.14*ns(wp*22.0)); gr = mix(gr, mix(vec3(.88), vec3(.9,.16,.08), snowy), ln); diffuseColor.rgb = gr;`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\nnormal = normalize(mix(normal, nonPerturbedNormal, smoothstep(8.0, 45.0, vD)*.85));`); };
  const p = new THREE.Mesh(g, m); p.rotation.x = -Math.PI / 2; p.receiveShadow = true; return p;
}
// 3D grass blades in a patch around the point of interest (low cameras only)
function grassBlades(style) {
  const N = 42000, S = 9, g = new THREE.InstancedBufferGeometry(), r = rng(4); g.setAttribute('position', new THREE.Float32BufferAttribute([-.5, 0, 0, .5, 0, 0, 0, 1, 0], 3)); const a = new Float32Array(N * 4); for (let i = 0; i < N; i++) a.set([r() * S, r() * S, r() * 6.283, .5 + r() * .7], i * 4); g.setAttribute('ig', new THREE.InstancedBufferAttribute(a, 4)); g.instanceCount = N;
  const m = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { c: { value: new THREE.Vector2() }, t: { value: 0 }, light: { value: new THREE.Color(1, 1, 1) }, S: { value: S } },
    vertexShader: `attribute vec4 ig; uniform vec2 c; uniform float t, S; varying vec3 col; void main(){ vec2 q = ig.xy + floor((c - ig.xy)/S + .5)*S; float e = 1.0 - smoothstep(S*.36, S*.5, distance(q, c)); float h = .032*ig.w*e; vec3 p = vec3(cos(ig.z),0.0,sin(ig.z))*position.x*.007; p.y = position.y*h; p.xz += position.y*h*.55*vec2(cos(ig.z*3.0), sin(ig.z*5.0)) + position.y*.004*sin(t*2.0+q.x*3.0);
      float st = step(.5, fract((q.x+52.5)/(105.0/9.0))); col = mix(vec3(.024,.078,.013), vec3(.070,.195,.036), position.y)*mix(1.18,.78,st)*(.75+.5*fract(ig.z*3.7)); gl_Position = projectionMatrix*viewMatrix*vec4(q.x+p.x, p.y+.002, q.y+p.z, 1.0); }`,
    fragmentShader: 'uniform vec3 light; varying vec3 col; void main(){ gl_FragColor = vec4(col*light,1.0); }' });
  const b = new THREE.Mesh(g, m); b.frustumCulled = false; b.visible = false; return b;
}
function goal(side) {
  const grp = new THREE.Group(), white = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .25 }), d = side ? 1 : -1, x0 = X(side ? PW : 0), D = 2.1;
  const tube = (a, b, r) => { const v = new THREE.Vector3().subVectors(b, a), m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, v.length(), 14), white); m.position.copy(a).addScaledVector(v, .5); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), v.normalize()); m.castShadow = true; grp.add(m); };
  const V = (x, y, z) => new THREE.Vector3(x0 + d * x, y, z); for (const s of [-3.66, 3.66]) { tube(V(0, 0, s), V(0, 2.44, s), .06); tube(V(0, 2.44, s), V(1.1, 2.44, s), .025); tube(V(1.1, 2.44, s), V(D, 0, s), .025); tube(V(0, 0, s), V(D, 0, s), .025); } tube(V(0, 2.44, -3.72), V(0, 2.44, 3.72), .06); tube(V(D, 0, -3.66), V(D, 0, 3.66), .025);
  const nt = canvasTex(256, 256, (g, w) => { g.strokeStyle = '#fff'; g.lineWidth = 7; for (let i = 0; i <= 4; i++) { g.beginPath(); g.moveTo(i * 64, 0); g.lineTo(i * 64, w); g.moveTo(0, i * 64); g.lineTo(w, i * 64); g.stroke(); } }); nt.wrapS = nt.wrapT = THREE.RepeatWrapping; nt.anisotropy = 16;
  const nm = new THREE.MeshBasicMaterial({ map: nt, transparent: true, side: THREE.DoubleSide, depthWrite: false, opacity: .62 });
  // back net as a grid that bulges when the ball hits it
  const NX = 40, NY = 14, g = new THREE.PlaneGeometry(1, 1, NX, NY), p = g.attributes.position, u = g.attributes.uv, rest = []; for (let i = 0; i < p.count; i++) { const a = u.getX(i), b = u.getY(i), sag = Math.sin(b * Math.PI) * .12; p.setXYZ(i, x0 + d * (1.1 + (D - 1.1) * (1 - b) + sag), 2.44 * b, -3.66 + 7.32 * a); u.setXY(i, a * 7.32 / .5, b * 2.6 / .5); rest.push([p.getX(i), p.getY(i), p.getZ(i)]); }
  const back = new THREE.Mesh(g, nm); back.userData = { rest, d }; back.frustumCulled = false; grp.add(back); nets[side] = back;
  const quad = (pts, uw, uh) => { const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute(pts.flatMap(v => [v.x, v.y, v.z]), 3)); q.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, uw, 0, uw, uh, 0, uh], 2)); q.setIndex([0, 1, 2, 0, 2, 3]); grp.add(new THREE.Mesh(q, nm)); };
  quad([V(0, 2.44, -3.66), V(0, 2.44, 3.66), V(1.1, 2.44, 3.66), V(1.1, 2.44, -3.66)], 14.6, 2.2); for (const s of [-3.66, 3.66]) quad([V(0, 0, s), V(D, 0, s), V(1.1, 2.44, s), V(0, 2.44, s)], 4.2, 4.9); return grp;
}
function bulge(b) { for (const n of nets) { const p = n.geometry.attributes.position, { rest, d } = n.userData; let hit = 0; for (let i = 0; i < rest.length; i++) { const r = rest[i]; let dx = 0; if (b && (b.x - r[0]) * d > -.55 && Math.abs(b.x - r[0]) < 2.4) { const q = Math.exp(-((r[1] - b.y) ** 2 + (r[2] - b.z) ** 2) / .5); dx = Math.max(0, (b.x - r[0]) * d + .2) * q; if (dx > .01) hit = 1; } p.setX(i, r[0] + d * dx); } if (hit || n.userData.dirty) p.needsUpdate = true; n.userData.dirty = hit; } }
// original trophy: three ribbons twist up from a crystal base and hold a gold ball inside a star
function makeTrophy() {
  const g = new THREE.Group(), gold = new THREE.MeshStandardMaterial({ color: 0xffc23a, metalness: 1, roughness: .2, envMapIntensity: 1.8, emissive: 0x9a5c00, emissiveIntensity: .75 }), base = new THREE.MeshStandardMaterial({ color: 0x1233a8, metalness: .3, roughness: .1, emissive: 0x0a1a66, emissiveIntensity: .5 });
  const add = (geo, m, y = 0) => { const q = new THREE.Mesh(geo, m); q.position.y = y; q.castShadow = true; g.add(q); return q; };
  add(new THREE.CylinderGeometry(.075, .092, .05, 6), base, .025); add(new THREE.CylinderGeometry(.062, .072, .014, 6), gold, .057); add(new THREE.CylinderGeometry(.052, .06, .035, 6), base, .08); add(new THREE.CylinderGeometry(.045, .05, .012, 24), gold, .104);
  for (let k = 0; k < 3; k++) { const pts = []; for (let i = 0; i <= 26; i++) { const u = i / 26, a = k * 2.094 + u * 2.7, r = .040 - .022 * Math.sin(Math.min(1, u * 1.35) * Math.PI) + .072 * Math.pow(u, 2.6); pts.push(new THREE.Vector3(Math.cos(a) * r, .11 + u * .21, Math.sin(a) * r)); } const t = add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 60, .0125, 10), gold); }
  const b = add(new THREE.IcosahedronGeometry(.062, 1), gold, .325); b.material = gold.clone(); b.material.flatShading = true;
  const sh = new THREE.Shape(); for (let i = 0; i < 10; i++) { const a = i * Math.PI / 5 + Math.PI / 2, r = i % 2 ? .072 : .135; sh[i ? 'lineTo' : 'moveTo'](Math.cos(a) * r, Math.sin(a) * r); } sh.closePath(); const ho = new THREE.Path(); ho.absarc(0, 0, .064, 0, 6.283, true); sh.holes.push(ho); const sg = new THREE.ExtrudeGeometry(sh, { depth: .018, bevelEnabled: true, bevelSize: .004, bevelThickness: .004, bevelSegments: 2 }); sg.translate(0, 0, -.009); add(sg, gold, .325); return g;
}
function skeletonLook(p) {         // step 1 of the player build: glowing bones and joints
  const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(0x35c8ff).multiplyScalar(1.6) }), j = new THREE.MeshBasicMaterial({ color: new THREE.Color(0xffd84a).multiplyScalar(1.6) });
  p.root.traverse(o => { if (o.isMesh) o.visible = false; });
  for (const [n, b] of Object.entries(p.B)) { const s = new THREE.Mesh(new THREE.SphereGeometry(.026, 14, 10), j); b.add(s); const ends = b.children.filter(c => c.isBone).map(c => c.position.clone()); if (n === 'head') ends.push(new THREE.Vector3(0, .17, .02)); if (n.startsWith('wri')) ends.push(new THREE.Vector3(0, -.15, 0)); if (n.startsWith('ank')) ends.push(new THREE.Vector3(0, -.05, .16));
    for (const e of ends) { const l = e.length(), g = new THREE.CylinderGeometry(.006, .02, l, 5), c = new THREE.Mesh(g, m); c.position.copy(e).multiplyScalar(.5); c.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), e.clone().normalize()); b.add(c); } }
}
// ------------------------------------------------------------------ post: bloom + depth of field + grade, all in one cheap chain
let RT, Q = {}, qs, qc, tri;
const VS = 'varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
function post() {
  const rt = (w, h, o = {}) => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, ...o }); RT = rt(W, H, { samples: 4, depthTexture: new THREE.DepthTexture(W, H, THREE.UnsignedIntType) });
  Q.h1 = rt(W / 2, H / 2, { depthBuffer: false }); Q.a = rt(W / 4, H / 4, { depthBuffer: false }); Q.b = rt(W / 4, H / 4, { depthBuffer: false }); Q.c = rt(W / 8, H / 8, { depthBuffer: false }); Q.d = rt(W / 8, H / 8, { depthBuffer: false }); Q.e = rt(W / 8, H / 8, { depthBuffer: false });
  const M = (fs, un) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: fs, uniforms: un, depthTest: false, depthWrite: false }); tri = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); qs = new THREE.Scene(); qs.add(tri); qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const T = () => ({ value: null }); Q.down = M('uniform sampler2D s; uniform vec2 px; varying vec2 u; void main(){ gl_FragColor = min(vec4(12.0), .25*(texture2D(s,u+px*vec2(-.5,-.5))+texture2D(s,u+px*vec2(.5,-.5))+texture2D(s,u+px*vec2(-.5,.5))+texture2D(s,u+px*vec2(.5,.5)))); }', { s: T(), px: { value: new THREE.Vector2() } });
  Q.blur = M('uniform sampler2D s; uniform vec2 d; varying vec2 u; void main(){ vec4 c = texture2D(s,u)*.196; c += (texture2D(s,u+d*1.41)+texture2D(s,u-d*1.41))*.297; c += (texture2D(s,u+d*3.29)+texture2D(s,u-d*3.29))*.0945; c += (texture2D(s,u+d*5.2)+texture2D(s,u-d*5.2))*.0105; gl_FragColor = c; }', { s: T(), d: { value: new THREE.Vector2() } });
  Q.bright = M('uniform sampler2D s; uniform float th; varying vec2 u; void main(){ vec3 c = texture2D(s,u).rgb; float l = max(c.r,max(c.g,c.b)); gl_FragColor = vec4(c*smoothstep(th, th+.8, l), 1.0); }', { s: T(), th: { value: 1.2 } });
  Q.fin = M(`uniform sampler2D s, dz, bl, gl; uniform float near, far, fd, fa, ex, sat, vig, bloom, time, fade; uniform vec3 tint; varying vec2 u;
    float lz(float z){ return near*far/(far - z*(far-near)); }
    vec3 aces(vec3 x){ const mat3 A = mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777), B = mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602); x = A*x; x = (x*(x+.0245786)-.000090537)/(x*(.983729*x+.432951)+.238081); return clamp(B*x, 0.0, 1.0); }
    void main(){ vec3 c = texture2D(s,u).rgb; float z = lz(texture2D(dz,u).x); if (fa > 0.0) { float k = clamp(abs(z-fd)/max(z,.1)*fa - .08, 0.0, 1.0); vec3 b = texture2D(bl,u).rgb; c = mix(c, b, smoothstep(0.0,.7,k)); }
      c += texture2D(gl,u).rgb*bloom; c = aces(c*ex*tint*1.5); float l = dot(c, vec3(.2126,.7152,.0722)); c = mix(vec3(l), c, sat); vec2 d = u-.5; c *= 1.0 - vig*dot(d,d)*1.25; c = mix(c*12.92, 1.055*pow(c, vec3(1.0/2.4))-.055, step(.0031308, c)); 
      c += (fract(sin(dot(u*vec2(1920.,1080.)+time*60.0, vec2(12.9898,78.233)))*43758.5)-.5)*.012; gl_FragColor = vec4(c, 1.0); }`, { s: T(), dz: T(), bl: T(), gl: T(), near: { value: .15 }, far: { value: 900 }, fd: { value: 10 }, fa: { value: 0 }, ex: { value: 1 }, sat: { value: 1.1 }, vig: { value: .55 }, bloom: { value: .5 }, time: { value: 0 }, fade: { value: 0 }, tint: { value: new THREE.Vector3(1, 1, 1) } });
}
function pass(m, to) { tri.material = m; renderer.setRenderTarget(to); renderer.render(qs, qc); }
function draw(s) {
  const L = LOOK[CFG.style], F = Q.fin.uniforms; renderer.setRenderTarget(RT); renderer.render(scene, camera); const sh = renderer.shadowMap.autoUpdate; renderer.shadowMap.autoUpdate = false;
  const dn = (a, b, w, h) => { Q.down.uniforms.s.value = a.texture; Q.down.uniforms.px.value.set(1 / w, 1 / h); pass(Q.down, b); }, bl = (a, b, w, h) => { const U = Q.blur.uniforms; U.s.value = a.texture; U.d.value.set(1 / w, 0); pass(Q.blur, b); U.s.value = b.texture; U.d.value.set(0, 1 / h); pass(Q.blur, a); };
  dn(RT, Q.h1, W, H); dn(Q.h1, Q.a, W / 2, H / 2); Q.bright.uniforms.s.value = Q.a.texture; Q.bright.uniforms.th.value = CFG.style === 'night' ? 1.0 : 1.7; pass(Q.bright, Q.c); bl(Q.c, Q.d, W / 8, H / 8); bl(Q.c, Q.d, W / 16, H / 16);
  const fa = s.dof ? s.dof[1] : 0; if (fa) { bl(Q.a, Q.b, W / 4, H / 4); if (fa > .8) bl(Q.a, Q.b, W / 6, H / 6); }
  F.s.value = RT.texture; F.dz.value = RT.depthTexture; F.bl.value = Q.a.texture; F.gl.value = Q.c.texture; F.fd.value = s.dof ? s.dof[0] : 10; F.fa.value = fa; F.ex.value = L.exp * (s.ex || 1); F.sat.value = L.sat; F.tint.value.set(...L.tint); F.time.value = s.t % 7; F.bloom.value = CFG.style === 'night' ? .55 : .3; pass(Q.fin, null); renderer.shadowMap.autoUpdate = sh;
}
// ------------------------------------------------------------------ setup
window.setup = async cfg => {
  if (typeof cfg === 'string') cfg = { style: cfg }; CFG = cfg; if (cfg.size) [W, H] = cfg.size; renderer.setSize(W, H); const L = LOOK[cfg.style]; camera.aspect = W / H; renderer.toneMapping = THREE.NoToneMapping; renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const TL = new THREE.TextureLoader(), T = async (u, srgb) => { const t = await TL.loadAsync('assets/' + u); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; };
  await preload(); const env = await new RGBELoader().loadAsync(`assets/${L.hdr}.hdr`); env.mapping = THREE.EquirectangularReflectionMapping; scene.environment = env; scene.environmentIntensity = L.env; scene.background = env; scene.backgroundIntensity = L.bg; if (cfg.style === 'night') scene.background = canvasTex(8, 512, (g, w, h) => { const G = g.createLinearGradient(0, 0, 0, h); G.addColorStop(0, '#02040c'); G.addColorStop(1, '#101c46'); g.fillStyle = G; g.fillRect(0, 0, w, h); }); scene.fog = new THREE.Fog(L.fog, 90, 520);
  scene.add(pitch(cfg.style, await T('grass_diff.jpg', 1), await T('grass_nor.jpg'), await T('snow_diff.jpg', 1)));
  const gc = new THREE.Mesh(new THREE.PlaneGeometry(200, 160), new THREE.MeshStandardMaterial({ color: cfg.style === 'snow' ? 0xb8c0c8 : 0x20303a, roughness: .9 })); gc.rotation.x = -Math.PI / 2; gc.position.y = -.03; gc.receiveShadow = true; scene.add(gc); scene.add(goal(0), goal(1));
  ST = buildStadium(cfg.style, cfg.dim); ST.crowd.uniforms.map.value = await T('crowd.png'); ST.crowd.uniforms.map.value.wrapS = THREE.ClampToEdgeWrapping; ST.light(new THREE.Color(...L.crowd)); scene.add(ST.group);
  scene.add(new THREE.HemisphereLight(cfg.style === 'night' ? 0xb4c6ff : 0xdfeaff, cfg.style === 'night' ? 0x1c3a1c : 0x3a5a2a, L.hemi * 3)); sun = new THREE.DirectionalLight(L.sun, L.si); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -.0002; sun.shadow.normalBias = .02; sun.shadow.radius = 3; scene.add(sun, sun.target);
  if (cfg.style === 'night') for (const [x, z] of [[60, -50], [-60, -50], [60, 50]]) { const l = new THREE.DirectionalLight(0xe8eeff, .75); l.position.set(x, 38, z); scene.add(l); }
  blades = grassBlades(); blades.material.uniforms.light.value.setRGB(...{ day: [2.1, 2.05, 1.7], sunset: [2.2, 1.5, 1.0], night: [1.55, 1.65, 1.6], snow: [1.2, 1.3, 1.35] }[cfg.style]); if (cfg.style !== 'snow') scene.add(blades);
  // players: far and close-up versions share the code but not the mesh
  const lods = [...new Set(cfg.cast.map(c => c.lod || 0))]; for (const l of lods) { await loadRig(`assets/player${l}.bin`); const R = { ...RIG }; cfg.cast.forEach((c, i) => { if ((c.lod || 0) !== l) return; const p = makePlayer({ layers: l ? 14 : 6, tex: l ? 2048 : 1024, ...c }); if (c.mode === 'bones') skeletonLook(p); if (c.mode === 'clay') { const m = new THREE.MeshStandardMaterial({ color: 0xc9ced8, roughness: .6 }); p.root.traverse(o => { if (o.isMesh) { o.material = m; if (!o.isSkinnedMesh) o.visible = false; } }); } p.root.visible = false; scene.add(p.root); cast[i] = p; }); }
  const bt = canvasTex(64, 64, g => { const G = g.createRadialGradient(32, 32, 0, 32, 32, 32); G.addColorStop(0, 'rgba(0,0,0,.62)'); G.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = G; g.fillRect(0, 0, 64, 64); }); for (let i = 0; i <= cast.length; i++) { const b = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: bt, transparent: true, depthWrite: false })); b.rotation.x = -Math.PI / 2; b.position.y = .012; b.visible = false; scene.add(b); blobs.push(b); }
  const gl = await new GLTFLoader().loadAsync('assets/football_1k.gltf'); let bm; gl.scene.traverse(o => { if (o.isMesh) bm = o; }); bm.geometry.computeBoundingSphere(); const bs = bm.geometry.boundingSphere; bm.geometry.translate(-bs.center.x, -bs.center.y, -bs.center.z); bm.geometry.scale(.13 / bs.radius, .13 / bs.radius, .13 / bs.radius); ball = new THREE.Mesh(bm.geometry, bm.material); ball.material.color.setScalar(1.25); ball.castShadow = true; scene.add(ball); { const m = ball.material, f = (1 + Math.sqrt(5)) / 2, l = Math.hypot(1, f), vs = []; for (const a of [-1, 1]) for (const b of [-f, f]) vs.push([0, a, b], [a, b, 0], [b, 0, a]); m.map = null; m.color.set(0xf7f7f4); m.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vO;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvO = position;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vO;').replace('#include <map_fragment>', `vec3 o = normalize(vO); float mx = -1.0; ${vs.map(v => `mx = max(mx, dot(o, vec3(${v.map(x => (x / l).toFixed(5)).join(',')})));`).join('')} diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.02,.10,.55), smoothstep(.925,.935,mx)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(1.0,.55,.05), smoothstep(.978,.984,mx));`); }; }
  marker = new THREE.Mesh(new THREE.ConeGeometry(.2, .3, 4), new THREE.MeshBasicMaterial({ color: new THREE.Color(0x35e0ff).multiplyScalar(1.4) })); marker.rotation.x = Math.PI; scene.add(marker);
  trophy = makeTrophy(); trophy.visible = false; scene.add(trophy);
  const P = (n, size, col) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); const p = new THREE.Points(g, new THREE.PointsMaterial({ size, color: col, transparent: true, opacity: .9, depthWrite: false, map: canvasTex(32, 32, g => { const G = g.createRadialGradient(16, 16, 0, 16, 16, 16); G.addColorStop(0, '#fff'); G.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = G; g.fillRect(0, 0, 32, 32); }) })); p.frustumCulled = false; p.visible = false; scene.add(p); return p; }; snow = P(9000, .13, 0xffffff);
  conf = new THREE.InstancedMesh(new THREE.PlaneGeometry(.09, .14), new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, roughness: .4, metalness: .3 }), 5000); conf.frustumCulled = false; conf.visible = false; const cc = new THREE.Color(), CC = [0xffd84a, 0x35c8ff, 0x1f5fe8, 0xffffff, 0xffb020], rr = rng(8); for (let i = 0; i < 5000; i++) conf.setColorAt(i, cc.set(CC[rr() * 5 | 0])); scene.add(conf);
  post(); return ST.count;
};
// ------------------------------------------------------------------ frame
const v = new THREE.Vector3(), M4 = new THREE.Matrix4(), QQ = new THREE.Quaternion(), E = new THREE.Euler(), S3 = new THREE.Vector3(1, 1, 1);
const project = (x, y, z) => { v.set(x, y, z).project(camera); return [Math.round((v.x + 1) / 2 * W), Math.round((1 - v.y) / 2 * H), v.z < 1 ? 1 : 0]; };
window.renderFrame = s => {
  const c = s.cam; camera.position.set(X(c.p[0]), c.p[1], Z(c.p[2])); camera.up.set(0, 1, 0); camera.lookAt(X(c.l[0]), c.l[1], Z(c.l[2])); if (c.roll) camera.rotateZ(c.roll * Math.PI / 180); camera.fov = c.fov; camera.updateProjectionMatrix(); camera.updateMatrixWorld(true);
  const tx = clamp(X(c.l[0]), -PW / 2, PW / 2), tz = clamp(Z(c.l[2]), -PH / 2, PH / 2 + 8), dist = Math.hypot(camera.position.x - tx, camera.position.y, camera.position.z - tz), half = clamp(dist * .62 * Math.tan(c.fov * Math.PI / 360) * 3, 4.5, 62), L = LOOK[CFG.style];
  sun.target.position.set(tx, 0, tz); sun.position.set(tx + L.off[0], L.off[1], tz + L.off[2]); Object.assign(sun.shadow.camera, { left: -half, right: half, top: half, bottom: -half, near: 5, far: 170 }); sun.shadow.camera.updateProjectionMatrix();
  const low = c.p[1] < 4.5; blades.visible = low; if (low) { v.set(X(c.l[0]) - camera.position.x, 0, Z(c.l[2]) - camera.position.z); const D = v.length(), f = Math.min(D, 4.2); v.normalize(); blades.material.uniforms.c.value.set(camera.position.x + v.x * f, camera.position.z + v.z * f); blades.material.uniforms.t.value = s.t; }
  const scr = { a: {}, b: null }; cast.forEach((p, i) => { p.root.visible = false; blobs[i].visible = false; });
  let lift = null;
  for (const [i, x, y, dir, spd, ph, act, u, w, clip, yy] of s.a || []) {
    const p = cast[i], R = p.root; R.visible = true; R.position.set(X(x), yy || 0, Z(y)); R.rotation.set(0, Math.PI / 2 - dir, 0); applyPose(p, computePose(act || null, u || 0, w ?? 1, ph || 0, spd || 0, s.t, i * 1.7)); 
    const cl = clip ? [new THREE.Plane(new THREE.Vector3(0, 1, 0), -clip[0]), new THREE.Plane(new THREE.Vector3(0, -1, 0), clip[1])] : null; if (cl || p.clipped) { renderer.localClippingEnabled = true; R.traverse(o => { if (o.isMesh) o.material.clippingPlanes = cl; }); p.clipped = !!cl; }
    p.B.pelvis.getWorldPosition(v); blobs[i].visible = !clip || clip[0] <= 0; blobs[i].position.set(v.x, .012, v.z); const bs = 1.35 + Math.max(0, v.y - 1) * 1.2; blobs[i].scale.setScalar(bs); blobs[i].material.opacity = clamp(1.25 - v.y * .5, .15, .85);
    p.B.head.getWorldPosition(v); const hx = v.x, hy = v.y, hz = v.z; scr.a[i] = project(hx, hy + .42, hz).concat(project(X(x), 0, Z(y)).slice(0, 2));
    if (s.trophy && s.trophy.by === i) { const a = p.B.wriL.getWorldPosition(new THREE.Vector3()), b = p.B.wriR.getWorldPosition(new THREE.Vector3()); a.add(b).multiplyScalar(.5); const rq = new THREE.Quaternion(); p.B.chest.getWorldQuaternion(rq); lift = [a, R.rotation.y]; }
    if (s.u === i) { marker.position.set(hx, hy + .72 + Math.sin(s.t * 5) * .04, hz); marker.rotation.y = s.t * 2; }
  }
  marker.visible = s.u != null && s.u >= 0;
  if (s.trophy) { trophy.visible = true; if (lift) { trophy.position.copy(lift[0]); trophy.position.y -= .02; const up = lift[0].y > 1.75 ? 1 : 0; trophy.position.y += up ? .02 : -.16; trophy.scale.setScalar(1.7); trophy.rotation.y = lift[1]; } else { const q = s.trophy; trophy.position.set(X(q.p[0]), q.p[1], Z(q.p[2])); trophy.rotation.y = q.r || 0; trophy.scale.setScalar(q.s || 1); } scr.t = project(trophy.position.x, trophy.position.y + .25, trophy.position.z); } else trophy.visible = false;
  const bb = blobs.at(-1); if (s.b) { ball.visible = bb.visible = true; const [bx, by, bz, r, rd] = s.b; ball.position.set(X(bx), .13 + bz, Z(by)); QQ.setFromAxisAngle(v.set(Math.sin(rd || 0), 0, -Math.cos(rd || 0)), r || 0); ball.quaternion.copy(QQ); bb.position.set(X(bx), .014, Z(by)); bb.scale.setScalar(.5 + bz * .15); bb.material.opacity = clamp(.8 - bz * .12, .15, .8); scr.b = project(X(bx), .13 + bz, Z(by)); bulge(ball.position); } else { ball.visible = bb.visible = false; bulge(null); }
  ST.frame(s);
  if (s.snow) { snow.visible = true; const a = snow.geometry.attributes.position.array, r = rng(3), cx = camera.position.x, cz = camera.position.z; v.set(X(c.l[0]) - cx, 0, Z(c.l[2]) - cz).normalize(); const ox = cx + v.x * 22, oz = cz + v.z * 22; for (let i = 0; i < a.length; i += 3) { const px = r() * 50, pz = r() * 50, py = r() * 26, f = 1.4 + r() * 1.2; const wx = px + Math.sin(s.t * .8 + i) * .6 + s.t * 1.1, wy = ((py - s.t * f) % 26 + 26) % 26; a[i] = ox + (((wx - ox) % 50 + 50) % 50) - 25; a[i + 1] = wy; a[i + 2] = oz + (((pz - oz) % 50 + 50) % 50) - 25; } snow.geometry.attributes.position.needsUpdate = true; } else snow.visible = false;
  if (s.conf) { conf.visible = true; const r = rng(17), n = Math.floor(5000 * Math.min(1, s.conf[0])), age = s.conf[1], cx = X(s.conf[2] ?? c.l[0]), cz = Z(s.conf[3] ?? c.l[2]); conf.count = n; for (let i = 0; i < n; i++) { const a = r() * 6.283, q = Math.sqrt(r()) * 11, f = .9 + r() * 1.1, h0 = 1 + r() * 13, ph = r() * 6.28; let y = h0 + Math.min(age * 3, 3) - age * f; y = y < .02 ? (((y % 14) + 14) % 14) : y; M4.compose(v.set(cx + Math.cos(a) * q + Math.sin(s.t * 1.3 + ph) * .5, y, cz + Math.sin(a) * q + Math.cos(s.t * 1.1 + ph) * .5), QQ.setFromEuler(E.set(s.t * (3 + f) + ph, ph, s.t * 2.4 + ph * 2)), S3); conf.setMatrixAt(i, M4); } conf.instanceMatrix.needsUpdate = true; } else conf.visible = false;
  draw(s); return { img: s.noimg ? '' : renderer.domElement.toDataURL('image/jpeg', .93), scr };
};
