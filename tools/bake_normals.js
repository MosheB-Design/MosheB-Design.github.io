// Speed step for models with anim.look (lamp, zipper): the viewer's creased normals are worked out once here
// and stored in the glb, so phones don't compute them while the page opens. Then weld + meshopt-compress:
//   node tools/bake_normals.js <cad.glb from build_*.py> models/<x>-anim.json out.glb
//   npx @gltf-transform/cli weld out.glb w.glb && npx @gltf-transform/cli meshopt w.glb models/<x>.glb --level high --quantize-normal 8 --quantize-position 14
// and keep "baked": true in the anim's look.
// node bake.js <in.glb> <anim.json> <out.glb>: the viewer's creased normals worked out once, stored in the glb
const { chromium } = require('playwright'); const fs = require('fs');
(async () => { const [inp, animp, out] = process.argv.slice(2); const b = await chromium.launch(); const p = await b.newPage();
  p.on('console', m => console.log('page:', m.text())); p.on('pageerror', e => console.log('ERR', e.message));
  await p.setContent(`<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script>
  <script type="module">
  import * as THREE from 'three'; import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
  import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js'; import { toCreasedNormals } from 'three/addons/utils/BufferGeometryUtils.js';
  window.bake = async (b64, anim) => {
    const buf = Uint8Array.from(atob(b64), c => c.charCodeAt(0)).buffer;
    const g = await new GLTFLoader().parseAsync(buf, '');
    const names = new Set(anim.parts.map(a => a.n)); let n = 0;
    g.scene.traverse(o => { if (!o.isMesh || !names.has(o.name)) return; o.geometry.deleteAttribute('color');
      o.geometry = toCreasedNormals(o.geometry, THREE.MathUtils.degToRad(anim.look.crease ?? 35)); n++; });
    const r = await new GLTFExporter().parseAsync(g.scene, { binary: true });
    let s = ''; const u = new Uint8Array(r); for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768));
    return [btoa(s), n]; };
  window.ready = 1;
  </script>`);
  await p.waitForFunction(() => window.ready);
  const [o, n] = await p.evaluate(([b, a]) => window.bake(b, a), [fs.readFileSync(inp).toString('base64'), JSON.parse(fs.readFileSync(animp))]);
  fs.writeFileSync(out, Buffer.from(o, 'base64')); console.log(out, n, 'meshes', fs.statSync(out).size); await b.close(); })();
