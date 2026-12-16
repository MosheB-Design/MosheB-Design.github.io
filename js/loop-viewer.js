// Looping 3D animations (balance bike, shower brush, USB case): the model plays its movement on its own,
// like a GIF, and slowly turns. Dragging sideways rotates it; vertical swipes keep scrolling the page.
// three.js loads only when the animation scrolls into view; it pauses while off screen.
const EN = document.documentElement.lang === 'en';
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const narrow = matchMedia('(max-width: 899px)');

document.querySelectorAll('.m3d-sec').forEach(sec => {
  // the page has a desktop layout (.desk) and a phone layout (.pm): show the block in the visible one
  const deskAnchor = document.querySelector(sec.dataset.afterDesk || '.desk .sl');
  const phoneAnchor = document.querySelector(sec.dataset.afterPhone || '.pm > .fig');
  function place() {
    // the phone layout can be hidden while the screen still counts as narrow (a tablet): use the one shown
    const shown = el => el && el.offsetParent !== null;
    const a = narrow.matches && shown(phoneAnchor) ? phoneAnchor : shown(deskAnchor) ? deskAnchor : phoneAnchor;
    if (a && a.nextElementSibling !== sec) a.after(sec);
  }
  place();
  narrow.addEventListener('change', place);

  const stage = sec.querySelector('.m3d');
  const status = sec.querySelector('.m3d-status');
  // start only once the page itself has finished loading, so the 3D never slows the first screen
  afterLoad(() => {
    const io = new IntersectionObserver(es => {
      if (es.some(e => e.isIntersecting)) {
        io.disconnect();
        start(stage, status).catch(err => {
          status.textContent = EN ? 'The model can’t be shown in this browser.' : 'לא ניתן להציג את המודל בדפדפן הזה.';
          console.error(err);
        });
      }
    }, { rootMargin: '0px' });
    io.observe(sec);
  });
});

function afterLoad(fn) {
  const idle = () => (window.requestIdleCallback ? requestIdleCallback(fn, { timeout: 2000 }) : setTimeout(fn, 300));
  if (document.readyState === 'complete') idle(); else addEventListener('load', idle, { once: true });
}

// models may be meshopt-compressed (tools: gltf-transform meshopt); the decoder loads only with three.js
async function loader(THREE) {
  const [{ GLTFLoader }, { MeshoptDecoder }] = await Promise.all([
    import('three/addons/loaders/GLTFLoader.js'), import('three/addons/libs/meshopt_decoder.module.js')]);
  return () => new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
}

