// Pictures for the thumbnail: the bad potato and Sir Spud.
const u = (v, x = '') => `/web/index.html?v=${v}${x}`, NOHUD = '#hud{display:none}';
module.exports = [
  { id: 'tha', url: u(0), css: NOHUD, dur: .4, setup: G => { G.coins.forEach(c => { c.on = false; c.m.visible = false; }); G.foes.forEach(f => { f.on = false; f.g.visible = false; }); G.god = 1; G.P.z = 3; G.P.ry = 0; G.cam_ = t => ({ p: [.5, 1.6, 7.4], l: [0, 1.15, 3], fov: 40 }); } },
  { id: 'thb', url: u(9), css: NOHUD, dur: .7, setup: G => { G.coins.forEach(c => { c.on = false; c.m.visible = false; }); G.foes.forEach(f => { f.on = false; f.g.visible = false; }); G.god = 1; G.awake = 1; G.dance = 0; G.P.z = 3; G.P.ry = .15; G.cam_ = t => ({ p: [.9, 1.0, 7.2], l: [0, 1.32, 3], fov: 40 }); }, each: (t, i, G) => { G.happy = true; } },
];
