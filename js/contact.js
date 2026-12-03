// Contact helpers: copy e-mail with an icon-only button; briefly shows a check mark and announces "הועתק".
(function () {
  document.querySelectorAll('[data-copy]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var text = btn.getAttribute('data-copy');
      var tip = btn.querySelector('.copy-tip');
      var done = function () {
        btn.classList.add('copied'); if (tip) tip.textContent = btn.getAttribute('data-done') || 'הועתק';
        setTimeout(function () { btn.classList.remove('copied'); if (tip) tip.textContent = ''; }, 1600);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, function () {});
      else { var t = document.createElement('textarea'); t.value = text; document.body.appendChild(t); t.select(); try { document.execCommand('copy'); done(); } catch (e) {} t.remove(); }
    });
  });
})();
