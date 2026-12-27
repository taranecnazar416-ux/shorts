const u = (v, q = '') => `/web/index.html?v=${v}${q}`;
module.exports = [
  { id: 'l0', url: u(0), dur: 3, setup: G => { G.cam_ = (t, P) => ({ p: [P.x + 3, 4, P.z + 7], l: [P.x, 1, P.z - 4], fov: 55 }); }, each: (t, i, G) => { G.inp.z = t > .5 ? -1 : 0; } },
  { id: 'l5', url: u(5), dur: 3, setup: G => { G.go([0, 0], [.4, -12], [.4, -21], { fork: 2 }); } },
  { id: 'l9', url: u(9), dur: 6, setup: G => { G.go([0, 0], [.4, -12], [.4, -21], { fork: 3 }); } },
  { id: 'lh', url: u(9), dur: 3, setup: G => { G.awake = 1; G.P.ry = 0; G.P.z = 4; G.cam_ = (t, P) => ({ p: [P.x + 1.2 - t * .4, 1.5, P.z + 4.4], l: [P.x, 1.05, P.z], fov: 36 }); }, each: (t, i, G) => { G.P.ry = .15; } },
  { id: 'lw', url: u(9), dur: 3, setup: G => { G.cam_ = t => ({ p: [22 - t * 3, 15, -45], l: [0, 6, -80], fov: 55 }); G.shr = 45; G.focus = { x: 2, y: 3, z: -72 }; G.hud = 0; document.getElementById('hud').className = 'off'; } },
  { id: 'lb', url: u(9), dur: 9, setup: G => { Object.assign(G.P, { x: 6, z: -120, y: 1.5 }); G.spawnBoss(22); G.boss.wait = .8; G.bossBot = G.auto = true; G.snap = 1; G.off = [0, 6.5, 13]; G.look = [0, 4, -4]; } },
];
