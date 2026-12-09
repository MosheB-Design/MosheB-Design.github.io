// LinkedIn / social clips from the site's own 3D viewers: 1080x1350 (4:5) frames on a controlled clock, so the
// motion is perfectly smooth however slow the computer renders. Then ffmpeg makes the mp4.
// usage: node rec.js <job.json> <outdir>   (job: { page, title, sub, seconds, fps, clicks: [[sec, selector]], sec, stage, status, hide })
// The site is read from disk (LOCAL, default: the repo this file is in) through http://localhost:8765.
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const ROOT = process.env.LOCAL || path.resolve(__dirname, '../..');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.glb': 'model/gltf-binary', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.webp': 'image/webp' };
const job = JSON.parse(fs.readFileSync(process.argv[2])), out = process.argv[3];
const FPS = job.fps || 30, N = Math.round(job.seconds * FPS);
const CSS = `
  body * { visibility: hidden !important; }
  ${job.sec}, ${job.sec} * { visibility: visible !important; }
  ${job.sec} { position: fixed !important; inset: 0 !important; z-index: 9999; margin: 0 !important; padding: 0 !important; max-width: none !important;
               background: #D1C7C1 !important; display: block !important; }
  ${job.hide} { display: none !important; }
  ${job.stage} { position: absolute !important; left: 0; right: 0; top: 128px; height: 462px !important; }
  .li-head { position: absolute; top: 46px; right: 40px; left: 40px; text-align: right; direction: rtl; font-family: Heebo, sans-serif; color: #2E2825; }
  .li-head .n { font: 400 30px 'Instrument Serif', Georgia, serif; color: #7E5F2C; margin-left: 12px; }
  .li-head h1 { display: inline; font-size: 34px; font-weight: 700; margin: 0; }
  .li-head p { margin: 6px 0 0; font-size: 18px; color: #5A421C; }
  .li-foot { position: absolute; bottom: 34px; right: 40px; left: 40px; display: flex; justify-content: space-between; align-items: baseline;
             direction: rtl; font-family: Heebo, sans-serif; color: #2E2825; border-top: 1px solid #A99D96; padding-top: 14px; }
  .li-foot b { font-size: 19px; } .li-foot span { font-size: 15px; color: #5A421C; }
  .li-foot i { font-style: normal; font-family: 'Work Sans', sans-serif; font-size: 15px; color: #5A421C; direction: ltr; }`;
