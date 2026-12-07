// Build portfolio PDFs from the live site: one for computers (desktop layout), one for phones.
// Each site page becomes ONE continuous PDF page (like scrolling the site), in the site's own order.
// Usage: node makepdf.js <baseUrl> <outDir> <fold-stages.jpg> [en]
// LOCAL=<repo dir>: serve <baseUrl> from the files on disk instead of the network (to build from a branch before it is live).
// The 3D animations and the demo video become rows of stills from them (tools/pdf-stills/<name>-1..4.jpg).
const fs = require('fs');
const { chromium } = require('playwright');
const base = process.argv[2] || 'https://mosheb-design.github.io';
const out = process.argv[3] || '.';
const EN = process.argv[5] === 'en';
const foldImg = 'data:image/jpeg;base64,' + fs.readFileSync(process.argv[4] || __dirname + '/fold-stages.jpg').toString('base64');
const still = n => [1, 2, 3, 4].map(k => 'data:image/jpeg;base64,' + fs.readFileSync(`${__dirname}/pdf-stills/${n}-${k}.jpg`).toString('base64'));
// page -> stills of its 3D animation; the zipper's demo video has its own
const STILLS = { bike: still('bike'), box: still('box'), brush: still('brush'), usb: still('usb'), lamp: still('lamp'), zipper: still('zipmodel') };
const DEMO = { zipper: still('zipdemo') };

const PRINT_CSS = `
  .top, .skip, .pn, .lb, .sw, .site-foot, .pdf-dl, .vcf-dl, .copy-btn, .m3d-hint, .m3d-btn { display: none !important; }
  * { animation: none !important; transition: none !important; }
  html { scroll-behavior: auto !important; }
`;

