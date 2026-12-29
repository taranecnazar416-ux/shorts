// Exports the kit textures of the two characters at 4096 px (big number on the chest) -> build/t3/<who>_<part>.png
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..', 'web'), out = path.join(__dirname, '..', 'build', 't3');
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': f.endsWith('.js') ? 'text/javascript' : f.endsWith('.html') ? 'text/html' : 'application/octet-stream' }); r.end(d); }); });
srv.listen(0, async () => {
  const b = await chromium.launch(), p = await b.newPage(); p.on('pageerror', e => console.log('ERR', e.message)); const base = `http://127.0.0.1:${srv.address().port}`;
  await p.route('**/t.html', r => r.fulfill({ contentType: 'text/html', body: `<script type="importmap">{"imports":{"three":"./node_modules/three/build/three.module.js","three/addons/":"./node_modules/three/examples/jsm/"}}</script><script type="module">import * as P from './player.js'; window.P = P; window.OK = 1;</script>` }));
  await p.goto(base + '/t.html'); await p.waitForFunction('window.OK');
  const res = await p.evaluate(async () => {
    await P.loadRig('assets/player1.bin'); const O = {};
    const K = [{ base: 0x23a9e8, second: 0xffffff, trim: 0x14245e, shorts: 0x14245e, shortsTrim: 0xffffff, socks: 0xffffff, pattern: 'stripes', word: ' ', num: 10, name: 'TEN' }, { base: 0xe01f2d, second: 0x7d0a19, trim: 0xffd23c, shorts: 0xffffff, shortsTrim: 0xe01f2d, socks: 0xe01f2d, pattern: 'sash', word: ' ', num: 7, name: 'SEVEN' }];
    const B = [[0xffc23a, 0xffffff], [0xf4f4f4, 0xffc23a]], E = ['#6a4420', '#4a2c14'], N = ['skin', 'hands', 'shirt', 'collar', 'shorts', 'socks', 'boots', 'eyes'];
    for (const w of [0, 1]) {
      const pl = P.makePlayer({ look: 10 + w, hair: 7, kit: K[w], tex: 4096, boots: B[w], eye: E[w] }); let i = 0;
      pl.root.traverse(m => { if (!m.isSkinnedMesh) return; const n = N[i++], im = m.material.map && m.material.map.image; if (!im || !im.getContext) return;
        if (n === 'shirt') { const g = im.getContext('2d'); g.setTransform(2, 0, 0, 2, 0, 0); g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = 'italic 900 430px "Inter Tight", Inter, sans-serif'; g.lineJoin = 'round'; g.lineWidth = 34; g.strokeStyle = w ? '#5a0610' : '#ffffff'; g.strokeText(String(K[w].num), 505, 560); g.fillStyle = w ? '#ffd23c' : '#14245e'; g.fillText(String(K[w].num), 505, 560); }
        O[`${w}_${n}`] = im.toDataURL('image/png'); });
    }
    return O;
  });
  for (const [k, v] of Object.entries(res)) { fs.writeFileSync(path.join(out, k + '.png'), Buffer.from(v.split(',')[1], 'base64')); console.log(k, v.length >> 10, 'KB'); }
  await b.close(); srv.close();
});
