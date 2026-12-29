// Thumbnail: the lobby behind, Gary shocked in front, a banana friend, a kart-coloured duck and the lonely first block
import * as LB from './w_lobby.js';
import { THREE, scene, C, mat, box, ball, grp, at, makeAvatar, randomLook, pose, put, GARY, burst, part, PARTY, rng, coin } from './core.js';
let G, F = [], K, D;
export async function build(cfg) {
  LB.build({ ...cfg, crew: 1 }); G = makeAvatar({ ...GARY, wear: ['crown'] }); G.wear(['crown']); scene.add(G.root); for (const L of [{ ...randomLook(4), skin: 0x9fd8ff, banana: 1 }, { ...randomLook(9), skin: 0xffa3c7, top: 0xff4f6d, hat: 'phones', hair: 'bowl', hairc: 0x3a2417 }, { ...randomLook(12), skin: 0xb7f08a, top: 0xffb319, hat: 'prop' }, { ...randomLook(3), skin: 0xffc49a, top: 0x2fb5ff, hat: 'horns', hair: 'spike', hairc: 0x1c1c26 }]) { const a = makeAvatar(L); scene.add(a.root); F.push(a); }
  D = new THREE.Group(); const y = mat(0xffd21f, { roughness: .25, clearcoat: 1 }), o = mat(0xff8a1f), k = mat(0x17131f, { roughness: .1 }); D.add(ball(5, y, [0, 3.4, 0], [1, .72, 1.25]), ball(3.1, y, [0, 8.6, 3.4]), ball(1, o, [0, 8.2, 6.5], [1.5, .32, 1.15]), ball(1, o, [0, 7.8, 6.3], [1.2, .26, .95])); for (const s of [-1, 1]) D.add(ball(.52, k, [s * 1.35, 9.6, 6.0]), ball(.17, 0xffffff, [s * 1.35 + .16, 9.82, 6.44])); scene.add(D);
}
export function frame(s) {
  LB.frame({ shot: 'crowd', t: 1, u: .5, pop: 99, gx: 500 }); at(D, 13.5, -4, -26, -.4, 1.5);
  put(F[0], -1.15, 0, 11.6, .1); pose(F[0], 'cheer', .3, { face: 'joy' }); put(F[1], -3.6, 0, 11.4, .35); pose(F[1], 'wave', .4, { face: 'happy' }); put(F[2], -5.6, 0, 9.6, .4); pose(F[2], 'cheer', .25, { face: 'joy' }); put(F[3], 7.3, 0, 7.4, -.5); pose(F[3], 'wave', .8, { face: 'happy' });
  put(G, 1.75, -.25, 14.3, -.16); pose(G, 'cheer', .12, { face: 'shock' }); C.cam([.2, 1.35, 18.2], [.3, 2.05, 8], 42, -2); C.focus = [0, 0, 11]; C.half = 14; C.dof = [4.9, .25]; for (let i = 0; i < 60; i++) { const r = rng(i + 31), x = (r() - .5) * 13; part(x, .8 + r() * 5, 6 + r() * 6, .13, PARTY[i % 6], r() * 6, r() * 6, 1, .3, .7); }
}
