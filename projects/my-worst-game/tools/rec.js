// node rec.js shots/r10.js [only,ids] [--quick] — plays the real games with the virtual clock and records them.
// A shot = { id, url, dur, setup: async (G, IO) => {}, each: (t, i, G, IO) => {}, warm: frames to run before recording, size: [w, h], hud: false hides the page overlays, css }
const fs = require('fs'), path = require('path'), { spawn } = require('child_process'), { open } = require('./page.js'); const A = process.argv.slice(2), quick = A.includes('--quick'), L = require(path.resolve(A[0])), only = A[1] && !A[1].startsWith('--') ? A[1].split(',') : null;
const OUT = path.join(__dirname, '..', 'build', quick ? 'quick' : 'clips'); fs.mkdirSync(OUT, { recursive: true });
(async () => {
  for (const s of L.filter(s => !only || only.includes(s.id))) {
    const [w, h] = process.env.SIZE ? process.env.SIZE.split('x').map(Number) : s.size || [1920, 1080], B = await open(w, h), p = await B.load(s.url, s.pre || ''), t0 = Date.now(), n = Math.round(s.dur * 30), mp4 = path.join(OUT, s.id + '.mp4'), fail = e => { B.errs.push(e.message.slice(0, 500)); };
    if (s.css) await p.addStyleTag({ content: s.css }); await p.evaluate(() => { for (let i = 0; i < 3; i++) IO.tick(); }).catch(fail);
    await p.evaluate(async ([a, b]) => { window.__setup = (0, eval)('(' + a + ')'); window.__each = (0, eval)('(' + b + ')'); await window.__setup(window.G, IO); }, [(s.setup || (() => { })).toString(), (s.each || (() => { })).toString()]).catch(fail);
    if (s.warm) await p.evaluate(k => { for (let i = 0; i < k; i++) { window.__each((i - k) / 30, i - k, window.G, IO); IO.draw(i >= k - 2); IO.tick(); } IO.draw(true); }, s.warm).catch(fail);
    const ff = quick ? null : spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-threads', '2', '-crf', '13', '-pix_fmt', 'yuv420p', mp4 + '.tmp.mp4']), log = [], pics = quick ? [0, 1, 2, 3, 4, 5].map(k => Math.round((n - 1) * k / 5)) : null;
    for (let i = 0; i < n; i++) {
      const r = await p.evaluate(([i, d]) => { const r = window.__each(i / 30, i, window.G, IO); IO.draw(d); IO.tick(); IO.draw(true); return r; }, [i, !quick || pics.some(q => q >= i && q < i + 2)]).catch(fail); log.push(r ?? null);
      if (!quick) { const b = await B.shot(p, 95); if (!ff.stdin.write(b)) await new Promise(q => ff.stdin.once('drain', q)); } else if (pics.includes(i)) fs.writeFileSync(path.join(OUT, `${s.id}_${pics.indexOf(i)}.jpg`), await B.shot(p, 88));
    }
    if (ff) { ff.stdin.end(); await new Promise(q => ff.on('close', q)); fs.renameSync(mp4 + '.tmp.mp4', mp4); }
    fs.writeFileSync(path.join(OUT, s.id + '.json'), JSON.stringify(log)); console.log(`${s.id}: ${n} frames, ${((Date.now() - t0) / n).toFixed(0)} ms each`); [...new Set(B.errs)].slice(0, 4).forEach(e => console.log('   !!', e)); await B.close();
  }
})();
