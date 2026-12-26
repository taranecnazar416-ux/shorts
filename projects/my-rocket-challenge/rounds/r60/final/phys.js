// NITRO QUACK 1/3: how things move. No pictures in this file, only numbers
import * as T from 'three';
export const W = 44, L = 60, H = 22, RC = 18, RF = 6.5, GW = 11, GH = 7.4, GD = 8.5;
export const V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z), Y = V(0, 1, 0), rnd = (a, b) => a + Math.random() * (b - a), clamp = (v, a, b) => Math.max(a, Math.min(b, v)), damp = (k, dt) => 1 - Math.exp(-k * dt), rv = (s, y = 0) => V(rnd(-1, 1), rnd(-1, 1) + y, rnd(-1, 1)).multiplyScalar(s);
export const K = { grav: 24, bgrav: 14.5, br: 1.9, rest: .6, grip: 9, top: 42, aim: .5, hit: 1.05 };           // the toys play with these numbers
export const G = window.G = { score: [0, 0], time: 180, state: 'load', t: 0, ballCam: true, auto: false, cars: [], pads: [], stats: { hits: 0, demos: 0, saves: 0, air: 0 }, slow: 1, shake: 0, flash: 0, kick: 0, toys: {}, K };
export const on = {}; const ev = (n, ...a) => on[n] && on[n](...a);                         // the other files hang their reactions here
// ---------------------------------------------------------------- the arena: how far is this point from the nearest wall?
const rj = (a, b, r) => a < r && b < r ? r - Math.hypot(r - a, r - b) : Math.min(a, b);
export function sd(x, y, z) {
  const ax = Math.abs(x), az = Math.abs(z), qx = ax - W + RC, qz = az - L + RC, d = RC - Math.hypot(Math.max(qx, 0), Math.max(qz, 0)) - Math.min(Math.max(qx, qz), 0);
  return Math.max(rj(rj(d, y, RF), H - y, RF), Math.min(GW - ax, y, GH - y, L + GD - az, az - L + RF + 2));
}
export function nrm(p, o) { const e = .02; return o.set(sd(p.x + e, p.y, p.z) - sd(p.x - e, p.y, p.z), sd(p.x, p.y + e, p.z) - sd(p.x, p.y - e, p.z), sd(p.x, p.y, p.z + e) - sd(p.x, p.y, p.z - e)).normalize(); }
G.sd = sd;
// ---------------------------------------------------------------- cars
const q1 = new T.Quaternion(), n = V(), a1 = V(), a2 = V();
export const newCar = (i, name, body, hat) => ({ i, s: i < 3 ? 1 : -1, name, body, hat, p: V(), v: V(), q: new T.Quaternion(), w: V(), f: V(0, 0, -1), u: V(0, 1, 0), r: V(1, 0, 0), n: V(0, 1, 0), boost: 34, ground: true, jt: 0, fl: 0, flip: 0, fax: V(), dead: 0, k: { gas: 0, steer: 0, roll: 0 }, spin: 0, wst: 0, sp: 0, aer: 0, sc: 1, st: { goals: 0, hits: 0, saves: 0, booms: 0 } });
export const basis = c => { c.f.set(0, 0, -1).applyQuaternion(c.q); c.u.set(0, 1, 0).applyQuaternion(c.q); c.r.set(1, 0, 0).applyQuaternion(c.q); };
const turn = (c, ax, an) => { c.q.premultiply(q1.setFromAxisAngle(ax, an)).normalize(); basis(c); };
export function stepCar(c, dt) {
  const k = c.k, v = c.v, R0 = K.rest * c.sc; basis(c); let h = sd(c.p.x, c.p.y, c.p.z); nrm(c.p, n); c.jt -= dt; c.fl -= dt; const up = c.u.dot(n), was = c.ground; c.ground = h < R0 + .28 && up > .3 && c.jt <= 0; c.n.copy(n); const s = v.dot(c.f); c.on = !!k.boost && c.boost > 0 && G.state !== 'count'; v.y -= K.grav * dt;
  if (c.ground) {
    if (!was && c.airT > .5) ev('land', c, c.airT); c.airT = 0; c.fl = 1.4; c.flip = 0; a1.crossVectors(c.u, n); const m = a1.length(); if (m > 1e-4) turn(c, a1.divideScalar(m), Math.asin(Math.min(1, m)) * Math.min(1, 15 * dt));
    if (n.y < .6 && Math.abs(s) < 9) { c.hang = (c.hang || 0) + dt; if (c.hang > .4) { c.hang = 0; v.addScaledVector(n, 5); c.jt = .5; c.ground = false; } } else { v.addScaledVector(n, -(13 + 20 * clamp((Math.abs(s) - 12) / 10, 0, 1) * clamp(.4 - n.y, 0, 1)) * dt); if (n.y > .6) c.hang = 0; }   // fast cars stick to the walls and to the ceiling
    const vn = v.dot(n); if (vn < 0 || h < R0 + .1 && c.jt <= 0) v.addScaledVector(n, -vn * (vn < 0 ? 1 : .6)); c.p.addScaledVector(n, (R0 - h) * Math.min(1, 18 * dt));
    v.addScaledVector(c.r, -v.dot(c.r) * Math.min(1, (k.drift ? Math.min(1.6, K.grip) : K.grip) * dt)); if (k.gas > 0) v.addScaledVector(c.f, (s < 0 ? 42 : s < 25 ? 20 * (1.15 - s / 25) : 0) * dt * k.gas); else if (k.gas < 0) v.addScaledVector(c.f, (s > 0 ? -44 : s > -14 ? -18 : 0) * dt); else v.addScaledVector(c.f, -s * .55 * dt);
    turn(c, n, (k.steer || 0) * Math.sign(s || 1) * Math.min(Math.abs(s) * .2, 2.9) * (1 - .38 * Math.min(1, Math.abs(s) / 38)) * (k.drift ? 1.5 : 1) * dt); c.w.set(0, 0, 0); c.wst += ((k.steer || 0) * .5 - c.wst) * damp(14, dt);
    if (k.jump) { v.addScaledVector(c.u, 10.5); c.jt = .16; c.ground = false; ev('jump', c); }
  } else {
    c.airT = (c.airT || 0) + dt;
    if (c.flip > 0) { c.flip -= dt; c.w.copy(c.fax).multiplyScalar(2 * Math.PI / .6); if (c.flip > .3) v.y += K.grav * dt * .9; if (c.flip <= 0) c.w.multiplyScalar(.1); }
    else { if (k.aim) { a2.crossVectors(c.f, k.aim).multiplyScalar(7.5); a2.addScaledVector(c.f, c.r.y * 3); } else a2.set(0, 0, 0).addScaledVector(c.r, -(k.gas || 0) * 3.7).addScaledVector(c.u, (k.steer || 0) * 2.7).addScaledVector(c.f, (k.roll || 0) * 5); c.w.lerp(a2, damp(6.5, dt)); }
    if (k.jump && c.fl > 0 && c.jt <= 0) {                                                  // second jump, or a flip if a direction is pressed
      c.fl = 0; const gx = -(k.steer || 0), gy = k.gas || 0; if (Math.abs(gx) + Math.abs(gy) > .3) { const fh = a1.copy(c.f).setY(0).normalize(), d = V().addScaledVector(fh, gy).addScaledVector(V(-fh.z, 0, fh.x), gx).normalize(); v.addScaledVector(d, 13); v.y *= .3; c.fax.crossVectors(Y, d); c.flip = .6; ev('flip', c); } else v.addScaledVector(c.u, 9.5); ev('jump', c);
    }
    const wl = c.w.length(); if (wl > .001) turn(c, a1.copy(c.w).divideScalar(wl), wl * dt);
    if (h < R0 + .2) { const vn = v.dot(n); if (vn < 0) v.addScaledVector(n, -vn * 1.25); c.p.addScaledVector(n, (R0 + .2 - h) * .5); a1.crossVectors(c.u, n); if (a1.length() < .05) a1.copy(c.f); turn(c, a1.normalize(), 4.5 * dt); }
  }
  if (c.on) { v.addScaledVector(c.f, (c.ground ? (s < K.top - 3 ? 26 : 0) : 29) * dt); c.boost = Math.max(0, c.boost - 30 * dt); } k.jump = false; const sp = v.length(); if (sp > K.top) v.multiplyScalar(K.top / sp); c.p.addScaledVector(v, dt); h = sd(c.p.x, c.p.y, c.p.z); if (h < .35 * c.sc) { nrm(c.p, n); c.p.addScaledVector(n, .35 * c.sc - h); const vn = v.dot(n); if (vn < 0) v.addScaledVector(n, -vn); } c.spin -= s * dt / .57; c.sp = sp; if ((c.fast = sp > 35.5) && !c.wasFast) ev('fast', c); c.wasFast = c.fast ? true : sp > 32 && c.wasFast;
}
// ---------------------------------------------------------------- ball
export const ball = G.ball = { p: V(0, K.br, 0), v: V(), w: V(), q: new T.Quaternion(), last: null, lastBy: {} };
export function stepBall(b, dt, sim) {
  const r = K.br; b.v.y -= K.bgrav * dt; b.v.multiplyScalar(1 - .045 * dt); const s = b.v.length(); if (s > 60) b.v.multiplyScalar(60 / s); b.p.addScaledVector(b.v, dt); const h = sd(b.p.x, b.p.y, b.p.z);
  if (h < r) { nrm(b.p, n); b.p.addScaledVector(n, r - h); const vn = b.v.dot(n); if (vn < 0) { b.v.addScaledVector(n, -vn * (vn < -1.6 ? 1.62 : 1)); if (!sim && vn < -6) ev('bounce', b.p.clone().addScaledVector(n, -r), n.clone(), Math.min(1, -vn / 28)); } b.v.multiplyScalar(1 - .22 * dt); if (b.w) { a1.crossVectors(n, b.v).divideScalar(r); b.w.lerp(a1, .25); } }
  if (!sim) { const w = b.w.length(); if (w > .01) b.q.premultiply(q1.setFromAxisAngle(a1.copy(b.w).divideScalar(w), w * dt)).normalize(); if (Math.abs(b.p.z) > L + r * .9 && G.state === 'play') ev('goal', b.p.z < 0 ? 0 : 1); }
}
export function carBall(c) {                                                               // nearest point of the car box to the ball
  const r = K.br, m = c.sc; a1.copy(ball.p).sub(c.p).addScaledVector(c.u, -.18 * m); const x = clamp(a1.dot(c.r), -1.08 * m, 1.08 * m), y = clamp(a1.dot(c.u), -.5 * m, .6 * m), z = clamp(a1.dot(c.f), -2.1 * m, 2.2 * m), near = V().copy(c.p).addScaledVector(c.u, .18 * m + y).addScaledVector(c.r, x).addScaledVector(c.f, z), d = V().copy(ball.p).sub(near), l = d.length(); if (l >= r || l < 1e-4) return;
  d.divideScalar(l); ball.p.addScaledVector(d, r - l); if (c.ground && c.p.y < 1.3 * m) { d.y *= .42; d.normalize(); } const vr = V().copy(ball.v).sub(c.v), vn = vr.dot(d); if (vn >= 0) return; const pow = -vn, e = V().copy(ball.p).sub(c.p); ball.v.addScaledVector(d, pow * 1.42 * K.hit); e.y *= .4; ball.v.addScaledVector(e.normalize(), pow * .42 * K.hit); c.v.addScaledVector(d, -pow * .16); ball.w.addScaledVector(V().crossVectors(d, vr), .08);
  if (pow > 8 && -c.s * ball.v.z > 5) { const sp = ball.v.length(), g = V(clamp(ball.p.x, -7, 7), 2.6, -c.s * (L + 2)).sub(ball.p); g.y += g.length() * .06; ball.v.addScaledVector(g.normalize(), sp * K.aim).setLength(sp); }     // a little help: shots bend towards the goal
  if (pow > 2.5) { G.stats.hits++; c.st.hits++; ball.last = c; ball.lastBy[c.s] = c; const save = G.state === 'play' && c.s * ball.p.z > L - 15 && Math.abs(ball.p.x) < 14 && pow > 11; if (save) { G.stats.saves++; c.st.saves++; } if (c.p.y > 4 && !c.ground) G.stats.air++; ev('hit', c, near, d, pow, save); }
}
export function carCar(a, b) {
  const d = V().copy(a.p).sub(b.p), l = d.length(), r = 1.5 * (a.sc + b.sc), wa = b.sc ** 2 / (a.sc ** 2 + b.sc ** 2); if (l > r || l < .01) return; d.divideScalar(l); a.p.addScaledVector(d, (r - l) * wa * .5); b.p.addScaledVector(d, (l - r) * (1 - wa) * .5); const vn = V().copy(a.v).sub(b.v).dot(d); if (vn >= 0) return;
  const bossy = Math.max(a.sc, b.sc) > 1.5; if (a.s !== b.s && (Math.max(a.sp, b.sp) > 34 && vn < -20 || bossy && vn < -13) && G.state === 'play') { const [lo, hi] = (bossy ? a.sc > b.sc : a.sp > b.sp) ? [b, a] : [a, b]; lo.dead = 2.4; G.stats.demos++; hi.st.booms++; ev('boom', lo, hi); return; } a.v.addScaledVector(d, -vn * 1.6 * wa); b.v.addScaledVector(d, vn * 1.6 * (1 - wa)); a.v.y += 1; ev('bump', a, Math.min(1, -vn / 25));
}
// ---------------------------------------------------------------- the computer drivers: where will the ball be?
const path = []; export function predict() { const b = { p: ball.p.clone(), v: ball.v.clone() }; path.length = 0; for (let i = 0; i < 105; i++) { stepBall(b, 1 / 30, true); if (i % 3 === 2) path.push(b.p.clone()); } }
const at = t => path[clamp(Math.round(t * 10) - 1, 0, path.length - 1)], toGoal = (c, b) => V((c.i % 2 ? -1 : 1) * 4.5, 1.5, -c.s * (L + 3)).sub(b).normalize();
const need = (c, t, v) => { const b = at(t), o = V().copy(b).addScaledVector(toGoal(c, b), -(K.br + .9)).sub(c.p).addScaledVector(v, -t).multiplyScalar(2 / (t * t)); o.y += K.grav; return o; };   // push that is needed to meet the ball in t seconds
export function drive(c, dt) {
  const k = c.k, s = c.s, bd = ball.p.distanceTo(c.p); k.drift = k.boost = false; k.aim = null; k.roll = 0;
  if (!c.ground && c.aer > 0) {                                                             // flying to the ball
    c.aer -= dt; const t = Math.max(.14, c.aer), a = need(c, t, c.v), m = a.length(); k.gas = k.steer = 0; if (m > 75) c.aer = 0; k.aim = a.normalize(); k.boost = m > 7 && c.f.dot(k.aim) > .72; if (bd < K.br + 2.9 && c.fl > 0) { const o = V().copy(ball.p).sub(c.p); k.gas = Math.sign(o.dot(c.f)); k.steer = -clamp(o.dot(c.r) / 3, -1, 1); k.jump = true; } return;
  }
  let t = 0, b = ball.p; for (let i = 0; i < path.length; i++) { t = (i + 1) * .1; b = path[i]; if (b.y < K.br + 1.7 && Math.hypot(b.x - c.p.x, b.z - c.p.z) < 3 + t * Math.max(17, c.sp * .92 + 5)) break; }
  const mates = G.cars.filter(q => q.s === s && !(q.dead > 0)), cost = q => q.p.distanceTo(b) + ((q.p.z - b.z) * s < 0 ? 22 : 0) - (q === G.me && !G.auto ? 6 : 0), rank = mates.filter(q => q !== c && cost(q) < cost(c)).length, aim = toGoal(c, b).setY(0).normalize(), tg = V(); let hurry = true, pad = false;
  if (rank === 0) { const behind = V().copy(b).sub(c.p).setY(0).normalize().dot(aim); if (behind > .25) tg.copy(b).addScaledVector(aim, -1.7 - (1 - behind) * Math.min(9, b.distanceTo(c.p) * .6)); else tg.copy(b).addScaledVector(aim, -9).add(V((Math.sign(c.p.x - b.x) || 1) * 7, 0, 0)); } else if (rank === 1) { tg.set(b.x * .55, 0, b.z + s * 18); hurry = tg.distanceTo(c.p) > 22; } else { tg.set(clamp(b.x * .3, -7, 7), 0, s * L * .82 + b.z * .1); hurry = tg.distanceTo(c.p) > 26; }
  if (c.boost < 28 && rank > 0) { let m = 26; for (const q of G.pads) if (q.t <= 0) { const d = q.p.distanceTo(c.p) * (q.big ? .55 : 1); if (d < m) { m = d; tg.copy(q.p); hurry = false; pad = true; } } }
  tg.x = clamp(tg.x, -W + 2, W - 2); if (rank === 0 && b.y > 3.2 && Math.abs(b.x) > W - 6) tg.y = b.y; const d = V().copy(tg).sub(c.p), dist = d.length(); if (c.ground && c.n.y < .5 && tg.y < 3) d.y -= 40; d.addScaledVector(c.n, -d.dot(c.n)); const an = Math.atan2(-c.r.dot(d), c.f.dot(d));
  k.steer = clamp(an * 2.7, -1, 1); k.gas = 1; k.drift = Math.abs(an) > 1.4 && c.sp > 12; if (Math.abs(an) > 2.4 && dist < 9) { k.gas = -1; k.steer *= -1; } if (rank > 0 && dist < 6 && !pad) { k.gas = c.v.dot(c.f) > 5 ? -1 : 0; if (rank === 2 && dist < 4) k.steer = 0; } k.boost = hurry && Math.abs(an) < .32 && dist > 9 && c.ground && c.sp < K.top - 4;
  if (c.ground && c.n.y > .85 && rank < 2 && c.boost > 26 && Math.random() < dt * 11) { const v = V().copy(c.v).addScaledVector(c.u, 10.5); for (let q = .7; q < 2.3; q += .1) { const p = at(q); if (p.y < K.br + 2.8 || p.y > H - 2.6) continue; const o = V().copy(p).sub(c.p), ho = Math.atan2(-c.r.dot(o), c.f.dot(o)); if (need(c, q, v).length() < 24.5 && Math.abs(ho) < .75) { k.jump = true; c.aer = q; return; } } }
  if (rank === 0 && c.ground && bd < 7.5 + c.sp * .05 && ball.p.y > 2.7 && ball.p.y < 6 && Math.abs(an) < .6 && Math.random() < .3) k.jump = true; if (rank === 0 && c.ground && bd < 6.5 && bd > 4 && ball.p.y < 3 && Math.abs(an) < .16 && c.sp > 12 && c.sp < 30 && Math.random() < .22) k.jump = true;
  if (!c.ground) { c.aer = 0; if (c.flip <= 0) { if (rank === 0 && bd < 5.4 && c.fl > 0 && c.fl < 1.28) { const o = V().copy(ball.p).sub(c.p); k.gas = Math.sign(o.dot(c.f)); k.steer = -clamp(o.dot(c.r) / 3, -1, 1); k.jump = true; } else { const hv = V().copy(c.v).setY(0); k.aim = hv.length() > 3 ? hv.normalize() : c.f.clone().setY(0).normalize(); } } }
  if (G.kick > 0 && rank === 0) { k.boost = true; if (bd < 7 && c.ground && Math.random() < .4) k.jump = true; } c.still = c.sp < 1.5 && k.gas ? (c.still || 0) + dt : 0; if (c.still > 1.1) { k.gas = -1; k.steer = 1; if (c.still > 2.1) c.still = 0; }
}
