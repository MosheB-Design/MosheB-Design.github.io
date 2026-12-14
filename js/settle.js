// Computer with a mouse or trackpad only: when the wheel stops and a section (or a row of project cards) starts just
// below or just above the header, the page eases the last few pixels so that section sits neatly at the top.
// Nothing happens while the wheel turns, far from a section start, over a 3D model that uses the wheel, or at the page's end.
(function () {
  if (!matchMedia('(min-width: 901px) and (hover: hover) and (pointer: fine)').matches) return;
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var SEL = '.intro, .projects .card, .about, .contact-sec, .fw-sec, .m3d-sec',
      HEAD = 65,          // the sticky top bar
      AHEAD = 170,        // a section this close below the bar, in the direction of the wheel, is brought up to it
      BEHIND = 90,        // a section start that just slid under the bar is brought back into view
      timer, dir = 0;
  addEventListener('wheel', function (e) {
    if (e.ctrlKey || e.defaultPrevented) return;          // a pinch-zoom, or a 3D model that zooms with the wheel
    if (e.deltaY) dir = e.deltaY > 0 ? 1 : -1;
    clearTimeout(timer); timer = setTimeout(settle, 160);
  }, { passive: true });
  function settle() {
    var max = document.documentElement.scrollHeight - innerHeight;
    if (scrollY < 4 || scrollY > max - 4) return;
    var best = null;
    document.querySelectorAll(SEL).forEach(function (el) {
      if (!el.offsetParent) return;
      var d = el.getBoundingClientRect().top - HEAD;
      var ok = dir > 0 ? (d > 2 && d < AHEAD) || (d < -2 && d > -BEHIND) : (d < -2 && d > -AHEAD) || (d > 2 && d < BEHIND);
      if (ok && (best === null || Math.abs(d) < Math.abs(best))) best = d;
    });
    if (best !== null) scrollBy({ top: best, behavior: 'smooth' });
  }
})();
