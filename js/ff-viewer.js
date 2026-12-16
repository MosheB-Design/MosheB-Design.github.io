// FLATFOLD 3D viewer: the assembled chair, moving between its flat and open states.
// three.js loads only when the section scrolls into view.
const box = document.getElementById('ff3d');
const stage = box.querySelector('.ff3d-stage');
const status = box.querySelector('.ff3d-status');
const slider = box.querySelector('.ff3d-range');
const btnFlat = box.querySelector('[data-state="flat"]');
const btnOpen = box.querySelector('[data-state="open"]');
const EN = document.documentElement.lang === 'en';
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

// The page has a desktop layout (.fw) and a separate phone layout (.pm); show the viewer in whichever is visible.
const narrow = matchMedia('(max-width: 899px)');
const deskParent = box.parentNode, deskNext = box.nextElementSibling;
const mobAnchor = document.querySelector('.pm .fig.hero');
function place() {
  if (narrow.matches && mobAnchor) mobAnchor.after(box);
  else deskParent.insertBefore(box, deskNext);
}
place();
narrow.addEventListener('change', place);

async function start() {
  status.textContent = EN ? 'Loading model…' : 'טוען מודל…';
  const THREE = await import('three');
  const { OrbitControls } = await import('three/addons/controls/OrbitControls.js');
  const { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js');

  const [gltf, anim] = await Promise.all([
    stage.dataset.src.endsWith('.b64.txt')
      ? fetch(stage.dataset.src).then(r => r.text()).then(t => {
          const bin = Uint8Array.from(atob(t.trim()), c => c.charCodeAt(0));
          return new GLTFLoader().parseAsync(bin.buffer, '');
        })
      : new GLTFLoader().loadAsync(stage.dataset.src),
    fetch(stage.dataset.anim).then(r => r.json()),
  ]);

  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  stage.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(32, 1, 0.01, 50);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x8a7d74, 2.4));
  const key = new THREE.DirectionalLight(0xffffff, 3.2);
  key.position.set(-1.5, 2.5, 2);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0xffffff, 1.6);
  rim.position.set(2, 1, -2);
  scene.add(rim);

  const mat = new THREE.MeshStandardMaterial({ color: 0x3b3431, roughness: 0.5, metalness: 0, flatShading: true });
  const parts = [];
  const byName = Object.fromEntries(anim.map(a => [a.n, a]));
  gltf.scene.traverse(o => {
    if (!o.isMesh || !byName[o.name]) return;
    o.geometry.deleteAttribute('color');
    o.geometry.computeVertexNormals();
    o.material = mat;
    const a = byName[o.name];
    parts.push({
      mesh: o,
      P: a.p.map(v => new THREE.Vector3(...v)),
      Q: a.q.map(v => new THREE.Quaternion(...v)),
    });
  });
  const chair = new THREE.Group();
  parts.forEach(p => chair.add(p.mesh));
  scene.add(chair);

  // floor shadow-ish disc for grounding
  const floor = new THREE.Mesh(
    new THREE.CircleGeometry(0.75, 64),
    new THREE.MeshBasicMaterial({ color: 0x2e2825, transparent: true, opacity: 0.1 })
  );
  floor.rotation.x = -Math.PI / 2;
  scene.add(floor);

  // t runs 0 (flat) → 1 (open) through the fold steps exported from SolidWorks
  const last = parts[0].P.length - 1;
  function pose(t) {
    const x = Math.min(Math.max(t, 0), 1) * last;
    const k = Math.min(Math.floor(x), last - 1);
    const f = x - k;
    for (const p of parts) {
      p.mesh.position.lerpVectors(p.P[k], p.P[k + 1], f);
      p.mesh.quaternion.slerpQuaternions(p.Q[k], p.Q[k + 1], f);
    }
  }

  // centre the floor and camera on the open chair
  pose(1);
  const bb = new THREE.Box3().setFromObject(chair);
  const c = bb.getCenter(new THREE.Vector3());
  floor.position.set(c.x, 0.001, c.z);

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.enablePan = false;
  // On touch screens let vertical swipes scroll the page; horizontal drags rotate, two fingers zoom.
  renderer.domElement.style.touchAction = 'pan-y';
  controls.target.set(c.x, 0.58, c.z);
  camera.position.set(c.x - 1.56, 1.14, c.z + 2.02);   // close enough that the chair fills the frame
  controls.minDistance = 1.2;
  controls.maxDistance = 6;
  controls.maxPolarAngle = Math.PI * 0.53;
  controls.autoRotate = !reduce;
  controls.autoRotateSpeed = 0.6;
  renderer.domElement.addEventListener('pointerdown', () => { controls.autoRotate = false; });
  // The mouse wheel scrolls the page, also over the chair; zoom is Ctrl + wheel, or a two-finger pinch (a trackpad pinch
  // arrives as a wheel event with ctrlKey). Caught on the stage, before it reaches OrbitControls on the canvas.
  stage.addEventListener('wheel', e => { if (!e.ctrlKey) e.stopPropagation(); }, { capture: true, passive: true });

  function resize() {
    const w = stage.clientWidth, h = stage.clientHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  new ResizeObserver(resize).observe(stage);
  resize();

  // state: t = 0 flat, 1 open
  let t = 0, target = 0;
  const ease = x => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
  let from = 0, startTime = 0;
  const DUR = 4000;
  function go(to) {
    if (reduce) { t = target = to; return; }
    from = t; target = to; startTime = performance.now();
  }
  function setButtons() {
    btnFlat.setAttribute('aria-pressed', String(target === 0));
    btnOpen.setAttribute('aria-pressed', String(target === 1));
  }
  btnFlat.addEventListener('click', () => { go(0); setButtons(); });
  btnOpen.addEventListener('click', () => { go(1); setButtons(); });
  slider.addEventListener('input', () => {
    t = target = from = Number(slider.value) / 100;
    btnFlat.setAttribute('aria-pressed', String(t === 0));
    btnOpen.setAttribute('aria-pressed', String(t === 1));
  });

  pose(0);
  status.hidden = true;
  // open once, shortly after it appears
  setTimeout(() => { go(1); setButtons(); }, 700);

  renderer.setAnimationLoop(now => {
    if (t !== target && startTime) {
      const k = Math.min(1, (now - startTime) / DUR);
      t = from + (target - from) * ease(k);
      if (k === 1) t = target;
      slider.value = String(Math.round(t * 100));
    }
    pose(t);
    controls.update();
    renderer.render(scene, camera);
  });
}

// start only once the page itself has finished loading, so the 3D never slows the first screen
function watch() {
  const io = new IntersectionObserver(es => {
    if (es.some(e => e.isIntersecting)) {
      io.disconnect();
      start().catch(err => { status.textContent = EN ? 'The model can’t be shown in this browser.' : 'לא ניתן להציג את המודל בדפדפן הזה.'; console.error(err); });
    }
  }, { rootMargin: '0px' });
  io.observe(box);
}
const idle = () => (window.requestIdleCallback ? requestIdleCallback(watch, { timeout: 2000 }) : setTimeout(watch, 300));
if (document.readyState === 'complete') idle(); else addEventListener('load', idle, { once: true });