(async () => {
  fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const ctx = await b.newContext({ viewport: { width: 540, height: 675 }, deviceScaleFactor: 2 });
  await ctx.route('http://localhost:8765/**', r => {
    let p = decodeURIComponent(new URL(r.request().url()).pathname); const f = path.join(ROOT, p);
    if (!f.startsWith(ROOT) || !fs.existsSync(f)) return r.fulfill({ status: 404, body: '' });
    r.fulfill({ status: 200, body: fs.readFileSync(f), contentType: TYPES[path.extname(f)] || 'application/octet-stream' });
  });
  await ctx.route('**/gc.zgo.at/**', r => r.abort());          // no visit counted for the recording
  const page = await ctx.newPage(); page.on('pageerror', e => console.log('ERR', e.message));
  await page.clock.install({ time: new Date('2026-12-01T10:00:00Z') });
  await page.goto('http://localhost:8765/' + job.page, { waitUntil: 'load' });
  await page.clock.pauseAt(new Date('2026-12-01T10:00:30Z'));     // from here the page's time moves only when we say so
  await page.addStyleTag({ content: CSS });
  if (job.zoom) await page.evaluate(([sel, z]) => { document.querySelector(sel).dataset.zoom = z; }, [job.stage, job.zoom]);   // closer than on the site
  if (job.view) await page.evaluate(([sel, v]) => { document.querySelector(sel).dataset.view = v; }, [job.stage, job.view]);   // another camera angle
  await page.evaluate(j => {
    const s = document.querySelector(j.sec);
    s.insertAdjacentHTML('beforeend', `<div class="li-head"><h1>${j.title}</h1><p>${j.sub}</p></div>
      <div class="li-foot"><div><b>משה בריח</b> <span>· מעצב תעשייתי</span></div><i>mosheb-design.github.io</i></div>`);
  }, job);
  await page.evaluate(() => document.fonts.ready);
  // let the page finish loading and the viewer start (network is real time, the page's own clock is ours)
  const statusSel = job.status;
  for (let i = 0; i < 400; i++) {
    await page.clock.runFor(100);
    if (await page.evaluate(s => document.querySelector(s).hidden, statusSel)) break;
    await page.waitForTimeout(50);
  }
  if (job.init) await page.evaluate(job.init);                    // e.g. stop the auto-rotation so the clip loops seamlessly
  await page.clock.runFor(job.pre ?? 500);
  // clicks: [[seconds, button selector], ...] – e.g. the lamp's press button, FLATFOLD's flat / open buttons
  // cam: [[seconds, dx, dy], ...] keyframes of a mouse drag held for the whole clip (re-grabbed
  // at the centre when it nears the edge, so dx can be any size: about 900 px is one full turn) (dx turns the model, dy > 0 looks
  // from above); eased between keyframes. The drag starts with a 1px nudge so the viewer's own slow sway stops.
  let cam = null;
  if (job.cam) {
    const box = await page.locator(job.stage).boundingBox(), x0 = box.x + box.width / 2, y0 = box.y + box.height / 2;
    await page.mouse.move(x0, y0); await page.mouse.down(); await page.mouse.move(x0 + 1, y0); await page.mouse.move(x0, y0);
    cam = t => { const K = job.cam; if (t <= K[0][0]) return K[0]; for (let k = 1; k < K.length; k++) if (t <= K[k][0]) {
      const [ta, xa, ya] = K[k - 1], [tb, xb, yb] = K[k], u = (t - ta) / (tb - ta), e = u * u * (3 - 2 * u);
      return [t, xa + (xb - xa) * e, ya + (yb - ya) * e]; } return K[K.length - 1]; };
    cam.x0 = x0; cam.y0 = y0; cam.ox = cam.oy = cam.px = cam.py = 0;   // ox/oy: how far the drag has been carried by re-grabs
  }
  // dolly: [[seconds, push, shift, lift], ...] eased keyframes for the viewer's data-push (move in), data-shift (sideways,
  // half frame widths) and data-lift (up/down, half frame heights): a slow push-in on the part that matters
  const ease = K => t => { if (t <= K[0][0]) return K[0].slice(1); for (let k = 1; k < K.length; k++) if (t <= K[k][0]) {
    const a = K[k - 1], b = K[k], u = (t - a[0]) / (b[0] - a[0]), e = u * u * (3 - 2 * u); return a.slice(1).map((v, j) => v + (b[j + 1] - v) * e); }
    return K[K.length - 1].slice(1); };
  const dolly = job.dolly ? ease(job.dolly) : null;
  const clicks = new Map((job.clicks || []).map(([t, sel]) => [Math.round(t * FPS), sel]));
  for (let i = 0; i < N; i++) {
    if (clicks.has(i)) await page.evaluate(s => document.querySelector(s).click(), clicks.get(i));
    if (cam) { const [, dx, dy] = cam(i / FPS);
      if (Math.abs(dx - cam.ox) > 180 || Math.abs(dy - cam.oy) > 150) {   // near the edge: let go and grab again at the
        await page.mouse.up(); cam.ox = cam.px; cam.oy = cam.py;              // centre, so a drag can go all the way round
        await page.mouse.move(cam.x0, cam.y0); await page.mouse.down(); }
      await page.mouse.move(cam.x0 + dx - cam.ox, cam.y0 + dy - cam.oy); cam.px = dx; cam.py = dy; }
    if (dolly) await page.evaluate(([sel, v]) => { const d = document.querySelector(sel).dataset; [d.push, d.shift, d.lift] = v; }, [job.stage, dolly(i / FPS)]);
    await page.clock.runFor(1000 / FPS);
    await page.screenshot({ path: `${out}/f${String(i).padStart(4, '0')}.png` });
  }
  await b.close(); console.log('frames', N);
})();