async function start(stage, status) {
  status.textContent = EN ? 'Loading model…' : 'טוען מודל…';
  const THREE = await import('three');
  const GLTFLoader = await loader(THREE);
  const [gltf, anim] = await Promise.all([
    GLTFLoader().loadAsync(stage.dataset.src),
    fetch(stage.dataset.anim).then(r => r.json()),
  ]);

  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  stage.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight(0xffffff, 0x8a7d74, 2.3));
  const key = new THREE.DirectionalLight(0xffffff, 3);
  key.position.set(-1.5, 2.5, 2);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0xffffff, 1.4);
  rim.position.set(2, 1, -2);
  scene.add(rim);

  // optional anim.look: a real material instead of the plain CAD look – smooth normals that keep sharp edges,
  // a physical material and soft studio reflections. { crease, roughness, metalness, clearcoat, clearcoatRoughness, env }
  // look.baked: the creased normals are already stored in the model file (tools/bake_normals.js), so the phone
  // doesn't compute them while the page opens
  const look = anim.look;
  let creased = null;
  if (look) {
    if (!look.baked) creased = (await import('three/addons/utils/BufferGeometryUtils.js')).toCreasedNormals;
    if (look.env) {
      const { RoomEnvironment } = await import('three/addons/environments/RoomEnvironment.js');
      const pm = new THREE.PMREMGenerator(renderer);
      scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
      pm.dispose();
    }
  }
  // optional anim.mat: per-part overrides, e.g. { part: { metalness, roughness, opacity } } for metal parts or a
  // see-through housing that shows the mechanism inside
  const mats = {};
  const matFor = (c, o = {}) => {
    const key = c + JSON.stringify(o);
    if (mats[key]) return mats[key];
    const m = look
      ? new THREE.MeshPhysicalMaterial({ color: c, roughness: o.roughness ?? look.roughness ?? 0.5, metalness: o.metalness ?? look.metalness ?? 0,
          clearcoat: look.clearcoat ?? 0, clearcoatRoughness: look.clearcoatRoughness ?? 0.4, envMapIntensity: look.env ?? 1 })
      : new THREE.MeshStandardMaterial({ color: c, roughness: o.roughness ?? 0.55, metalness: o.metalness ?? 0, flatShading: true });
    if (o.opacity != null) { m.transparent = true; m.opacity = o.opacity; m.depthWrite = false; }
    return (mats[key] = m);
  };
  const byName = Object.fromEntries(anim.parts.map(a => [a.n, a]));
  const parts = [];
  const meshes = [];
  gltf.scene.traverse(o => { if (o.isMesh && byName[o.name]) meshes.push(o); });
  meshes.forEach(o => {
    o.geometry.deleteAttribute('color');
    if (look && look.baked) { /* normals come from the file */ }
    else if (look) o.geometry = creased(o.geometry, THREE.MathUtils.degToRad(look.crease ?? 35));
    else o.geometry.computeVertexNormals();
    o.material = matFor((anim.colors && anim.colors[o.name]) || anim.color, anim.mat && anim.mat[o.name]);
    if (o.material.transparent) o.renderOrder = 1;
    const a = byName[o.name];
    // a compressed mesh keeps its dequantize transform on its own node: animate a holder around it instead
    let obj = o;
    if (o.position.lengthSq() || o.scale.x !== 1 || o.scale.y !== 1 || o.scale.z !== 1 || o.quaternion.w !== 1) { obj = new THREE.Group(); obj.name = o.name; obj.add(o); }
    parts.push({ mesh: o, obj, P: a.p.map(v => new THREE.Vector3(...v)), Q: a.q.map(v => new THREE.Quaternion(...v)),
                 S: a.s && a.s.map(v => new THREE.Vector3(...v)) });   // optional per-frame scale (a cord that gets shorter)
  });
  const model = new THREE.Group();
  parts.forEach(p => model.add(p.obj));
  scene.add(model);

  // optional anim.glow: parts that light up during the loop, like a lamp turning on.
  // { n: [part names], color, emissive: strength, light: [x, y, z] or a list of them (point lights), power, dist,
  //   bloom: { strength, radius, threshold } (the light spills out around what glows), k: per-frame level 0..1 }
  const glow = anim.glow;
  let glowMat = null, glowLights = [], bloomPass = null, composer = null;
  if (glow) {
    glowMat = matFor(anim.color).clone();
    glowMat.emissive = new THREE.Color(glow.color);
    glowMat.emissiveIntensity = 0;
    parts.forEach(p => { if (glow.n.includes(p.mesh.name)) p.mesh.material = glowMat; });
    if (glow.light) {
      for (const at of Array.isArray(glow.light[0]) ? glow.light : [glow.light]) {
        const l = new THREE.PointLight(glow.color, 0, glow.dist ?? 0, 2);   // dist: how far the light reaches
        l.position.set(...at);
        model.add(l);
        glowLights.push(l);
      }
    }
  }

  const N = parts[0].P.length;
  function pose(t, light) {                // t in [0, 1): loops back to the first frame; light: the glow (0..1) instead of the loop's
    const x = ((t % 1) + 1) % 1 * N, k = Math.floor(x) % N, k2 = (k + 1) % N, f = x - Math.floor(x);
    for (const p of parts) {
      p.obj.position.lerpVectors(p.P[k], p.P[k2], f);
      p.obj.quaternion.slerpQuaternions(p.Q[k], p.Q[k2], f);
      if (p.S) p.obj.scale.lerpVectors(p.S[k], p.S[k2], f);
    }
    if (glowMat) {
      const g = light ?? glow.k[k] + (glow.k[k2] - glow.k[k]) * f;
      glowMat.emissiveIntensity = g * (glow.emissive ?? 1.5);
      for (const l of glowLights) l.intensity = g * (glow.power ?? 0.01);
      if (bloomPass) bloomPass.strength = g * (glow.bloom.strength ?? 1);
    }
  }

  // optional anim.hands: gloved hands (and the sleeves of their forearms) that come in, press the model and leave, as
  // the real lamp is worked. { src: their glb, next to the model, made in the model's frame at the moment they touch
  // the part; part: the part they press (they go down with it); away: the way each comes from and leaves, along its
  // arm: [x, y, z] for all, or { r: [...], l: [...] } by the end of the mesh names (glove_r, sleeve_l ...) }
  let hands = null;
  if (anim.hands && anim.press) {
    const H = anim.hands;
    const hg = await GLTFLoader().loadAsync(new URL(H.src, new URL(stage.dataset.src, location.href)).href);
    const glove = new THREE.MeshStandardMaterial({ color: 0x7d776f, roughness: 0.95 }),
          sleeve = new THREE.MeshStandardMaterial({ color: 0x3a4150, roughness: 0.85 });
    const arm = new THREE.Group(), groups = {};
    hg.scene.traverse(o => { if (!o.isMesh) return;
      const side = Array.isArray(H.away) ? '' : o.name.split('_').pop();
      if (!groups[side]) { groups[side] = new THREE.Group(); groups[side].userData.away = new THREE.Vector3(...(side ? H.away[side] : H.away)); arm.add(groups[side]); }
      const m = o.clone(); m.material = o.name.startsWith('sleeve') ? sleeve : glove;
      m.geometry.computeVertexNormals(); groups[side].add(m); });
    const shell = parts.find(p => p.mesh.name === H.part).obj;
    let y0 = null;
    hands = { arm, set(m0, h) {      // h: 0 = touching .. 1 = gone, back along the arm and out of the picture
      if (y0 === null) y0 = shell.position.y;
      for (const g of arm.children) { g.position.copy(g.userData.away).multiplyScalar(h * 0.5); g.position.y += shell.position.y - y0; }
      arm.visible = h < 0.98;
    } };
  }

  // frame the whole movement: union of the bounding boxes over the loop
  const box = new THREE.Box3();
  for (let i = 0; i < N; i += 3) { pose(i / N); model.updateMatrixWorld(true); box.union(new THREE.Box3().setFromObject(model)); }
  // framed on the model alone (the hands only pass through), then the hands are added
  const c = box.getCenter(new THREE.Vector3()), size = box.getSize(new THREE.Vector3()), R = size.length() / 2;
  if (hands) { pose(anim.press[0]); model.add(hands.arm); hands.set(0, 1); }
  const camera = new THREE.PerspectiveCamera(22, 1, R / 50, R * 20);
  const dir = new THREE.Vector3(...(stage.dataset.view || '-1,0.6,1.4').split(',').map(Number)).normalize();
  if (glow && glow.bloom) {
    const [{ EffectComposer }, { RenderPass }, { UnrealBloomPass }, { OutputPass }] = await Promise.all([
      import('three/addons/postprocessing/EffectComposer.js'), import('three/addons/postprocessing/RenderPass.js'),
      import('three/addons/postprocessing/UnrealBloomPass.js'), import('three/addons/postprocessing/OutputPass.js')]);
    // the glow is drawn over the panel colour, so the scene gets that colour as its background
    scene.background = new THREE.Color(getComputedStyle(stage.closest('.m3d-box') || stage).backgroundColor);
    composer = new EffectComposer(renderer);
    composer.addPass(new RenderPass(scene, camera));
    bloomPass = new UnrealBloomPass(new THREE.Vector2(256, 256), 0, glow.bloom.radius ?? 0.4, glow.bloom.threshold ?? 1);
    composer.addPass(bloomPass);
    composer.addPass(new OutputPass());
  }
  // distance at which the whole movement stays in frame from every angle of the slow turn
  const SWAY = THREE.MathUtils.degToRad(32);   // the camera swings gently left and right instead of turning all the way round
  const corners = [];
  for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) corners.push(new THREE.Vector3(x, y, z).sub(c));
  function fit() {
    const tv = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)), th = tv * camera.aspect;
    let d = 0;
    for (let i = -4; i <= 4; i++) {
      const v = dir.clone().applyAxisAngle(new THREE.Vector3(0, 1, 0), i * SWAY / 4);
      const right = new THREE.Vector3(0, 1, 0).cross(v).normalize(), up = v.clone().cross(right).normalize();
      for (const k of corners) d = Math.max(d, k.dot(v) + Math.abs(k.dot(right)) / th, k.dot(v) + Math.abs(k.dot(up)) / tv);
    }
    return d * 1.06 / (+stage.dataset.zoom || 1);   // data-zoom: closer, where the full sweep box is more than the model needs
  }
  // own drag handling, like the FLATFOLD chair: a swipe that starts up or down scrolls the page and leaves the model alone
  // (touch-action pan-y). A drag that starts sideways grabs the model; from then on the same drag also tilts it up and down.
  const cv = renderer.domElement;
  cv.style.touchAction = 'pan-y';
  cv.style.cursor = 'grab';
  let touched = false, yaw = 0, pitch = 0, drag = null;
  cv.addEventListener('pointerdown', e => {
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, on: e.pointerType === 'mouse' };
    if (e.pointerType === 'mouse') { cv.setPointerCapture(e.pointerId); cv.style.cursor = 'grabbing'; }
  });
  cv.addEventListener('pointermove', e => {
    if (!drag || e.pointerId !== drag.id) return;
    if (!drag.on) {                  // touch: only a mostly sideways start counts as grabbing the model
      const dx = Math.abs(e.clientX - drag.x0), dy = Math.abs(e.clientY - drag.y0);
      if (dx < 6 || dx < dy) return;
      drag.on = true; drag.x = e.clientX; drag.y = e.clientY;
    }
    if (!touched) { yaw = SWAY * Math.sin((performance.now() - t0 - paused) / 16000 * Math.PI * 2); touched = true; }
    const k = Math.PI * 1.2 / cv.clientWidth;
    yaw -= (e.clientX - drag.x) * k;
    pitch = Math.max(-1.1, Math.min(0.9, pitch + (e.clientY - drag.y) * k));
    drag.x = e.clientX; drag.y = e.clientY;
  });
  // once the model is grabbed, the same finger must not scroll the page (Safari needs this on top of touch-action)
  cv.addEventListener('touchmove', e => { if (drag && drag.on) e.preventDefault(); }, { passive: false });
  const end = e => { if (drag && e.pointerId === drag.id) { drag = null; cv.style.cursor = 'grab'; } };
  ['pointerup', 'pointercancel', 'lostpointercapture'].forEach(n => cv.addEventListener(n, end));
  const Y = new THREE.Vector3(0, 1, 0), sph = new THREE.Spherical();
  function place(a, p = 0) {
    sph.setFromVector3(dir.clone().applyAxisAngle(Y, a));
    sph.phi = Math.max(0.12, Math.min(Math.PI - 0.12, sph.phi - p));   // tilt: drag down to look from above
    // data-push: extra closeness on top of data-zoom (read every frame, so a recording can move in and out)
    const D = dist / (+stage.dataset.push || 1);
    camera.position.copy(c).add(new THREE.Vector3().setFromSpherical(sph).multiplyScalar(D));
    camera.lookAt(c);
    // data-lift: moves the camera up (+) or down (-), in half frame heights, to centre a movement that is not centred;
    // data-shift: the same sideways (+ moves the view right), in half frame widths
    const lift = +stage.dataset.lift || 0, shift = +stage.dataset.shift || 0;
    if (lift || shift) { const tv = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)), m = new THREE.Vector3()
        .addScaledVector(new THREE.Vector3(0, 1, 0).applyQuaternion(camera.quaternion), lift * D * tv)
        .addScaledVector(new THREE.Vector3(1, 0, 0).applyQuaternion(camera.quaternion), shift * D * tv * camera.aspect);
      camera.position.add(m); camera.lookAt(c.clone().add(m)); }
  }

  let dist = 1;
  function resize() {
    const w = stage.clientWidth, h = stage.clientHeight;
    renderer.setSize(w, h, false);
    if (composer) { composer.setPixelRatio(renderer.getPixelRatio()); composer.setSize(w, h); }
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    dist = fit();
    place(touched ? yaw : 0, touched ? pitch : 0);
  }
  new ResizeObserver(resize).observe(stage);
  let t0 = performance.now(), paused = 0, pausedAt = 0;
  resize();

  // optional anim.press: [loop time up, loop time all the way down]. A button works the model like a push latch (the
  // lamp: like a handle-less kitchen door): the first press takes it all the way down, where it catches and stays
  // (locked and lit) a little above the bottom; the next press pushes it down to the bottom again, which lets go, and
  // it springs back up.
  // Once used, the button takes over from the loop.
  let manual = null, move = null, locked = false;
  const st = { m: 0, h: 1, g: 0 };      // travel; the hand: 0 touching .. 1 gone; the light
  const LATCH = 0.85;                       // where it rests when caught, a little above the bottom (the next press pushes it down to let go)
  const ease = x => x * x * (3 - 2 * x), easeOut = x => 1 - (1 - x) * (1 - x) * (1 - x), easeIn = x => x * x * x;
  if (anim.press) {
    if (!document.getElementById('m3d-press-css')) {
      const css = document.createElement('style');
      css.id = 'm3d-press-css';
      css.textContent = `.m3d-btn{position:absolute;right:14px;bottom:14px;z-index:2;display:flex;align-items:center;gap:10px;padding:10px 18px 10px 12px;border:0;border-radius:999px;background:var(--ink);color:var(--panel);font:inherit;font-size:15px;font-weight:700;cursor:pointer;user-select:none;-webkit-tap-highlight-color:transparent;transition:transform .12s}
.m3d-btn::before{content:"";width:18px;height:18px;border-radius:50%;border:3px solid currentColor;box-sizing:border-box;transition:background .2s}
.m3d-btn.on::before{background:#ffc870;border-color:#ffc870}
.m3d-btn:active{transform:scale(.96)}
.m3d-btn:disabled{opacity:.55;cursor:default;transform:none}
.m3d-btn:focus-visible{outline:2px solid var(--ochre);outline-offset:3px}`;
      document.head.appendChild(css);
    }
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'm3d-btn';
    const label = () => {
      btn.textContent = EN ? 'Press' : 'לחיצה';
      btn.setAttribute('aria-label', locked ? (EN ? 'Press again: the lamp lets go and comes back up' : 'לחיצה נוספת: גוף התאורה משתחרר ועולה למעלה')
                                            : (EN ? 'Press: the lamp goes down, locks and lights up' : 'לחיצה: גוף התאורה יורד, ננעל ונדלק'));
      btn.classList.toggle('on', locked);
    };
    label();
    stage.appendChild(btn);
    // a move: list of [{m: travel, h: hands away, o: hands opacity}, seconds, easing], each from where the last ended
    const run = steps => { move = { from: { ...st }, steps, i: 0, t: performance.now() }; btn.disabled = true; };
    btn.addEventListener('click', () => {
      if (move) return;                                   // one press at a time: the button waits for the movement to end
      const H = !!hands;
      // down, gathering speed, to the bottom, where it lights at once; it comes back up a little to where it catches, and the hands let go
      if (!locked) run([...(H ? [[{ h: 0 }, 0.8, easeOut]] : []), [{ m: 0.88 }, 0.5, x => x * x], [{ m: 1, g: 1 }, 0.035, x => x],
                        [{ m: LATCH }, 0.3, easeOut],
                        ...(H ? [[{ h: 0 }, 0.15, ease], [{ h: 1 }, 0.8, easeIn]] : [])]);
      // pushed down from where it caught to the bottom (seen), held a moment, then it lets go, goes off and springs up
      else run([...(H ? [[{ h: 0 }, 0.8, easeOut]] : []), [{ m: 1 }, 0.4, ease], [{}, 0.15, ease], [{ g: 0 }, 0.12, ease],
                [{ m: 0, h: H ? 0.06 : 0 }, 0.7, easeOut], ...(H ? [[{ h: 1 }, 0.8, easeIn]] : [])]);
      locked = !locked;
      label();
    });
    btn.addEventListener('m3d-done', label);
  }
  function stepMove(now) {
    if (!move) return;
    for (;;) {
      const [to, dur, f] = move.steps[move.i], x = (now - move.t) / 1000 / dur, k = f(Math.min(1, Math.max(0, x)));
      for (const key in to) st[key] = move.from[key] + (to[key] - move.from[key]) * k;
      manual = st.m;
      if (x < 1) return;
      Object.assign(move.from, st); move.t += dur * 1000; move.i++;
      if (move.i >= move.steps.length) { move = null; stage.querySelector('.m3d-btn').disabled = false; return; }
    }
  }

  pose(0);
  status.hidden = true;
  let visible = true;
  new IntersectionObserver(es => {
    const v = es[0].isIntersecting;
    if (!v && visible) pausedAt = performance.now();
    if (v && !visible) paused += performance.now() - pausedAt;
    visible = v;
  }).observe(stage);

  renderer.setAnimationLoop(now => {
    if (!visible) return;
    const el = now - t0 - paused;
    stepMove(now);
    if (manual !== null) pose(anim.press[0] + manual * (anim.press[1] - anim.press[0]), st.g);
    if (hands) hands.set(st.m, st.h);
    if (!reduce) {
      if (manual === null) pose(el / anim.dur);
      if (!touched) place(SWAY * Math.sin(el / 16000 * Math.PI * 2));
    }
    if (touched) place(yaw, pitch);
    if (composer) composer.render(); else renderer.render(scene, camera);
  });
}
