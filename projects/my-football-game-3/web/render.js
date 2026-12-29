// node render.js jobs.json [worker, workers] — renders every job {cfg, frames, mp4, scr} to its own clip; consecutive jobs with the same cfg share a page
const http = require('http'), fs = require('fs'), path = require('path'), { spawn } = require('child_process'); const { chromium } = require('playwright'); const root = __dirname, types = { '.js': 'text/javascript', '.html': 'text/html' };
const server = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); });
server.listen(0, async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); let p = null, last = '';
  for (const file of process.argv.slice(2)) {
    const j = JSON.parse(fs.readFileSync(file)), key = JSON.stringify(j.cfg); 
    if (key !== last) { if (p) await p.close(); p = await b.newPage({ viewport: { width: 1920, height: 1080 } }); p.on('pageerror', e => { console.error('PAGE', e.message); }); await p.goto(`http://127.0.0.1:${server.address().port}/index.html`); await p.waitForFunction(() => window.READY && window.setup); await p.evaluate(c => window.setup(c), j.cfg); last = key; }
    const tmp = j.mp4.replace('.mp4', '.tmp.mp4'), ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-threads', '1', '-crf', '14', '-pix_fmt', 'yuv420p', tmp]); const scr = [], t0 = Date.now();
    for (const f of j.frames) { const r = await p.evaluate(s => window.renderFrame(s), f); scr.push(r.scr); const buf = Buffer.from(r.img.split(',')[1], 'base64'); if (!ff.stdin.write(buf)) await new Promise(q => ff.stdin.once('drain', q)); }
    ff.stdin.end(); await new Promise(q => ff.on('close', q)); fs.writeFileSync(j.scr, JSON.stringify(scr)); fs.renameSync(tmp, j.mp4); console.log(`${path.basename(j.mp4)}: ${j.frames.length} frames, ${((Date.now() - t0) / j.frames.length / 1000).toFixed(2)} s each`);
  }
  await b.close(); server.close();
});
