// The new stadium: a closed two-tier bowl with curved corners, billboard crowd, flags, giant screens, roof lights, smoke.
import * as THREE from 'three';
import { canvasTex } from './player.js';
export const PW = 105, PH = 68;
const rng = s => { s >>>= 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); };
const GAP = 7, R0 = 10, CX = PW / 2 + GAP - R0, CZ = PH / 2 + GAP - R0;      // inner edge = rounded rectangle, d = distance outwards
// path samples: [centre x, centre z, normal x, normal z]
const PATH = (() => {
  const P = [], line = (x0, z0, x1, z1, nx, nz, n) => { for (let i = 0; i < n; i++) P.push([x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n, nx, nz]); };
  const arc = (cx, cz, a0, n) => { for (let i = 0; i < n; i++) { const a = a0 + Math.PI / 2 * i / n; P.push([cx, cz, Math.cos(a), Math.sin(a)]); } };
  // near side is +z; split so that the tunnel (|x| < 4) falls on sample points
  line(CX, CZ, 4, CZ, 0, 1, 8); line(4, CZ, -4, CZ, 0, 1, 1); line(-4, CZ, -CX, CZ, 0, 1, 8); arc(-CX, CZ, Math.PI / 2, 9); line(-CX, CZ, -CX, -CZ, -1, 0, 8);
  arc(-CX, -CZ, Math.PI, 9); line(-CX, -CZ, CX, -CZ, 0, -1, 16); arc(CX, -CZ, Math.PI * 1.5, 9); line(CX, -CZ, CX, CZ, 1, 0, 8); arc(CX, CZ, 0, 9); return P;
})();
const at = (p, d) => [p[0] + p[2] * (R0 + d), p[1] + p[3] * (R0 + d)];
const isTunnel = i => PATH[i][3] === 1 && PATH[i][0] === 4;
// sweep a (d, h) profile around the bowl; every segment has a colour; skip(i, j) drops quads
function sweep(profile, cols, skip) {
  const P = [], C = [], c = new THREE.Color(), n = PATH.length;
  for (let j = 0; j < profile.length - 1; j++) {
    const [d0, h0] = profile[j], [d1, h1] = profile[j + 1];
    for (let i = 0; i < n; i++) {
      if (skip && skip(i, j)) continue; const a = PATH[i], b = PATH[(i + 1) % n], [ax, az] = at(a, d0), [bx, bz] = at(b, d0), [cx, cz] = at(b, d1), [dx, dz] = at(a, d1);
      P.push(ax, h0, az, bx, h0, bz, cx, h1, cz, ax, h0, az, cx, h1, cz, dx, h1, dz); const k = typeof cols === 'function' ? cols(j, i) : cols; c.set(k); for (let q = 0; q < 6; q++) C.push(c.r, c.g, c.b);
    }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.computeVertexNormals(); return g;
}
const seats = (d0, h0, rows, rd, rh) => { const p = [[d0, h0]]; for (let r = 0; r < rows; r++) { p.push([d0 + r * rd, h0 + (r + 1) * rh]); p.push([d0 + (r + 1) * rd, h0 + (r + 1) * rh]); } return p; };
const T1 = { d: 0, h: .9, rows: 20, rd: .85, rh: .43 }, T2 = { d: 15.5, h: 13.2, rows: 20, rd: .85, rh: .6 };

export function buildStadium(style, dim) {
  const night = style === 'night', grp = new THREE.Group(), up = {};
  const M = (p) => new THREE.MeshStandardMaterial({ roughness: .85, side: THREE.DoubleSide, ...p });
  const seatC = (j, i) => j % 2 ? (night ? 0x4a5060 : 0x9aa0ab) : ((PATH[i][0] < 0 ? 0x1d4fd0 : 0xb8232d));
  const bowl = new THREE.Mesh(sweep(seats(T1.d, T1.h, T1.rows, T1.rd, T1.rh), seatC, (i, j) => isTunnel(i) && j < 16), M({ vertexColors: true })); bowl.receiveShadow = true; grp.add(bowl);
  grp.add(new THREE.Mesh(sweep(seats(T2.d, T2.h, T2.rows, T2.rd, T2.rh), seatC), M({ vertexColors: true })));
  // walls: podium front, gap between tiers, upper fascia, back wall
  grp.add(new THREE.Mesh(sweep([[0, 0], [0, .9]], 0x1a1f2c, i => isTunnel(i)), M({ vertexColors: true })));
  grp.add(new THREE.Mesh(sweep([[17, 9.5], [17.6, 9.5], [17.6, 13.2], [15.5, 13.2]], 0x232733), M({ vertexColors: true })));
  grp.add(new THREE.Mesh(sweep([[32.5, 25.2], [33.5, 25.2], [33.5, 34]], night ? 0x1b1f2a : 0x4a5160), M({ vertexColors: true })));
  // LED ribbon on the upper tier + pitch-side boards
  const words = ['PIXEL STRIKERS 3', 'MADE WITH AI', 'MOBILE EDITION', 'TEN  VS  SEVEN'];
  const ad = canvasTex(4096, 64, (g, w, h) => { const G = g.createLinearGradient(0, 0, w, 0); ['#0a1660', '#5a0fa0', '#0a1660', '#a0123c', '#0a1660'].forEach((c, i) => G.addColorStop(i / 4, c)); g.fillStyle = G; g.fillRect(0, 0, w, h); g.font = '900 44px sans-serif'; g.textBaseline = 'middle'; for (let i = 0; i < 8; i++) { g.fillStyle = i % 2 ? '#ffd84a' : '#ffffff'; g.fillText(words[i % 4], 30 + i * 512, h / 2 + 3); g.fillStyle = '#35c8ff'; g.fillRect(480 + i * 512, 22, 10, 10); g.fillRect(492 + i * 512, 34, 10, 10); } });
  ad.wrapS = THREE.RepeatWrapping; const adM = new THREE.MeshBasicMaterial({ map: ad, side: THREE.DoubleSide }); adM.color.setScalar(night ? 1.5 : 1.1);
  const rib = (d, h0, h1, rep) => { const P = [], U = [], n = PATH.length; let u = 0; for (let i = 0; i < n; i++) { const [ax, az] = at(PATH[i], d), [bx, bz] = at(PATH[(i + 1) % n], d), l = Math.hypot(ax - bx, az - bz), u1 = u + l / rep; P.push(ax, h0, az, bx, h0, bz, bx, h1, bz, ax, h0, az, bx, h1, bz, ax, h1, az); U.push(u, 0, u1, 0, u1, 1, u, 0, u1, 1, u, 1); u = u1; } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); return new THREE.Mesh(g, adM); };
  grp.add(rib(15.45, 12.3, 13.5, 76));
  for (const [x, z, len, ry] of [[0, -(PH / 2 + 4), PW + 4, 0], [-(PW / 4 + 2), PH / 2 + 4, PW / 2 - 4, Math.PI], [PW / 4 + 2, PH / 2 + 4, PW / 2 - 4, Math.PI], [-(PW / 2 + 5), -21, 26, Math.PI / 2], [-(PW / 2 + 5), 21, 26, Math.PI / 2], [PW / 2 + 5, -21, 26, -Math.PI / 2], [PW / 2 + 5, 21, 26, -Math.PI / 2]]) {
    const g = new THREE.PlaneGeometry(len, .95), uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setX(i, uv.getX(i) * len / 62); const b = new THREE.Mesh(g, adM); b.position.set(x, .5, z); b.rotation.y = ry; b.castShadow = true; grp.add(b);
  }
  // roof ring with light strips
  const rm = M({ color: night ? 0x2a2f3c : 0xd6dae2, roughness: .5, metalness: .3 }), under = M({ vertexColors: true, roughness: .7 });
  grp.add(new THREE.Mesh(sweep([[35, 35.6], [3, 32.8]], 0xffffff), rm)); grp.add(new THREE.Mesh(sweep([[33.5, 34], [3, 31.4], [3, 32.8]], night ? 0x20242f : 0x7c8494), under));
  const lamp = new THREE.MeshBasicMaterial({ color: 0xfff3dc, side: THREE.DoubleSide }); lamp.color.multiplyScalar(night ? 7 : style === 'day' ? 1.6 : 3.5);
  grp.add(new THREE.Mesh(sweep([[3.4, 31.36], [4.3, 31.42]], 0xffffff, i => i % 2 === 1), lamp)); if (night) grp.add(new THREE.Mesh(sweep([[14, 32.2], [14.5, 32.25]], 0xffffff), lamp));
  // trusses
  const tm = M({ color: 0x3a404e, metalness: .5, roughness: .4 }); for (let i = 0; i < PATH.length; i += 2) { const p = PATH[i], [ax, az] = at(p, 4), [bx, bz] = at(p, 33), v0 = new THREE.Vector3(ax, 32, az), v1 = new THREE.Vector3(bx, 34, bz), b = new THREE.Mesh(new THREE.BoxGeometry(.3, .9, v0.distanceTo(v1)), tm); b.position.copy(v0).lerp(v1, .5); b.position.y -= .6; b.lookAt(v1); grp.add(b); }
  // tunnel
  const zt = PH / 2 + GAP, tw = M({ color: 0x2b303c, roughness: .6 }), box = (w, h, d, x, y, z, m) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); b.position.set(x, y, z); b.receiveShadow = true; grp.add(b); return b; };
  box(.5, 4.2, 22, -4, 2.1, zt + 11, tw); box(.5, 4.2, 22, 4, 2.1, zt + 11, tw); box(8.5, .5, 22, 0, 4.3, zt + 11, tw); box(8.5, 4.2, .4, 0, 2.1, zt + 22, tw); box(7.5, .04, 22, 0, 0, zt + 11, M({ color: 0x1747b8, roughness: .7 }));
  for (let k = 0; k < 5; k++) { const l = box(3.6, .06, .5, 0, 4.0, zt + 2 + k * 4.4, new THREE.MeshBasicMaterial({ color: new THREE.Color(0xfff3dc).multiplyScalar(3) })); if (k % 2 === 0) { const p = new THREE.PointLight(0xfff0dc, 40, 14, 1.6); p.position.set(0, 3.4, zt + 2 + k * 4.4); grp.add(p); } }
  const tt = canvasTex(1024, 128, (g, w, h) => { g.fillStyle = '#0d1a5c'; g.fillRect(0, 0, w, h); g.fillStyle = '#fff'; g.font = '900 78px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('PIXEL STRIKERS 3', w / 2, h / 2 + 5); }); const sign = new THREE.Mesh(new THREE.PlaneGeometry(8.5, 1.06), new THREE.MeshBasicMaterial({ map: tt })); sign.position.set(0, 4.7, zt - .02); sign.rotation.y = Math.PI; grp.add(sign);
  // dugouts
  for (const sx of [-1, 1]) { const g = new THREE.CylinderGeometry(1.5, 1.5, 9, 16, 1, true, Math.PI * .5, Math.PI * .75); g.rotateZ(Math.PI / 2); const d = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: 0xaecbf2, transparent: true, opacity: .35, roughness: .08, metalness: .2, side: THREE.DoubleSide })); d.position.set(sx * 13, .9, PH / 2 + 5.6); grp.add(d); for (let k = 0; k < 7; k++) box(.8, .9, .7, sx * 13 - 3.6 + k * 1.2, .5, PH / 2 + 6, M({ color: 0x20305e })); }
  // giant screens
  const sc = document.createElement('canvas'); sc.width = 1024; sc.height = 420; const sT = new THREE.CanvasTexture(sc); sT.colorSpace = THREE.SRGBColorSpace; sT.anisotropy = 4; const sM = new THREE.MeshBasicMaterial({ map: sT }); sM.color.setScalar(night ? 1.7 : 1.25); let last = '';
  for (const sx of [-1, 1]) { const g = new THREE.Group(); const s = new THREE.Mesh(new THREE.PlaneGeometry(24, 9.8), sM), f = new THREE.Mesh(new THREE.BoxGeometry(25, 10.8, .8), M({ color: 0x14171f })); f.position.z = -.45; g.add(s, f); g.position.set(sx * (PW / 2 + 22), 26.4, 0); g.rotation.set(0, -sx * Math.PI / 2, 0, 'YXZ'); g.rotation.x = .16; grp.add(g); }
  up.screen = o => {
    const k = JSON.stringify(o); if (k === last) return; last = k; const g = sc.getContext('2d'), w = 1024, h = 420; const G = g.createLinearGradient(0, 0, w, h); G.addColorStop(0, '#0b1a6a'); G.addColorStop(1, o.hot ? '#c01a4c' : '#1a0b4a'); g.fillStyle = G; g.fillRect(0, 0, w, h); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#fff';
    if (o.big) { g.font = `900 ${o.big.length > 7 ? 130 : 210}px sans-serif`; g.fillText(o.big, w / 2, h / 2 + 10); return void (sT.needsUpdate = true); }
    g.font = '900 60px sans-serif'; g.fillText(o.top || 'PIXEL STRIKERS 3', w / 2, 58); g.font = '900 96px sans-serif'; g.fillText(o.h || 'TEN', 190, 200); g.fillText(o.a || 'SEV', w - 190, 200); g.fillStyle = '#ffd84a'; g.font = '900 190px sans-serif'; g.fillText(`${o.s ? o.s[0] : 0}-${o.s ? o.s[1] : 0}`, w / 2, 215); g.fillStyle = '#9fd4ff'; g.font = '900 64px sans-serif'; g.fillText(o.time || '', w / 2, 368); sT.needsUpdate = true;
  }; up.screen({});
  // ---- crowd: billboards from the pre-rendered atlas
  const r = rng(11), I = [], put = (T, near) => {
    for (let k = 0; k < T.rows; k++) { const d = T.d + (k + .55) * T.rd, y = T.h + (k + 1) * T.rh; let carry = 0;
      for (let i = 0; i < PATH.length; i++) { const [ax, az] = at(PATH[i], d), [bx, bz] = at(PATH[(i + 1) % PATH.length], d), l = Math.hypot(bx - ax, bz - az); if (T === T1 && k < 8 && isTunnel(i)) continue;
        for (let s = carry; s < l; s += .56) { const u = s / l, x = ax + (bx - ax) * u + (r() - .5) * .12, z = az + (bz - az) * u; if (r() < (near.empty ?? .05)) continue; if (Math.abs(x) < 9 && z > 0 && T === T2) continue;
          if (T === T1 && k % 20 === 19) continue; const q = r(), home = x < 0; const look = q < .56 ? (home ? 0 : 1) : q < .74 ? 2 : q < .9 ? 3 : (home ? 1 : 0); I.push(x, y, z, look, r() * 8 | 0, r(), .92 + r() * .16); } carry = Math.max(0, carry + Math.ceil((l - carry) / .56) * .56 - l); } }
  }; put(T1, dim || {}); put(T2, dim || {});
  const n = I.length / 7, base = new THREE.PlaneGeometry(1.24, 2.48); base.translate(0, 1.2, 0); const ig = new THREE.InstancedBufferGeometry(); ig.index = base.index; ig.attributes.position = base.attributes.position; ig.attributes.uv = base.attributes.uv; ig.instanceCount = n;
  const A = new Float32Array(n * 3), Bf = new Float32Array(n * 4); for (let i = 0; i < n; i++) { A.set([I[i * 7], I[i * 7 + 1], I[i * 7 + 2]], i * 3); Bf.set([I[i * 7 + 3], I[i * 7 + 4], I[i * 7 + 5], I[i * 7 + 6]], i * 4); }
  ig.setAttribute('ip', new THREE.InstancedBufferAttribute(A, 3)); ig.setAttribute('im', new THREE.InstancedBufferAttribute(Bf, 4));
  const tex = up.crowdTex; const cm = new THREE.ShaderMaterial({ uniforms: { map: { value: null }, t: { value: 0 }, hype: { value: .2 }, light: { value: new THREE.Color(1, 1, 1) }, wave: { value: -9 }, ph: { value: 0 } }, side: THREE.DoubleSide,
    vertexShader: `attribute vec3 ip; attribute vec4 im; uniform float t, hype; varying vec2 vUv, vq; varying float sh, sd; 
      void main(){ vq = uv; sd = im.z; float ph = im.z*6.283, f = 5.2 + im.z*2.4; float act = step(im.z*0.93+0.04, hype); float s = sin(t*f+ph);
        float up = max(step(0.15, s)*act, step(0.985, sin(t*0.7+ph*3.0))); float hop = max(0.0, s)*0.32*act*hype;
        vec2 d = normalize(cameraPosition.xz - ip.xz); vec3 rt = vec3(d.y, 0.0, -d.x); vec3 p = ip + rt*position.x*im.w + vec3(0.0, position.y*im.w + hop, 0.0); p.xz += rt.xz*sin(t*1.1+ph)*0.05;
        vUv = vec2((im.y+uv.x)/8.0, 1.0-(im.x*2.0+up+1.0-uv.y)/8.0); sh = 0.72 + 0.28*fract(im.z*7.3); gl_Position = projectionMatrix*viewMatrix*vec4(p,1.0); }`,
    fragmentShader: `uniform sampler2D map; uniform vec3 light; uniform float ph, t; varying vec2 vUv, vq; varying float sh, sd; void main(){ vec4 c = texture2D(map, vUv); float a = step(fract(sd*17.3), ph*.55); float k = a*smoothstep(.075, .0, length((vq-vec2(.5+.2*(fract(sd*5.1)-.5), .72))*vec2(1.0,2.0)))*(.75+.25*sin(t*3.0+sd*40.0)); if(c.a<0.5 && k<.04) discard; vec3 q = c.a<0.5 ? vec3(0.0) : pow(c.rgb/max(c.a,0.01), vec3(2.2))*light*sh; gl_FragColor = vec4(q + k*vec3(5.0,5.6,7.0), 1.0); }` });
  const crowd = new THREE.Mesh(ig, cm); crowd.frustumCulled = false; grp.add(crowd); up.crowd = cm; up.count = n;
  // ---- waving flags
  const fl = []; for (let k = 0; k < 90; k++) { const i = r() * PATH.length | 0, T = r() < .55 ? T1 : T2, row = 2 + r() * 14 | 0, [x, z] = at(PATH[i], T.d + row * T.rd); if (Math.abs(x) < 9 && z > 0) continue; fl.push([x + (r() - .5) * 4, T.h + row * T.rh + 1.7, z + (r() - .5) * 4, r() * 6.28, x < 0 ? (r() < .7 ? 0 : 2) : (r() < .7 ? 1 : 3), 1.6 + r() * 1.6]); }
  const fg = new THREE.PlaneGeometry(1.5, 1, 10, 4); fg.translate(.75, 1.1, 0); const fi = new THREE.InstancedBufferGeometry(); fi.index = fg.index; fi.attributes.position = fg.attributes.position; fi.attributes.uv = fg.attributes.uv; fi.instanceCount = fl.length;
  fi.setAttribute('ip', new THREE.InstancedBufferAttribute(new Float32Array(fl.flatMap(f => f.slice(0, 3))), 3)); fi.setAttribute('im', new THREE.InstancedBufferAttribute(new Float32Array(fl.flatMap(f => f.slice(3))), 3));
  const fT = canvasTex(1024, 170, (g, w, h) => { const c = w / 4; g.fillStyle = '#1f5fe8'; g.fillRect(0, 0, c, h); g.fillStyle = '#fff'; g.fillRect(0, h * .38, c, h * .24); g.fillStyle = '#35c8ff'; g.fillRect(c * .42, h * .3, 40, 68);
    g.fillStyle = '#d8202c'; g.fillRect(c, 0, c + 1, h); g.fillStyle = '#ffd23c'; g.fillRect(c, h * .36, c, h * .28); g.font = '900 150px sans-serif'; g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('7', c * 1.5, h * .53); g.fillStyle = '#fff'; g.fillRect(c * 2, 0, c, h); g.fillStyle = '#1f5fe8'; for (let i = 0; i < 6; i++) for (let j = 0; j < 4; j++) if ((i + j) % 2) g.fillRect(c * 2 + i * c / 6, j * h / 4, c / 6, h / 4); g.fillStyle = '#b8151f'; g.fillRect(c * 3, 0, c, h); g.fillStyle = '#17171b'; g.fillRect(c * 3, h * .36, c, h * .28); });
  const fm = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { map: { value: fT }, t: cm.uniforms.t, light: cm.uniforms.light, hype: cm.uniforms.hype }, vertexShader: `attribute vec3 ip; attribute vec3 im; uniform float t,hype; varying vec2 vUv; varying float s; void main(){ vec3 p = position*im.z; float a = sin(t*(1.6+hype)+im.x)*0.55; float w = sin(uv.x*7.0 - t*7.0 + im.x)*uv.x; p.z += w*0.28*im.z; p.xy = mat2(cos(a),sin(a),-sin(a),cos(a))*p.xy; vec2 d = normalize(cameraPosition.xz-ip.xz); vec3 q = ip + vec3(d.y,0.0,-d.x)*p.x + vec3(0.0,p.y,0.0) + vec3(d.x,0.0,d.y)*p.z; vUv = vec2((im.y+uv.x*0.98+0.01)/4.0, uv.y); s = 0.8+0.25*cos(uv.x*7.0 - t*7.0 + im.x); gl_Position = projectionMatrix*viewMatrix*vec4(q,1.0); }`,
    fragmentShader: `uniform sampler2D map; uniform vec3 light; varying vec2 vUv; varying float s; void main(){ gl_FragColor = vec4(texture2D(map,vUv).rgb*light*s,1.0); }` });
  const flags = new THREE.Mesh(fi, fm); flags.frustumCulled = false; grp.add(flags);
  // ---- coloured smoke in the stands
  const pT = canvasTex(128, 128, (g, w) => { const G = g.createRadialGradient(64, 64, 0, 64, 64, 64); G.addColorStop(0, 'rgba(255,255,255,.55)'); G.addColorStop(.5, 'rgba(255,255,255,.22)'); G.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = G; g.fillRect(0, 0, w, w); });
  const sm = [], em = [[-34, -38.5, 0x2f7bff], [-14, -38.5, 0xffffff], [14, -38.5, 0xffb43c], [36, -38.5, 0xff3030], [-58, -12, 0x2f7bff], [58, 14, 0xff3030]]; em.forEach(([x, z, c], e) => { for (let k = 0; k < 9; k++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: pT, color: c, transparent: true, depthWrite: false, opacity: 0 })); s.userData = { x, z, k: k / 9, e }; grp.add(s); sm.push(s); } });
  up.frame = s => { cm.uniforms.t.value = s.t; cm.uniforms.hype.value = s.hype ?? .25; cm.uniforms.ph.value = s.lights || 0; ad.offset.x = (s.t * .035) % 1; if (s.scr) up.screen(s.scr);
    for (const p of sm) { const q = p.userData, u = (s.t * .16 + q.k + q.e * .37) % 1, a = s.smoke || 0; p.visible = a > 0; if (!a) continue; p.position.set(q.x + Math.sin(u * 5 + q.e) * 2 + u * 7, 1.5 + u * 13, q.z + u * 1.5); p.scale.setScalar(3 + u * 11); p.material.opacity = a * (night ? .42 : .7) * Math.min(1, u * 6) * (1 - u); p.material.rotation = u * 2 + q.k * 6; } };
  up.light = c => cm.uniforms.light.value.copy(c); up.group = grp; return up;
}
