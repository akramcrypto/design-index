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

  try {
    var q = new URLSearchParams(location.search);
    var qt = q.get('theme'), ql = q.get('lang');
    if (qt === 'light' || qt === 'dark') d.setAttribute('data-theme', qt);
    if (ql === 'ar' || ql === 'en') {
      d.setAttribute('lang', ql);
      d.setAttribute('dir', ql === 'ar' ? 'rtl' : 'ltr');
    }
  } catch (e) {}
})();
