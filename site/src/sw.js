/* Pass the License service worker (issue #803). Network first, so a visit online always gets the newest page;
   what was loaded is kept so pages, practice questions and flashcards open again offline.
   Plain ES5. The build copies this to /sw.js and fills in the version. */
var SHELL = 'ptl-shell-__VERSION__';
var RUNTIME = 'ptl-runtime';
var OFFLINE = '/offline.html';
var MAX_ENTRIES = 400;

self.addEventListener('install', function (ev) {
  ev.waitUntil(fetch(new Request(OFFLINE, {cache: 'reload'})).then(function (res) {
    if (!res.ok) throw new Error('offline page');
    return plain(res).then(function (copy) {
      return caches.open(SHELL).then(function (c) { return c.put(OFFLINE, copy); });
    });
  }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (ev) {
  ev.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k.indexOf('ptl-shell-') === 0 && k !== SHELL; })
      .map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

function skip(u) {
  return u.pathname.indexOf('/api/') === 0 || u.pathname === '/sw.js' || u.pathname === '/ads.txt' ||
    u.pathname === '/robots.txt' || u.pathname === '/sitemap.xml' || u.pathname === OFFLINE;
}

/* A response that came through a redirect cannot be used to answer a page load, so keep a plain copy. */
function plain(res) {
  if (!res.redirected) return Promise.resolve(res);
  return res.blob().then(function (b) {
    return new Response(b, {status: res.status, statusText: res.statusText, headers: res.headers});
  });
}

function trim(cache) {
  return cache.keys().then(function (keys) {
    if (keys.length <= MAX_ENTRIES) return null;
    return Promise.all(keys.slice(0, keys.length - MAX_ENTRIES).map(function (k) { return cache.delete(k); }));
  });
}

function store(req, res) {
  if (!res || res.status !== 200 || res.type !== 'basic') return Promise.resolve();
  return plain(res.clone()).then(function (copy) {
    return caches.open(RUNTIME).then(function (c) {
      return c.put(req.url, copy).then(function () { return trim(c); });
    });
  }).catch(function () {});
}

self.addEventListener('fetch', function (ev) {
  var req = ev.request;
  if (req.method !== 'GET' || req.headers.has('range')) return;
  var u = new URL(req.url);
  if (u.origin !== self.location.origin || skip(u)) return;
  var nav = req.mode === 'navigate';
  ev.respondWith(fetch(req).then(function (res) {
    ev.waitUntil(store(req, res));
    return res;
  }).catch(function () {
    return caches.open(RUNTIME).then(function (c) { return c.match(req.url, {ignoreSearch: nav}); }).then(function (hit) {
      if (hit) return hit;
      if (nav) return caches.match(OFFLINE);
      return Response.error();
    });
  }));
});

/* The page sends what it already loaded, so the first visit is kept too. */
self.addEventListener('message', function (ev) {
  var d = ev.data;
  if (!d || d.type !== 'warm' || !d.urls) return;
  ev.waitUntil(Promise.all(d.urls.slice(0, 80).map(function (url) {
    var u;
    try { u = new URL(url); } catch (e) { return null; }
    if (u.origin !== self.location.origin || skip(u)) return null;
    var req = new Request(u.href);
    return caches.open(RUNTIME).then(function (c) {
      return c.match(u.href).then(function (hit) {
        if (hit) return null;
        return fetch(req).then(function (res) { return store(req, res); });
      });
    }).catch(function () {});
  })));
});
