// Computer with a mouse or trackpad only (the phone keeps its own free scrolling).
// The page moves one part at a time: each turn of the wheel, or each swipe on a trackpad, glides to the start of the
// next part, so nobody has to aim the wheel to see a whole part. Parts taller than the screen are first narrowed until
// they fit; a part that still cannot fit is shown in screen-sized steps before the page moves on.
// Each part keeps a margin above the bottom edge of the screen. Ctrl + wheel (zoom, and the 3D chair) and text fields are left alone.
(function () {
  var mq = matchMedia('(min-width: 901px) and (hover: hover) and (pointer: fine)');
  if (!mq.matches || matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  document.documentElement.classList.add('pg');
  var SPACED = !!document.querySelector('.deck');   // project pages: each part alone on the screen, centred
  var ROOTS = '.intro, .projects, .about, .contact-sec, .fw > .fw-sec, .fw > .m3d-sec, .desk > section',
      MIN_W = 0.6,           // a part may be narrowed to this share of its width to fit the screen
      units = [], busy = false, lock = false, lastT = 0, lastMag = 0, goal = 0, vel = 0, gdir = 0, lastAccept = 0;

  function head() { var t = document.querySelector('header.top'); return t ? t.offsetHeight : 0; }
  function avail() { return innerHeight - head(); }
  function shown(el) { return el.offsetParent !== null && el.offsetHeight > 30 && getComputedStyle(el).position !== 'absolute'; }
  function box(el) { var r = el.getBoundingClientRect(); return { t: r.top + scrollY, b: r.bottom + scrollY, h: r.height }; }
  function kids(el) {   // every visible child, short headings included
    return [].filter.call(el.children, function (c) { return c.offsetHeight > 0 && getComputedStyle(c).position !== 'absolute'; });
  }

  // Narrow an element (keeping it centred) until its height fits the budget; undo and report false when it cannot.
  function fit(el, budget, minW) {
    if (el.offsetHeight <= budget) return true;
    var W = el.getBoundingClientRect().width;
    el.style.marginLeft = el.style.marginRight = 'auto';
    // narrowing shrinks pictures but makes text taller, so try widths from wide to narrow and keep the first that fits
    for (var f = 0.96; f >= (minW || MIN_W) - 0.001; f -= 0.03) {
      el.style.maxWidth = Math.floor(W * f) + 'px';
      if (el.offsetHeight <= budget) { el.classList.add('pg-fit'); return true; }
    }
    el.style.maxWidth = el.style.marginLeft = el.style.marginRight = '';
    return false;
  }

  // Split a part that is too tall into runs of its children that each fit the screen.
  function split(el, budget, out, topEl) {   // topEl: where the first run starts (the part's own top), if it is first
    var list = kids(el), group = null;
    if (list.length === 1 && list[0].offsetHeight > budget) return split(list[0], budget, out, topEl);
    if (list.length < 2) { out.push({ a: el, z: el, pad: topEl ? 0 : 24, top: topEl }); return; }
    list.forEach(function (c, n) {
      // a short heading or text keeps company with what follows it: narrow that to fit beside it if needed
      if (group && group.a === group.z && group.a.offsetHeight < budget * 0.4) {
        var gt = Math.min(box(group.top || group.a).t, box(c).t), rest = budget - (box(c).t - gt);
        if (box(c).b - gt > budget && rest > budget * 0.4) fit(c, rest, 0.4);
      }
      if (c.offsetHeight > budget && !fit(c, budget)) {
        // a lone short heading before it opens its first run instead of standing on a screen of its own
        var lead = n === 0 ? topEl : null;
        if (group && group.a === group.z && group.a.offsetHeight < budget * 0.35) lead = group.top || group.a;
        else if (group) out.push(group);
        group = null;
        if (kids(c).length > 1) split(c, budget, out, lead);
        else out.push({ a: c, z: c, pad: lead ? 0 : 24, top: lead });
        return;
      }
      if (group) {
        var t = Math.min(box(group.top || group.a).t, box(c).t), b = Math.max(box(group.z).b, box(c).b);
        if (b - t <= budget) { group.z = c; return; }
        // a short heading at the end of a run belongs with what comes after it
        var p = list[n - 1];
        if (group.z === p && group.a !== p && p.offsetHeight < budget * 0.2 && box(c).b - box(p).t <= budget) {
          group.z = list[n - 2]; out.push(group);
          group = { a: p, z: c, pad: 24 }; return;
        }
        out.push(group);
      }
      group = { a: c, z: c, pad: n === 0 && topEl ? 0 : 24, top: n === 0 ? topEl : null };
    });
    if (group) out.push(group);
  }

  function build() {
    document.querySelectorAll('.pg-fit').forEach(function (el) {
      el.style.maxWidth = el.style.marginLeft = el.style.marginRight = ''; el.classList.remove('pg-fit');
    });
    document.querySelectorAll('.pg-gap').forEach(function (el) { el.style.marginBottom = ''; el.classList.remove('pg-gap'); });
    units = [];
    var A = avail() - 64, roots = [].filter.call(document.querySelectorAll(ROOTS), shown);
    roots.forEach(function (el, n) {
      var lead = n === 0 ? box(el).t - head() : 0;      // the page title above the first part
      if (n === 0 && lead > 0 && fit(el, A - lead)) { units.push({ a: el, z: el, pad: 0, zero: true }); return; }
      if (fit(el, A)) units.push({ a: el, z: el, pad: 0 });
      else split(el, A, units, el);
    });
    // nothing of the next part may show below the current one: open space after each part beyond the screen's edge
    for (var i = 0; i + 1 < units.length; i++) {
      if (!SPACED) break;
      units[i].row = inRow(units[i].z);
      if (units[i].row || inRow(units[i + 1].a)) continue;   // rows of cards keep their grid as it is
      for (var k = 0; k < 3; k++) {
        var T = targets(), end = Math.max(T[i].t, T[i].b - innerHeight + 24) + innerHeight,
            next = box(units[i + 1].top || units[i + 1].a).t,
            // ...and nothing of the current part may show above the next one
            need = Math.ceil(Math.max(end - next + 8, T[i].b - (T[i + 1].t + head()) + 8));
        if (need <= 0) break;
        var z = units[i].z;
        z.style.marginBottom = (parseFloat(getComputedStyle(z).marginBottom) || 0) + need + 'px';
        z.classList.add('pg-gap');
      }
    }
    // at the very end of the page (the links to other projects), the last part may not show cut off above them
    var L = units[units.length - 1];
    for (var q = 0; SPACED && L && !inRow(L.z) && q < 3; q++) {   // margins can merge with the next one's: check again
      var TL = targets().pop(), max = document.documentElement.scrollHeight - innerHeight,
          bot = [].reduce.call(L.z.querySelectorAll('*'), function (m, e) {   // what is drawn, even past the part's own box
            var r = e.getBoundingClientRect(); return r.width && r.height ? Math.max(m, r.bottom + scrollY) : m;
          }, TL.b),
          peek = Math.ceil(bot - (max + head()) + 8);
      if (!(max > TL.t + 4 && peek > 0)) break;
      var zr = L.z.closest(ROOTS) || L.z;   // the part's own section, so the space is not lost inside it
      zr.style.marginBottom = (parseFloat(getComputedStyle(zr).marginBottom) || 0) + peek + 'px';
      zr.classList.add('pg-gap');
    }
  }

  // an element that shares its row with others (a card in a grid of cards)
  function inRow(el) {
    var t = box(el).t;
    return [].some.call(el.parentElement ? el.parentElement.children : [], function (c) {
      return c !== el && c.offsetHeight > 0 && Math.abs(box(c).t - t) < 4;
    });
  }

  // where each part sits when it is reached: a part shorter than the screen is centred in it
  function targets() {
    var H = head(), A = innerHeight - H;
    return units.map(function (u) {
      var top = box(u.top || u.a).t, b = box(u.z).b;
      if (u.zero) return { t: 0, b: b };
      var room = !SPACED ? 0 : u.row || u.a.parentElement && inRow(u.a) ? 0 : (A - (b - top)) / 2;   // rows of cards stay at the top
      return { t: Math.max(0, Math.round(top - H - Math.max(u.top ? 0 : u.pad, Math.min(room, 160)))), b: b };
    });
  }

  function go(dir, base) {
    var y = base == null ? scrollY : base, H = head(), A = innerHeight - H, max = document.documentElement.scrollHeight - innerHeight,
        T = [], i = 0, to;
    // stops in page order; parts that start at the same place (a picture beside its text) are one stop
    // a part already whole on the first screen needs no stop of its own
    [{ t: 0, b: 0 }].concat(targets().filter(function (s) { return !(s.b <= innerHeight - 8); })).sort(function (p, q) { return p.t - q.t; }).forEach(function (s) {
      var last = T[T.length - 1];
      if (last && s.t - last.t < 60) last.b = Math.max(last.b, s.b); else T.push(s);
    });
    for (var k = 0; k < T.length; k++) if (T[k].t <= y + 4) i = k;
    if (dir > 0) {
      if (T[i].b > y + innerHeight + 80) to = Math.min(y + A * 0.85, T[i].b - innerHeight + 24);   // the rest of a tall part
      else to = i + 1 < T.length ? T[i + 1].t : max;
      if (i + 1 < T.length) to = Math.min(to, T[i + 1].t);
    } else {
      if (y > T[i].t + 4) to = T[i].b < y + H + 8 ? T[i].t   // past the end of the part (the page's last screen): back to it whole
                            : Math.max(T[i].t, y - A * 0.85, i > 0 && T[i].b > y ? T[i].t : -1);
      else to = i > 0 ? Math.max(T[i - 1].t, Math.min(T[i - 1].b - innerHeight + 24, T[i].t - A * 0.85)) : 0;
    }
    // never move against the wheel: fall back to the nearest stop in its direction
    if (dir > 0 && !(to > y + 2)) to = (T.filter(function (s) { return s.t > y + 4; })[0] || { t: max }).t;
    if (dir < 0 && !(to < y - 2)) to = (T.filter(function (s) { return s.t < y - 4; }).pop() || { t: 0 }).t;
    to = Math.max(0, Math.min(max, Math.round(to)));
    if (Math.abs(to - y) > 2) glide(to, dir);
  }

  // a spring follows the goal, so a new turn of the wheel mid-way changes course at once, smoothly
  function glide(to, dir) {
    goal = to; gdir = dir; lastAccept = performance.now();
    if (busy) return;
    busy = lock = true; vel = 0;
    var y = scrollY, prev = performance.now(), W = 13;
    (function step(now) {
      var dt = Math.min(0.032, (now - prev) / 1000); prev = now;
      vel += (W * W * (goal - y) - 2 * W * vel) * dt; y += vel * dt;
      if (Math.abs(goal - y) < 2.5 && Math.abs(vel) < 60) { scrollTo({ top: goal, behavior: 'instant' }); busy = false; lastT = performance.now(); return; }
      scrollTo({ top: y, behavior: 'instant' });
      requestAnimationFrame(step);
    })(prev);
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
    if (busy) {   // a turn during a glide takes effect now: reverse, or go on to the part after the one on its way
      var dir = e.deltaY > 0 ? 1 : -1;
      if (dir !== gdir ? mag >= 4 || gap > 160 : gap > 160 || (mag >= 50 && now - lastAccept > 170)) go(dir, dir === gdir ? goal : null);
      lastMag = mag; return;
    }
    // the tail of the same swipe (trackpad momentum, or a quick spin of the wheel) moves nothing more
    if (lock && gap < 200 && !(mag > 20 && mag > lastMag * 1.8) && !(mag >= 50 && gap > 90)) { lastMag = mag; return; }
    lastMag = mag; lock = false;
    if (mag >= 1) go(e.deltaY > 0 ? 1 : -1);
  }, { passive: false, capture: true });

  addEventListener('keydown', function (e) {
    if (e.ctrlKey || e.metaKey || e.altKey || !mq.matches) return;
    var t = e.target, tag = t && t.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || (t && t.isContentEditable)) return;
    var k = e.key, dir = k === 'PageDown' || k === 'ArrowDown' || (k === ' ' && !e.shiftKey) ? 1
            : k === 'PageUp' || k === 'ArrowUp' || (k === ' ' && e.shiftKey) ? -1 : 0;
    if (!dir || (k === ' ' && tag === 'BUTTON') || (k === ' ' && tag === 'A')) return;
    e.preventDefault(); go(dir, busy && dir === gdir ? goal : null);
  });

  var rt;
  // pictures that load later change the page; the part on screen stays exactly where it was
  function settle() {
    if (busy) { rt = setTimeout(settle, 150); return; }
    var y = scrollY, k = -1, T = targets();
    for (var i = 0; i < T.length; i++) if (Math.abs(T[i].t - y) < 3) k = i;
    build();
    if (k >= 0) { var n = targets()[k]; if (n && Math.abs(n.t - scrollY) > 1) scrollTo({ top: n.t, behavior: 'instant' }); }
  }
  function rebuild() { clearTimeout(rt); rt = setTimeout(settle, 120); }
  addEventListener('resize', rebuild);
  addEventListener('load', rebuild);
  document.addEventListener('load', function (e) { if (e.target.tagName === 'IMG') rebuild(); }, true);   // lazy pictures
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(rebuild);
  build();
  window.__pager = { units: function () { return targets(); }, raw: function () { return units; }, build: build };
})();
