// node tools/zip_demo/render.js <outdir> [frames: all | 0,120,300]: draws the frames of take.json (24 fps) as PNGs
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => {
  const [outd, which] = process.argv.slice(2); const fps = 24;
  const Sm = JSON.parse(fs.readFileSync(path.join(__dirname, 'take.json'))).sm, N = Sm.length;
  const list = !which || which === 'all' ? [...Array(N).keys()] : which.split(',').map(Number);
  fs.mkdirSync(outd, { recursive: true });
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 960, height: 540 } });
  p.on('pageerror', e => console.log('ERR', e.message)); await require('./serve.js')(p);
  await p.goto('http://local.test/zip_demo/demo.html'); await p.waitForFunction(() => window.ready, null, { timeout: 120000 });
  for (const i of list) { await p.evaluate(([t, o]) => { window.OVR = o; window.frame(t); }, [i / fps, Sm[i]]);
    await p.screenshot({ path: path.join(outd, String(i).padStart(4, '0') + '.png') }); }
  await b.close();
})();
