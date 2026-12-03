// "Download portfolio PDF": phones get the phone-layout PDF, larger screens the desktop one
// (same breakpoint the site uses to switch layouts).
(function () {
  var phone = window.matchMedia('(max-width: 899px)').matches;
  document.querySelectorAll('a.pdf-dl').forEach(function (a) {
    a.href = phone ? a.dataset.phone : a.dataset.desktop;
    var en = document.documentElement.lang === 'en';
    a.setAttribute('download', en ? (phone ? 'Moshe Bariach – Portfolio (phone).pdf' : 'Moshe Bariach – Portfolio (desktop).pdf')
                                  : (phone ? 'תיק עבודות – משה בריח (טלפון).pdf' : 'תיק עבודות – משה בריח (מחשב).pdf'));
    var size = a.querySelector('.pdf-size');
    if (size) size.textContent = phone ? a.dataset.phoneSize : a.dataset.desktopSize;
  });
})();