async function pagesInOrder(page) {
  await page.goto(base + '/index.html', { waitUntil: 'load' });
  const links = await page.$$eval('a[href*="projects/"]', as =>
    [...new Set(as.map(a => a.getAttribute('href').split('?')[0].split('#')[0]))]);
  return ['/index.html', ...links.map(l => '/' + l.replace(/^\.?\//, ''))];
}

async function render(page, path, widthPx, file, scale) {
  await page.goto(base + path + '?pdf=' + Date.now(), { waitUntil: 'load' });
  await page.addStyleTag({ content: PRINT_CSS });
  // always use the largest version of each image, and load every lazy image
  await page.$$eval('img[srcset]', imgs => imgs.forEach(i => {
    const best = i.getAttribute('srcset').split(',').map(x => x.trim().split(/\s+/)).sort((a, b) => parseInt(b[1]) - parseInt(a[1]))[0];
    if (best) { i.removeAttribute('srcset'); i.removeAttribute('sizes'); i.src = best[0]; }
  }));
  await page.$$eval('img[loading="lazy"]', imgs => imgs.forEach(i => (i.loading = 'eager')));
  await page.evaluate(async () => {
    for (let y = 0; y < document.body.scrollHeight; y += 600) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 40)); }
    window.scrollTo(0, 0);
    await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
    await document.fonts.ready;
  });
  // adapt live-only parts of the site for a static document
  const name = path.split('/').pop().replace('.html', '');
  await page.evaluate(([foldImg, EN, STILLS, DEMO]) => {
    // sideways-scrolling galleries: phone -> one image under another; wider screens -> two columns
    const narrow = window.innerWidth < 600;
    const set = (node, props) => Object.entries(props).forEach(([k, v]) => node.style.setProperty(k, v, 'important'));
    for (const el of document.querySelectorAll('body *')) {
      const cs = getComputedStyle(el);
      if (!['auto', 'scroll', 'hidden'].includes(cs.overflowX) || el.scrollWidth <= el.clientWidth + 8 || el.offsetParent === null || el.clientWidth < 100) continue;
      set(el, { display: 'grid', 'grid-template-columns': narrow ? '1fr' : '1fr 1fr', gap: narrow ? '20px' : '12px', overflow: 'visible', 'scroll-snap-type': 'none', width: 'auto' });
      const kids = [...el.children];
      kids.forEach(k => set(k, { width: 'auto', 'min-width': '0', 'max-width': '100%', flex: 'none', margin: '0' }));
      if (!narrow && kids.length % 2) set(kids[kids.length - 1], { 'grid-column': '1 / -1', 'justify-self': 'center', width: '50%' });
    }
    // the interactive 3D model -> still image of the fold stages
    const box = document.getElementById('ff3d');
    if (box) {
      const lead = box.querySelector('.lead'); if (lead) lead.textContent = EN ? 'The folding stages: from flat, through mid-fold, to open.' : 'שלבי הקיפול: מהמצב השטוח, דרך אמצע הקיפול, למצב הפתוח.';
      const inner = box.querySelector('.ff3d-box');
      if (inner) inner.outerHTML = '<figure class="fig" style="margin:24px 0 0"><img src="' + foldImg + '" alt="' + (EN ? 'FLATFOLD folding stages' : 'שלבי הקיפול של FLATFOLD') + '" style="width:100%;height:auto;display:block"></figure>';
    }
    // the 3D animations and the demo video -> a row of stills (two by two on phones)
    const grid = (imgs, alt) => '<div style="display:grid;grid-template-columns:repeat(' + (narrow ? 2 : 4) + ',1fr);gap:' + (narrow ? 8 : 12) + 'px;margin-top:' + (narrow ? 12 : 20) + 'px">' +
      imgs.map((src, k) => '<img src="' + src + '" alt="' + alt + ' ' + (k + 1) + '" style="width:100%;height:auto;display:block">').join('') + '</div>';
    if (STILLS) for (const sec of document.querySelectorAll('.m3d-sec')) {
      const lab = sec.querySelector('.lab'); if (lab) lab.textContent = EN ? 'Stages from the 3D animation' : 'שלבים מתוך ההנפשה';
      const box = sec.querySelector('.m3d-box'); if (box) box.outerHTML = grid(STILLS, EN ? 'Stage' : 'שלב');
    }
    if (DEMO) {
      for (const sec of document.querySelectorAll('.demo-sec')) {
        const lab = sec.querySelector('.lab'); if (lab) lab.textContent = EN ? 'Stages from the demo video' : 'שלבים מתוך סרטון ההדגמה';
        const box = sec.querySelector('.m3d-box'); if (box) box.outerHTML = grid(DEMO, EN ? 'Stage' : 'שלב');
      }
      for (const v of document.querySelectorAll('.demo-fig video')) v.outerHTML = grid(DEMO, EN ? 'Stage' : 'שלב');
      for (const c of document.querySelectorAll('.demo-fig figcaption')) c.textContent = (EN ? 'Stages from the demo video: ' : 'שלבים מתוך סרטון ההדגמה: ') + c.textContent;
    }
  }, [foldImg, EN, STILLS[name] || null, DEMO[name] || null]);
  await page.waitForTimeout(300);
  // keep images sharp but the file emailable: ~scale x their displayed size
  await page.evaluate(async (scale) => {
    for (const img of [...document.images]) {
      const w = img.clientWidth;
      if (!w || !img.naturalWidth || img.naturalWidth <= w * scale * 1.1) continue;
      const tw = Math.round(w * scale), th = Math.round(img.naturalHeight * tw / img.naturalWidth);
      const c = document.createElement('canvas'); c.width = tw; c.height = th;
      const x = c.getContext('2d'); x.imageSmoothingQuality = 'high';
      try { x.drawImage(img, 0, 0, tw, th); } catch (e) { continue; }
      let alpha = false;
      try { const d = x.getImageData(0, 0, tw, th).data; for (let i = 3; i < d.length; i += 4 * 97) if (d[i] < 250) { alpha = true; break; } } catch (e) { continue; }
      const url = alpha ? c.toDataURL('image/png') : c.toDataURL('image/jpeg', 0.86);
      await new Promise(r => { img.onload = img.onerror = r; img.src = url; });
    }
  }, scale);
  // project pages end with a button back to the list of all projects (links inside the PDF, see mergepdf.py)
  const projectsTop = await page.evaluate(([isIndex, EN]) => {
    if (isIndex) {
      const sec = document.querySelector('#projects, section.projects');
      return sec ? Math.round(sec.getBoundingClientRect().top + scrollY) : 0;
    }
    const box = document.createElement('div');
    box.className = 'wrap';
    box.style.cssText = 'padding:40px 16px 56px;text-align:center;';
    box.innerHTML = '<a class="btn" href="https://mosheb-design.github.io/index.html#projects" style="display:inline-block">' + (EN ? 'Back to all projects' : 'חזרה לכל הפרויקטים') + '</a>';
    (document.querySelector('main') || document.body).appendChild(box);
    return null;
  }, [path === '/index.html', EN]);
  if (projectsTop !== null) fs.writeFileSync(file.replace('.pdf', '-projects-top.json'), JSON.stringify(projectsTop));
  // printing lays out slightly taller than the screen: add a spacer at the very end, in the colour of the
  // last section, so nothing at the bottom is cut (the rest of the page keeps its own colours)
  const h = await page.evaluate(() => {
    window.scrollTo(0, document.documentElement.scrollHeight);
    let el = document.elementFromPoint(window.innerWidth / 2, window.innerHeight - 2) || document.body;
    let bg = 'rgba(0, 0, 0, 0)';
    while (el && (bg === 'rgba(0, 0, 0, 0)' || bg === 'transparent')) { bg = getComputedStyle(el).backgroundColor; el = el.parentElement; }
    window.scrollTo(0, 0);
    const spacer = document.createElement('div');
    spacer.style.cssText = `height:160px;background:${bg};`;
    document.body.appendChild(spacer);
    return Math.ceil(document.documentElement.scrollHeight);
  });
  await page.pdf({ path: file, width: widthPx + 'px', height: h + 'px', printBackground: true, pageRanges: '1' });
  return h;
}

