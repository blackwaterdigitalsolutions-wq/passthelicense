// Guides hub: show guides for one exam family (issue #1064). Buttons in [data-guides-hub] filter the guide rows
// (li[data-track]) and the field sections (#1158: section.gf-sec[data-track], one per field), and swap the rail's exam path to that family. "All" shows every guide and the
// first family's path. The choice is remembered on this device and can be linked with #insurance / #securities.
(function () {
  var bar = document.querySelector('[data-guides-hub]');
  if (!bar) return;
  var KEY = 'ptl-guides-track';
  var buttons = Array.prototype.slice.call(bar.querySelectorAll('button[data-track]'));
  var known = buttons.map(function (b) { return b.getAttribute('data-track'); });
  var paths = Array.prototype.slice.call(document.querySelectorAll('.gf-path[data-track]'));
  var labels = Array.prototype.slice.call(document.querySelectorAll('.gf-path-for[data-track]'));

  function show(track) {
    if (known.indexOf(track) < 0) track = 'all';
    buttons.forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-track') === track)); });
    document.querySelectorAll('.gf-main li[data-track]').forEach(function (li) {
      var t = li.getAttribute('data-track');
      li.hidden = !(track === 'all' || t === track || t === 'general');
    });
    document.querySelectorAll('.gf-main .gf-sec').forEach(function (sec) {
      var t = sec.getAttribute('data-track');
      if (t) { sec.hidden = !(track === 'all' || t === track); return; }
      sec.hidden = !sec.querySelector('li[data-track]:not([hidden])');
    });
    var pathTrack = track === 'all' ? (paths[0] && paths[0].getAttribute('data-track')) : track;
    if (!paths.some(function (p) { return p.getAttribute('data-track') === pathTrack; })) pathTrack = paths[0] && paths[0].getAttribute('data-track');
    paths.forEach(function (p) { p.hidden = p.getAttribute('data-track') !== pathTrack; });
    labels.forEach(function (l) { l.hidden = l.getAttribute('data-track') !== pathTrack; });
    try { localStorage.setItem(KEY, track); } catch (e) {}
  }

  buttons.forEach(function (b) {
    b.addEventListener('click', function () {
      var t = b.getAttribute('data-track');
      show(t);
      if (history.replaceState) history.replaceState(null, '', t === 'all' ? location.pathname : '#' + t);
    });
  });
  window.addEventListener('hashchange', function () {
    var h = (location.hash || '').slice(1);
    if (known.indexOf(h) >= 0) show(h);
  });
  var start = (location.hash || '').slice(1);
  if (known.indexOf(start) < 0) { try { start = localStorage.getItem(KEY) || 'all'; } catch (e) { start = 'all'; } }
  show(start);
})();
