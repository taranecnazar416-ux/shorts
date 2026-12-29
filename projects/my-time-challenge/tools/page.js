// Shared: static server + headless browser with the virtual clock
const http = require('http'), fs = require('fs'), path = require('path'); const { chromium } = require('playwright');
const ROOT = path.join(__dirname, '..'), THREE_ = path.join(ROOT, '../my-football-game/web/node_modules/three'), types = { '.js': 'text/javascript', '.html': 'text/html', '.json': 'application/json' };
const route = u => u.startsWith('/lib/') ? path.join(THREE_, 'build', u.slice(5)) : u.startsWith('/addons/') ? path.join(THREE_, 'examples/jsm', u.slice(8)) : path.join(ROOT, u);
const server = http.createServer((q, r) => { const f = route(decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream', 'Cache-Control': 'no-store' }); r.end(d); }); });
exports.open = async (w, h) => {
  await new Promise(q => server.listen(0, q)); const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-gpu-vsync', '--mute-audio'] }); const errs = [];
  const load = async (url, extra = '') => { const p = await b.newPage({ viewport: { width: w, height: h } }); p.on('pageerror', e => errs.push('PAGE ' + (e.stack || e.message).split('\n').slice(0, 3).join(' | '))); p.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/GPU stall|GL Driver|Automatic fallback|swiftshader|favicon|404/i.test(m.text())) errs.push(m.type() + ' ' + m.text().slice(0, 700)); }); await p.addInitScript({ path: path.join(__dirname, 'inject.js') }); if (extra) await p.addInitScript(extra); await p.goto(`http://127.0.0.1:${server.address().port}${url}`, { waitUntil: 'load' }); p.cdp = await p.context().newCDPSession(p); return p; };
  const shot = async (p, q = 92) => Buffer.from((await p.cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: q, optimizeForSpeed: true })).data, 'base64');
  return { load, shot, errs, close: async () => { await b.close(); server.close(); } };
};
