(function () {
  try {
    var d = document.documentElement;
    var t = localStorage.getItem('idx-theme');
    var l = localStorage.getItem('idx-lang');
    if (t === 'light' || t === 'dark') d.setAttribute('data-theme', t);
    if (l === 'ar' || l === 'en') {
      d.setAttribute('lang', l);
      d.setAttribute('dir', l === 'ar' ? 'rtl' : 'ltr');
    }
  } catch (e) {}
})();
