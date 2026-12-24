// Thumbnail: a battle over the island. Biscuit leaps off a cardboard ramp with the confetti cannon, Gerald holds the tower, the whale drops players
import { THREE, stage, C, PARTY, rng, part, pose, put, at } from './core.js';
import * as LD from './land.js';
import { makeAnimal, BISCUIT, GERALD, look, whale, piece, bake } from './kit.js';
let B, G, D = [], w;
export function build(c) {
  LD.build(c); B = makeAnimal(BISCUIT); G = makeAnimal(GERALD); w = whale(); stage.add(B.root, G.root, w); const U = [[0xff5b4a, 0xfff3dc], [0xffc917, 0xffffff], [0x35c06a, 0xfff3dc], [0xf05cc0, 0xffffff], [0x7a4dff, 0xffffff]]; for (let i = 0; i < 5; i++) { const a = makeAnimal({ ...look(i), umb: U[i] }); stage.add(a.root); D.push(a); }
  const L = new THREE.Group(); const add = (k, i, x, y, z, ry) => { const p = piece(k, i); p.position.set(x, y, z); p.rotation.y = ry; L.add(p); };
  for (let y = -2; y < 0; y++) { add('wall', y + 4, 5.4, y * 3.4, -1, -.35); add('wall', y + 7, 3.0, y * 3.4, -2.6, 1.22); } add('floor', 2, 4.9, 0, -2.8, -.35); add('ramp', 1, -5.6, -3.4, -2.2, -2.2); add('floor', 0, -8.6, -3.4, -4.4, -2.2); stage.add(bake(L));
}
export function frame(s) {
  C.place(60, 27, 66, .735); C.pn = 6;
  put(B, -1.75, -1.0, 1.9, .84, 1.62); B.gun('confetti'); pose(B, 'runaim', .22, { gun: 'confetti', face: 'joy' }); B.root.rotation.z = .1;
  put(G, 4.7, .12, -1.6, -.5, 1.62); G.wear(['top']); G.gun('chicken'); pose(G, 'flex', .3, { gun: 'chicken', face: 'smug' });
  w.position.set(8.5, 18.3, -58); w.rotation.set(0, -.85, .05); w.swim(.6);
  D.forEach((a, i) => { put(a, [1.6, 13.4, -15.5, 14.2, -11][i], [3.1, 10.2, 1.6, 5.2, 1.0][i], [-14, -24, -16, -15, -24][i], [.4, -.3, .7, -.6, -.4][i], 1.15); a.gun('umb'); pose(a, 'glide', i * .5, { gun: 'umb', face: ['joy', 'happy', 'shock'][i % 3] }); });
  for (let i = 0; i < 170; i++) { const r = rng(i + 4), k = r() ** .7, a = (r() - .5) * 1.1, R = 1 + k * 8; part(-.2 + Math.sin(1.1 + a) * R, .7 + (r() - .55) * k * 4.2, 2.6 + Math.cos(1.1 + a) * R * .5, .13, PARTY[i % 6], r() * 6, r() * 6, 1, .16, .7); }
  C.cam([0, 1.5, 9.4], [.2, .55, 0], 50, -3); C.half = 22; C.dof = [8, .06];
}
