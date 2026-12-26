// Helpers for the recorded players (injected in the page before the game): smooth looking, walking along points, flying cameras
module.exports = `window.Q = {
  sm: (a, b, u) => { u = Math.min(1, Math.max(0, (u - a) / (b - a))); return u * u * (3 - 2 * u); }, mix: (a, b, u) => a + (b - a) * u,
  to: (P, x, y, z, eye = 1.62) => { const dx = x - P.x, dy = y - P.y - eye, dz = z - P.z; return [Math.atan2(-dx, -dz), Math.atan2(dy, Math.hypot(dx, dz))]; },
  turn(P, yaw, pitch, k = .16) { let d = (yaw - P.yaw) % 6.283185; if (d > 3.14159) d -= 6.283185; if (d < -3.14159) d += 6.283185; P.yaw += d * k; P.pitch += (pitch - P.pitch) * k; },
  see(P, x, y, z, k) { const [a, b] = Q.to(P, x, y, z); Q.turn(P, a, b, k); },
  path(pts, u) { const n = pts.length - 1, f = Math.min(.99999, Math.max(0, u)) * n, i = Math.floor(f), t = f - i, p = j => pts[Math.min(n, Math.max(0, j))]; return pts[0].map((_, k) => { const a = p(i - 1)[k], b = p(i)[k], c = p(i + 1)[k], d = p(i + 2)[k]; return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t); }); },
  go(P, IO, pts, st, extra = []) { const p = pts[Math.min(st.i || 0, pts.length - 1)]; if (Math.hypot(p[0] - P.x, p[1] - P.z) < 1.2 && (st.i || 0) < pts.length - 1) st.i = (st.i || 0) + 1; const [a] = Q.to(P, p[0], P.y + 1.62, p[1]); Q.turn(P, a, st.pitch ?? -.08, st.k || .1); const G = window.G, ux = -Math.sin(P.yaw), uz = -Math.cos(P.yaw), sol = Q.solid || (b => b && b !== 10), up = [.55, .95].some(r => sol(G.get(Math.floor(P.x + ux * r), Math.floor(P.y + .3), Math.floor(P.z + uz * r)))); const m = st.last || [P.x, P.z]; st.slow = Math.hypot(P.x - m[0], P.z - m[1]) < .03 ? (st.slow || 0) + 1 : 0; st.last = [P.x, P.z]; IO.keys('KeyW', ...extra, ...(up || st.slow > 3 ? ['Space'] : [])); },
  mem: {},
};`;
