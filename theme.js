(function () {
  /* dark only. The theme is fixed before first paint and no stored value or
     query parameter can change it; a stale idx-theme is cleared. */
  try {
    var d = document.documentElement;
    d.setAttribute('data-theme', 'dark');
    try { localStorage.removeItem('idx-theme'); } catch (e) {}
    var l = localStorage.getItem('idx-lang');
    if (l === 'ar' || l === 'en') {
      d.setAttribute('lang', l);
      d.setAttribute('dir', l === 'ar' ? 'rtl' : 'ltr');
    }
  } catch (e) {}
})();
