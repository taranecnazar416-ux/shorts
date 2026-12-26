// Runs before the game: virtual clock (one tick = one video frame), seeded random, fake mouse lock and helpers to press keys and move the mouse.
(() => {
  let now = 0, id = 0, seed = 20261225, lock = null; const raf = new Map(), tm = new Map(), held = new Set();
  performance.now = () => now; Date.now = () => 1766650000000 + now; Math.random = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296);
  window.requestAnimationFrame = f => (raf.set(++id, f), id); window.cancelAnimationFrame = i => raf.delete(i);
  window.setTimeout = (f, d = 0, ...a) => (tm.set(++id, { at: now + Math.max(0, d), f, a }), id); window.setInterval = (f, d = 0, ...a) => (tm.set(++id, { at: now + d, f, a, every: Math.max(1, d) }), id); window.clearTimeout = window.clearInterval = i => tm.delete(i);
  Object.defineProperty(document, 'pointerLockElement', { get: () => lock }); const chg = () => document.dispatchEvent(new Event('pointerlockchange'));
  Element.prototype.requestPointerLock = function () { lock = this; chg(); return Promise.resolve(); }; document.exitPointerLock = () => { lock = null; chg(); };
  const tgt = () => lock || document.querySelector('canvas') || document.body;
  let draw = true; for (const C of [window.WebGL2RenderingContext, window.WebGLRenderingContext]) if (C) for (const m of ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced', 'drawRangeElements']) { const f = C.prototype[m]; if (f) C.prototype[m] = function (...a) { if (draw) return f.apply(this, a); }; }
  window.IO = {
    draw(v) { draw = v; }, // false: frames that nobody photographs are played but not painted (much faster previews)
    tick(dt = 1000 / 30) { now += dt; for (const [i, t] of [...tm]) if (t.at <= now) { if (t.every) t.at += t.every; else tm.delete(i); t.f(...t.a); } const l = [...raf.values()]; raf.clear(); for (const f of l) f(now); },
    seed(s) { seed = s >>> 0; }, get now() { return now; },
    key(code, on = true) { if (on === held.has(code)) return; on ? held.add(code) : held.delete(code); const key = code.startsWith('Key') ? code[3].toLowerCase() : code.startsWith('Digit') ? code[5] : code === 'Space' ? ' ' : code; (document.activeElement || document.body).dispatchEvent(new KeyboardEvent(on ? 'keydown' : 'keyup', { code, key, bubbles: true, cancelable: true })); },
    tap(code) { IO.key(code, true); IO.key(code, false); }, keys(...on) { for (const k of [...held]) if (!on.includes(k)) IO.key(k, false); on.forEach(k => IO.key(k, true)); },
    move(dx, dy) { tgt().dispatchEvent(new MouseEvent('mousemove', { movementX: dx, movementY: dy, bubbles: true })); },
    btn(b, on = true) { const o = { button: b, buttons: on ? 1 << b : 0, bubbles: true, cancelable: true }; tgt().dispatchEvent(new PointerEvent(on ? 'pointerdown' : 'pointerup', o)); tgt().dispatchEvent(new MouseEvent(on ? 'mousedown' : 'mouseup', o)); if (!on && b === 0) tgt().dispatchEvent(new MouseEvent('click', o)); },
    click(b = 0) { IO.btn(b, true); IO.btn(b, false); }, wheel(d) { tgt().dispatchEvent(new WheelEvent('wheel', { deltaY: d, bubbles: true, cancelable: true })); },
  };
})();
