/* The cache name is the build id, so a new deploy can never be served out of
   the previous build's cache. Navigations are network-first: online you always
   get what the server has, offline you get the shell. */
var BUILD = '20261225202651';
var CACHE = 'idx-' + BUILD;
var CORE = ['https://akramcrypto.github.io/design-index/', 'https://akramcrypto.github.io/design-index/style.css', 'https://akramcrypto.github.io/design-index/app.js', 'https://akramcrypto.github.io/design-index/fav.js',
            'https://akramcrypto.github.io/design-index/theme.js', 'https://akramcrypto.github.io/design-index/favicon.svg', 'https://akramcrypto.github.io/design-index/icon-192.png',
            'https://akramcrypto.github.io/design-index/icon-512.png', 'https://akramcrypto.github.io/design-index/manifest.webmanifest'];

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) {
    return Promise.all(CORE.map(function (u) {
      return c.add(new Request(u, {cache: 'reload'})).catch(function () {});
    }));
  }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.map(function (k) {
      return k === CACHE ? null : caches.delete(k);
    }));
  }).then(function () { return self.clients.claim(); }));
});

self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  /* the build stamp and the data pointer must never come from a cache */
  if (/version\.json|data-current\.txt/.test(url.pathname)) return;
  if (req.mode === 'navigate') {
    e.respondWith(fetch(req).then(function (res) {
      var copy = res.clone();
      caches.open(CACHE).then(function (c) { c.put(req, copy); });
      return res;
    }).catch(function () {
      return caches.match(req).then(function (hit) {
        return hit || caches.match('https://akramcrypto.github.io/design-index/');
      });
    }));
    return;
  }
  e.respondWith(caches.match(req).then(function (hit) {
    var net = fetch(req).then(function (res) {
      if (res && res.ok) {
        var copy = res.clone();
        caches.open(CACHE).then(function (c) { c.put(req, copy); });
      }
      return res;
    }).catch(function () { return hit; });
    return hit || net;
  }));
});
