// Helpers for the recorded driver (injected before the game): real key presses that steer towards a point, and smooth film cameras
module.exports = `window.D = {
  sm: (a, b, u) => { u = Math.min(1, Math.max(0, (u - a) / (b - a))); return u * u * (3 - 2 * u); }, mix: (a, b, u) => a + (b - a) * u,
  to(c, x, z, boost, extra = []) { let a = Math.atan2(-(x - c.p.x), -(z - c.p.z)) - c.yaw; a = Math.atan2(Math.sin(a), Math.cos(a)); IO.keys('KeyW', ...(a > .07 ? ['KeyA'] : a < -.07 ? ['KeyD'] : []), ...(boost && Math.abs(a) < .5 ? ['ShiftLeft'] : []), ...extra); return a; },
  path(pts, u) { const n = pts.length - 1, f = Math.min(.99999, Math.max(0, u)) * n, i = Math.floor(f), t = f - i, p = j => pts[Math.min(n, Math.max(0, j))]; return pts[0].map((_, k) => { const a = p(i - 1)[k], b = p(i)[k], c = p(i + 1)[k], d = p(i + 2)[k]; return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t); }); },
  cam(G, pos, look, fov) { G.film = true; G.cam.position.set(...pos); G.cam.up.set(0, 1, 0); G.cam.lookAt(...look); if (fov) { G.cam.fov = fov; G.cam.updateProjectionMatrix(); } },
  skip(n) { IO.draw(false); for (let i = 0; i < n; i++) IO.tick(); }, mem: {},
};`;
