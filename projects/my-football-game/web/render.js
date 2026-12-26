// node render.js layer.json out.mp4 out_scr.json  — renders every state of a layer with the 3D scene
const http = require('http'), fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const { chromium } = require('playwright');
const [, , inp, outMp4, outScr] = process.argv;
const root = __dirname;
const types = { '.js': 'text/javascript', '.html': 'text/html' };
const server = http.createServer((q, r) => {
  const f = path.join(root, decodeURIComponent(q.url.split('?')[0]));
  fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); r.end(d); });
});
server.listen(0, async () => {
  const port = server.address().port;
  const layer = JSON.parse(fs.readFileSync(inp));
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  p.on('pageerror', e => console.error('PAGE', e.message));
  await p.goto(`http://127.0.0.1:${port}/index.html`);
  await p.waitForFunction(() => window.READY && window.setup);
  await p.evaluate(s => window.setup(s), layer.style);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', '-pix_fmt', 'yuv420p', outMp4]);
  const scr = []; const t0 = Date.now();
  for (let i = 0; i < layer.frames.length; i++) {
    const r = await p.evaluate(s => window.renderFrame(s), layer.frames[i]);
    scr.push(r.scr);
    const buf = Buffer.from(r.img.split(',')[1], 'base64');
    if (!ff.stdin.write(buf)) await new Promise(res => ff.stdin.once('drain', res));
  }
  ff.stdin.end(); await new Promise(res => ff.on('close', res));
  fs.writeFileSync(outScr, JSON.stringify(scr));
  console.log(`${path.basename(outMp4)}: ${layer.frames.length} frames in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
  await b.close(); server.close();
});
