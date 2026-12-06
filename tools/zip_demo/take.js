// node tools/zip_demo/take.js [fps=24] [seconds=23.5] [sigmaFrames=2]: works out the whole take (arm, hand and finger
// pose per frame) with the scene's own solver, smooths it over time and writes take.json ({raw, sm}). Slow; only
// needed when the movement in demo.html changes. render.js then draws the frames from take.json.
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => {
  const [fps = 24, secs = 23.5, sg = 2] = process.argv.slice(2).map(Number); const N = Math.round(fps * secs), SIG = sg;
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 960, height: 540 } });
  p.on('pageerror', e => console.log('ERR', e.message)); await require('./serve.js')(p);
  await p.goto('http://local.test/zip_demo/demo.html'); await p.waitForFunction(() => window.ready, null, { timeout: 120000 });
  await p.evaluate(() => { window.NORENDER = 1; });
  const S = []; for (let i = 0; i < N; i++) S.push(await p.evaluate(t => { window.frame(t); return window._snap(); }, i / fps));
  const R = Math.ceil(3 * SIG), w = []; for (let k = -R; k <= R; k++) w.push(Math.exp(-k * k / (2 * SIG * SIG)));
  const F = S.map(s => [...s.p, ...s.E, ...s.j.flat()]), Sm = [];
  for (let i = 0; i < N; i++) {
    const acc = new Array(F[0].length).fill(0), q = [0, 0, 0, 0]; let W = 0;
    for (let k = -R; k <= R; k++) { const j = Math.min(N - 1, Math.max(0, i + k)), wk = w[k + R]; W += wk;
      F[j].forEach((v, m) => acc[m] += v * wk);
      const qj = S[j].q, sgn = (qj[0] * S[i].q[0] + qj[1] * S[i].q[1] + qj[2] * S[i].q[2] + qj[3] * S[i].q[3]) < 0 ? -1 : 1; for (let m = 0; m < 4; m++) q[m] += sgn * qj[m] * wk; }
    const v = acc.map(x => x / W), qn = Math.hypot(...q), j = []; for (let m = 6; m < v.length; m += 3) j.push(v.slice(m, m + 3));
    Sm.push({ p: v.slice(0, 3), E: v.slice(3, 6), q: q.map(x => x / qn), j });
  }
  fs.writeFileSync(path.join(__dirname, 'take.json'), JSON.stringify({ raw: S, sm: Sm })); await b.close();
})();
