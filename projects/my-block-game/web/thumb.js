// node thumb.js outdir — still renders for the YouTube thumbnail: background with the boss, plus hero cutouts (alpha from a black/white pair)
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const out = process.argv[2], root = __dirname;
const types = { '.js': 'text/javascript', '.html': 'text/html' };
const server = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]);
  if (u === '/thumb.html') { r.writeHead(200, { 'Content-Type': 'text/html' }); r.end(fs.readFileSync(path.join(root, 'index.html'), 'utf8').replace('./scene.js', './scene_x.js')); return; }
  if (u === '/scene_x.js') {   // the game scene, with its internals exposed so the thumbnail can pose and light it
    r.writeHead(200, { 'Content-Type': 'text/javascript' });
    r.end(fs.readFileSync(path.join(root, 'scene.js'), 'utf8') + '\nwindow.G = { THREE, renderer, scene, camera, canvasTex, get player() { return player; }, get titan() { return titan; }, get gloops() { return gloops; }, get sun() { return sun; }, get hemi() { return hemi; }, get bloom() { return bloom; } };'); return;
  }
  fs.readFile(path.join(root, u), (e, d) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'Content-Type': types[path.extname(u)] || 'application/octet-stream' }); r.end(d); });
});
const save = (n, url) => fs.writeFileSync(path.join(out, n), Buffer.from(url.split(',')[1], 'base64'));
server.listen(0, async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  p.on('pageerror', e => console.error('PAGE', e.message));
  await p.goto(`http://127.0.0.1:${server.address().port}/thumb.html`);
  await p.waitForFunction(() => window.READY && window.setup && window.G);
  await p.evaluate(() => window.setup({ look: 'dusk', world: 'worlds/arena.json', titan: true }));
  // ---- background: low camera, boss with both fists up
  save('bg.jpg', await p.evaluate(() => {
    const s = { t: 1.2, day: 0.47, cam: { p: [36, 13.4, 52], l: [36, 18.5, 30], fov: 62 }, m: [], fx: [], ed: [] };
    return window.renderFrame(s).img;
  }));
  // ---- cutouts
  const cut = async (name, fn) => {
    await p.evaluate(fn);
    for (const [n, c] of [['b', 0x000000], ['w', 0xffffff]]) save(`${name}_${n}.png`, await p.evaluate(c => {
      const { THREE, renderer, scene, camera } = window.G; scene.background = new THREE.Color(c); renderer.render(scene, camera); return renderer.domElement.toDataURL('image/png');
    }, c));
  };
  await cut('bit', () => {
    const { THREE, renderer, scene, camera, player, canvasTex } = window.G;
    scene.children.forEach(o => { if (!o.isLight) o.visible = false; }); scene.fog = null;
    player.root.visible = true; player.root.position.set(0, 0, 0); player.root.rotation.set(0, 0.42, 0);
    for (const k in player.tools) player.tools[k].visible = +k === 3;
    // excited face: big eyes, raised brows, open mouth
    const face = canvasTex(512, 512, (g) => {
      g.scale(4, 4); g.fillStyle = '#f2c29b'; g.fillRect(0, 0, 128, 128);
      g.fillStyle = 'rgba(255,120,100,0.5)'; for (const x of [18, 110]) { g.beginPath(); g.ellipse(x, 86, 12, 8, 0, 0, 7); g.fill(); }
      for (const x of [38, 90]) {
        g.fillStyle = '#fff'; g.beginPath(); g.ellipse(x, 58, 17, 20, 0, 0, 7); g.fill(); g.strokeStyle = '#1b1b24'; g.lineWidth = 3; g.stroke();
        g.fillStyle = '#1b1b24'; g.beginPath(); g.ellipse(x + 3, 60, 10, 12.5, 0, 0, 7); g.fill();
        g.fillStyle = '#fff'; g.beginPath(); g.arc(x + 7, 54, 4.5, 0, 7); g.fill(); g.beginPath(); g.arc(x - 1, 66, 2.2, 0, 7); g.fill();
      }
      g.strokeStyle = '#4a2a18'; g.lineWidth = 7; g.lineCap = 'round'; g.beginPath(); g.moveTo(20, 32); g.lineTo(50, 25); g.moveTo(78, 25); g.lineTo(108, 32); g.stroke();
      g.fillStyle = '#6a1c1c'; g.beginPath(); g.moveTo(40, 88); g.quadraticCurveTo(64, 82, 88, 88); g.quadraticCurveTo(88, 122, 64, 122); g.quadraticCurveTo(40, 122, 40, 88); g.fill();
      g.fillStyle = '#fff'; g.fillRect(46, 87, 36, 7); g.fillStyle = '#ff7a7a'; g.beginPath(); g.ellipse(64, 114, 13, 7, 0, 0, 7); g.fill();
    });
    player.head.children[0].material[4].map = face; player.head.children[0].material[4].needsUpdate = true;
    // pose: pickaxe raised high, other arm out, running step
    player.hip.position.y = 0.62; player.torso.rotation.set(0.05, -0.12, 0.06); player.head.rotation.set(-0.08, -0.05, -0.1);
    player.arms[1].rotation.set(-2.65, 0, 0.5); player.arms[0].rotation.set(-0.5, 0, -0.95);
    player.tools[3].rotation.set(2.5, 0, -0.15); player.tools[3].scale.set(1.35, 1.1, 1.5);
    player.legs[0].rotation.x = -0.6; player.legs[1].rotation.x = 0.55; player.scarf.rotation.set(-0.9, 0, 0.5);
    // three-point light: warm key, cyan rim, orange rim
    const { sun, hemi } = window.G; sun.intensity = 2.6; sun.color.set(0xfff0dc); sun.position.set(2, 5, 7); sun.target.position.set(0, 1, 0); sun.castShadow = true;
    Object.assign(sun.shadow.camera, { left: -3, right: 3, top: 4, bottom: -2, near: 0.1, far: 20 }); sun.shadow.camera.updateProjectionMatrix();
    hemi.intensity = 0.9; hemi.color.set(0xffffff); hemi.groundColor.set(0x8a6a9a); scene.environmentIntensity = 0.5;
    const l = (c, i, x, y, z) => { const d = new THREE.DirectionalLight(c, i); d.position.set(x, y, z); scene.add(d); };
    l(0xff7a2a, 5, 5, 2, -3); l(0x4ac8ff, 4, -5, 3, -3);
    camera.position.set(0.3, 0.8, 4.6); camera.lookAt(0.3, 1.5, 0); camera.fov = 40; camera.updateProjectionMatrix();
  });
  await cut('titan', () => {
    const { titan, player, camera, scene, sun, hemi } = window.G; player.root.visible = false;
    titan.root.visible = true; titan.root.position.set(0, 0, 0); titan.root.rotation.set(0, -0.25, 0);
    titan.torso.rotation.set(0.22, 0, 0); titan.head.rotation.set(0.12, 0.05, 0.06);
    titan.arms[0].rotation.set(-2.75, 0, -0.35); titan.arms[0].userData.el.rotation.x = -0.35;   // one fist up, one reaching at the camera
    titan.arms[1].rotation.set(-1.0, 0, 0.45); titan.arms[1].userData.el.rotation.x = -0.75;
    titan.mats[0].emissiveIntensity = 2.6; titan.mats[1].emissiveIntensity = 4;
    sun.intensity = 1.5; sun.color.set(0xffd9b0); sun.position.set(-6, 10, 14); sun.target.position.set(0, 4, 0); hemi.intensity = 0.45; hemi.color.set(0xa9b4ff); hemi.groundColor.set(0xff6a20);
    Object.assign(sun.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, far: 50 }); sun.shadow.camera.updateProjectionMatrix();
    camera.position.set(0.3, 2.2, 12.5); camera.lookAt(0, 5.4, 0); camera.fov = 48; camera.updateProjectionMatrix();
  });
  await b.close(); server.close();
});
