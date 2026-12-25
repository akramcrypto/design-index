/* Install the app shell, and never let a stale worker outlive a build.

   The worker's cache name is the build id (see sw.js), so a new deploy installs
   into a new cache and the old one is deleted on activate. Navigations are
   network-first, so a returning visitor always sees the build the server has,
   and only falls back to the cache when the network is gone. */
(function () {
  if (!('serviceWorker' in navigator)) return;
  var el = document.currentScript || document.querySelector('script[src*="pwa.js"]');
  var base = el ? el.getAttribute('src').replace(/pwa\.js(\?.*)?$/, '') : './';
  if (base === '') base = './';
  window.addEventListener('load', function () {
    navigator.serviceWorker.register(base + 'sw.js', { scope: base }).then(function (reg) {
      /* ask for a fresh copy on every visit; the browser would otherwise wait
         up to a day before checking */
      try { reg.update(); } catch (e) {}
    }).catch(function () {});
    var reloaded = false;
    navigator.serviceWorker.addEventListener('controllerchange', function () {
      if (reloaded) return;
      reloaded = true;
      location.reload();
    });
  });
})();
