// Computer with a mouse or trackpad only (the phone keeps its own free scrolling).
// The page moves one part at a time: each turn of the wheel, or each swipe on a trackpad, glides to the start of the
// next part, so nobody has to aim the wheel to see a whole part. Parts taller than the screen are first narrowed until
// they fit; a part that still cannot fit is shown in screen-sized steps before the page moves on.
// Ctrl + wheel (zoom, and the 3D chair) and text fields are left alone.
(function () {
  var mq = matchMedia('(min-width: 901px) and (hover: hover) and (pointer: fine)');
  if (!mq.matches || matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  document.documentElement.classList.add('pg');
  var ROOTS = '.intro, .projects, .about, .contact-sec, .fw > .fw-sec, .desk > section, .deck .pn',
      MIN_W = 0.6,           // a part may be narrowed to this share of its width to fit the screen
      units = [], busy = false, lock = false, lastT = 0, lastMag = 0;

  function head() { var t = document.querySelector('header.top'); return t ? t.offsetHeight : 0; }
  function avail() { return innerHeight - head(); }
  function shown(el) { return el.offsetParent !== null && el.offsetHeight > 30 && getComputedStyle(el).position !== 'absolute'; }
  function box(el) { var r = el.getBoundingClientRect(); return { t: r.top + scrollY, b: r.bottom + scrollY, h: r.height }; }
  function kids(el) { return [].filter.call(el.children, shown); }

  // Narrow an element (keeping it centred) until its height fits the budget; undo and report false when it cannot.
  function fit(el, budget) {
    if (el.offsetHeight <= budget) return true;
    var W = el.getBoundingClientRect().width;
    el.style.marginLeft = el.style.marginRight = 'auto';
    // narrowing shrinks pictures but makes text taller, so try widths from wide to narrow and keep the first that fits
    for (var f = 0.96; f >= MIN_W - 0.001; f -= 0.03) {
      el.style.maxWidth = Math.floor(W * f) + 'px';
      if (el.offsetHeight <= budget) { el.classList.add('pg-fit'); return true; }
    }
    el.style.maxWidth = el.style.marginLeft = el.style.marginRight = '';
    return false;
  }

  // Split a part that is too tall into runs of its children that each fit the screen.
  function split(el, budget, out, first) {
    var list = kids(el), group = null;
    if (list.length === 1 && list[0].offsetHeight > budget) return split(list[0], budget, out, first);
    if (list.length < 2) { out.push({ a: el, z: el, pad: first ? 0 : 24 }); return; }
    list.forEach(function (c, n) {
      // a short heading or text keeps company with what follows it: narrow that to fit beside it if needed
      if (group && group.a === group.z && group.a.offsetHeight < budget * 0.4) {
        var gt = Math.min(box(group.a).t, box(c).t), rest = budget - (box(c).t - gt);
        if (box(c).b - gt > budget && rest > budget * 0.5) fit(c, rest);
      }
      if (c.offsetHeight > budget && !fit(c, budget)) {
        if (group) out.push(group); group = null;
        if (kids(c).length > 1) split(c, budget, out, first && n === 0);
        else out.push({ a: c, z: c, pad: 24 });
        return;
      }
      if (group) {
        var t = Math.min(box(group.a).t, box(c).t), b = Math.max(box(group.z).b, box(c).b);
        if (b - t <= budget) { group.z = c; return; }
        // a short heading at the end of a run belongs with what comes after it
        var p = list[n - 1];
        if (group.z === p && group.a !== p && p.offsetHeight < budget * 0.2 && box(c).b - box(p).t <= budget) {
          group.z = list[n - 2]; out.push(group);
          group = { a: p, z: c, pad: 24 }; return;
        }
        out.push(group);
      }
      group = { a: c, z: c, pad: first && n === 0 ? 0 : 24, top: first && n === 0 ? el : null };
    });
    if (group) out.push(group);
  }

  function build() {
    document.querySelectorAll('.pg-fit').forEach(function (el) {
      el.style.maxWidth = el.style.marginLeft = el.style.marginRight = ''; el.classList.remove('pg-fit');
    });
    units = [];
    var A = avail() - 24, roots = [].filter.call(document.querySelectorAll(ROOTS), shown);
    roots.forEach(function (el, n) {
      var lead = n === 0 ? box(el).t - head() : 0;      // the page title above the first part
      if (n === 0 && lead > 0 && fit(el, A - lead)) return;   // the title and the first part share the first screen
      if (fit(el, A)) units.push({ a: el, z: el, pad: 0 });
      else split(el, A, units, true);
    });
  }

  function targets() {
    var H = head();
    return units.map(function (u) {
      var a = u.top || u.a;
      return { t: Math.max(0, Math.round(box(a).t - H - (u.top ? 0 : u.pad))), b: box(u.z).b };
    });
  }

  function go(dir) {
    var y = scrollY, H = head(), A = innerHeight - H, max = document.documentElement.scrollHeight - innerHeight,
        T = [{ t: 0, b: 0 }].concat(targets()), i = 0, to;
    for (var k = 0; k < T.length; k++) if (T[k].t <= y + 4) i = k;
    if (dir > 0) {
      if (T[i].b > y + innerHeight + 80) to = Math.min(y + A * 0.85, T[i].b - innerHeight + 24);   // the rest of a tall part
      else to = i + 1 < T.length ? T[i + 1].t : max;
      if (i + 1 < T.length) to = Math.min(to, T[i + 1].t);
    } else {
      if (y > T[i].t + 4) to = Math.max(T[i].t, y - A * 0.85, i > 0 && T[i].b > y ? T[i].t : -1);
      else to = i > 0 ? Math.max(T[i - 1].t, Math.min(T[i - 1].b - innerHeight + 24, T[i].t - A * 0.85)) : 0;
    }
    to = Math.max(0, Math.min(max, Math.round(to)));
    if (Math.abs(to - y) > 2) glide(to);
  }

  function glide(to) {
    var from = scrollY, d = to - from, dur = Math.max(480, Math.min(820, 380 + Math.abs(d) * 0.45)), t0 = performance.now();
    busy = lock = true;
    (function step(now) {
      var p = Math.min(1, (now - t0) / dur), e = p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
      scrollTo({ top: from + d * e, behavior: 'instant' });
      if (p < 1) requestAnimationFrame(step); else { busy = false; lastT = performance.now(); }
    })(t0);
  }

  function scrollsItself(el) {
    for (; el && el !== document.body && el.nodeType === 1; el = el.parentElement) {
      var o = getComputedStyle(el).overflowY;
      if ((o === 'auto' || o === 'scroll') && el.scrollHeight > el.clientHeight + 2) return true;
    }
    return false;
  }

  addEventListener('wheel', function (e) {
    if (e.ctrlKey || !mq.matches || Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
    if (scrollsItself(e.target) || document.querySelector('.lb.open, .lb[open], dialog[open]')) return;
    e.preventDefault();
    var now = performance.now(), gap = now - lastT, mag = Math.abs(e.deltaY) * (e.deltaMode === 1 ? 16 : 1);
    lastT = now;
    if (busy) { lastMag = mag; return; }
    // the tail of the same swipe (trackpad momentum, or a quick spin of the wheel) moves nothing more
    if (lock && gap < 200 && !(mag > 20 && mag > lastMag * 1.8)) { lastMag = mag; return; }
    lastMag = mag; lock = false;
    if (mag >= 1) go(e.deltaY > 0 ? 1 : -1);
  }, { passive: false, capture: true });

  addEventListener('keydown', function (e) {
    if (e.ctrlKey || e.metaKey || e.altKey || busy || !mq.matches) return;
    var t = e.target, tag = t && t.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || (t && t.isContentEditable)) return;
    var k = e.key, dir = k === 'PageDown' || k === 'ArrowDown' || (k === ' ' && !e.shiftKey) ? 1
            : k === 'PageUp' || k === 'ArrowUp' || (k === ' ' && e.shiftKey) ? -1 : 0;
    if (!dir || (k === ' ' && tag === 'BUTTON') || (k === ' ' && tag === 'A')) return;
    e.preventDefault(); go(dir);
  });

  var rt;
  function rebuild() { clearTimeout(rt); rt = setTimeout(build, 120); }
  addEventListener('resize', rebuild);
  addEventListener('load', rebuild);
  document.addEventListener('load', function (e) { if (e.target.tagName === 'IMG') rebuild(); }, true);   // lazy pictures
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(rebuild);
  build();
  window.__pager = { units: function () { return targets(); }, build: build };
})();
