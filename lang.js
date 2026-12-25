/* The language switch, for pages that do not load app.js.

   The index pages carry the whole app, which owns the switch. The compare page,
   the new page and any other small page still show the same AR button in the
   header, so without this it would be a control that does nothing. This does the
   one thing that button promises: flip the document between English and Arabic,
   remember the choice, and relabel itself. */

(function () {
  var KEY = 'idx-lang';
  var btn = document.getElementById('lang');
  if (!btn) return;

  function current() {
    var l = document.documentElement.getAttribute('lang');
    return l === 'ar' ? 'ar' : 'en';
  }

  function apply(lang) {
    var d = document.documentElement;
    d.setAttribute('lang', lang);
    d.setAttribute('dir', lang === 'ar' ? 'rtl' : 'ltr');
    btn.textContent = lang === 'ar' ? 'EN' : 'AR';
    btn.setAttribute('aria-label', lang === 'ar' ? 'Switch to English' : 'التبديل إلى العربية');
    try { localStorage.setItem(KEY, lang); } catch (e) {}
    // pages that render their own text listen for this
    document.dispatchEvent(new CustomEvent('idx-lang', { detail: { lang: lang } }));
  }

  btn.textContent = current() === 'ar' ? 'EN' : 'AR';
  btn.addEventListener('click', function () {
    apply(current() === 'ar' ? 'en' : 'ar');
  });
})();