(async () => {
  const b = await chromium.launch();
  const variants = [
    { name: 'desktop', ctx: { viewport: { width: 1280, height: 900 } }, width: 1280, scale: 2 },
    { name: 'phone', ctx: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 3 }, width: 390, scale: 3 },
  ];
  for (const v of variants) {
    const c = await b.newContext(v.ctx);
    if (process.env.LOCAL) await c.route(new URL(base).origin + '/**', r => {
      let f = decodeURIComponent(new URL(r.request().url()).pathname); if (f.endsWith('/')) f += 'index.html';
      f = require('path').join(process.env.LOCAL, f);
      if (!fs.existsSync(f)) return r.fulfill({ status: 404, body: '' });
      const T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.mp4': 'video/mp4', '.woff2': 'font/woff2', '.pdf': 'application/pdf', '.glb': 'model/gltf-binary' };
      r.fulfill({ status: 200, body: fs.readFileSync(f), contentType: T[require('path').extname(f)] || 'application/octet-stream' });
    });
    const p = await c.newPage();
    await p.emulateMedia({ media: 'screen' });
    const paths = await pagesInOrder(p);
    const titles = [];
    for (let i = 0; i < paths.length; i++) {
      const f = `${out}/${v.name}-${String(i).padStart(2, '0')}.pdf`;
      const h = await render(p, paths[i], v.width, f, v.scale);
      titles.push(await p.evaluate(() => (document.querySelector('h1')?.innerText || document.title).replace(/\s+/g, ' ').trim()));
      console.log(v.name, paths[i], h + 'px');
    }
    fs.writeFileSync(`${out}/${v.name}-order.json`, JSON.stringify(paths.map((p, k) => [p, titles[k]])));
    await c.close();
  }
  await b.close();
})();
