// Thumbnail: Biscuit gliding in front, Gerald with the golden chicken, the whale above, Box Town and the wall of rain behind
import { THREE, stage, C, PARTY, rng, part, pose, put, cloud } from './core.js';
import * as LD from './land.js';
import { makeAnimal, BISCUIT, GERALD, look, whale, parcel, umbrella } from './kit.js';
let B, G, A, R, w, ps = [];
export function build(c) {
  LD.build(c); B = makeAnimal({ ...BISCUIT, umb: [0xffc917, 0xffffff] }); G = makeAnimal(GERALD); A = makeAnimal(look(2)); R = makeAnimal(look(0)); w = whale(); stage.add(B.root, G.root, A.root, R.root, w); for (let i = 0; i < 4; i++) { const p = parcel(1.3, ['tan', 'must', 'teal', 'tan'][i], { art: 'label' }), u = umbrella([[0xff5b4a, 0xfff3dc], [0x2fa8ff, 0xffffff]][i % 2]); const g = new THREE.Group(); u.position.y = 2.4; g.add(p, u); ps.push(g); stage.add(g); }
}
export function frame(s) {
  C.place(0, 3, 0, 0); LD.grass(0, 10, 30); LD.rainWall(30, -30, 46); C.pn = 6;
  put(B, -2.15, .1, 10.9, .3, 1.32); B.gun('umb'); pose(B, 'glide', .6, { gun: 'umb', face: 'joy' });
  put(G, 2.35, 0, 10.9, -.3, 1.3); G.wear(['top']); G.gun('chicken'); pose(G, 'flex', .3, { gun: 'chicken', face: 'smug' });
  put(A, -5.0, 0, 6.4, .5, 1); A.gun('tape'); pose(A, 'runaim', .5, { gun: 'tape', face: 'shock' }); put(R, 5.2, 0, 6.0, -.6, 1); pose(R, 'run', .3, { face: 'shock' }); R.gun(null);
  w.position.set(0, 5.6, -13); w.rotation.set(0, .55, .06); w.swim(.6);
  ps.forEach((p, i) => { p.position.set([-8.5, 5.4, 8.6, -5][i], [7.5, 8.3, 5.2, 11][i], [-4, -6, -3, -9][i]); p.rotation.set(0, i, .1); });
  for (let i = 0; i < 260; i++) { const r = rng(i + 4); part((r() - .5) * 18, r() * 9, 2 + r() * 7, .09, PARTY[i % 6], r() * 6, r() * 6, 1, .16, .7); }
  C.cam([0, 1.35, 15.8], [0, 2.35, 5], 46, -2); C.half = 22; C.dof = [5, .3];
}
