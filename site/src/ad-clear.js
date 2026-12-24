// Issue #1488: keep page content clear of AdSense anchor ads.
// Auto ads keep the anchor and vignette formats (#1437). On phones a top anchor sat over the sticky header
// and the question card, and a bottom one covers whatever sits at the bottom of the screen.
// This measures any fixed AdSense unit (or other Auto ads element, #1551) pinned to an edge of the screen and sets two CSS variables:
//   --ad-top     height covered at the top (the sticky header moves below it)
//   --ad-bottom  height covered at the bottom (the page gets that much room at its end)
// It never adds, moves, hides or resizes an ad. Full-screen vignettes are ignored; they close themselves.
(function () {
  var root = document.documentElement, raf = 0, last = '';
  var OWN = ':not(header):not(main):not(footer):not(script):not(style):not(link):not(noscript):not(dialog):not([aria-modal="true"]):not(.skip)';
  var OUT = ':not(head):not(body)';
  function measure() {
    raf = 0;
    var t = 0, b = 0, vh = window.innerHeight || 0;
    // #1551: a shopping anchor (and other Auto ads formats) can arrive as a fixed element Google appends to the
    // body, not an ins.adsbygoogle, so the page's own regions and dialogs aside, anything pinned to an edge at
    // the body's top level (or one level in) counts too. The site has no fixed elements of its own there.
    // #1787: the Ad intents strip is attached to <html> itself, beside <body>, so look there as well.
    var els = document.querySelectorAll('ins.adsbygoogle, body > ' + OWN + ', body > ' + OWN + ' > *, ' +
                                        'html > ' + OUT + ', html > ' + OUT + ' > *');
    var bar = document.querySelector('.qnav'), nav = bar && bar.getBoundingClientRect();
    for (var i = 0; i < els.length; i++) {
      var e = els[i];
      if (e.getAttribute('data-anchor-status') === 'dismissed') continue;
      var s = window.getComputedStyle(e);
      if (s.position !== 'fixed' || s.display === 'none' || s.visibility === 'hidden' || +s.opacity === 0) continue;
      var r = e.getBoundingClientRect();
      if (r.height < 1 || r.width < 1 || r.height > vh * 0.6) continue;
      // Anchors span the screen. A narrower element counts only when it floats low in the same columns as the
      // test's Back/Next bar, where it would cover a button (#1787: the strip is narrow on desktop).
      if (e.tagName !== 'INS' && r.width < (window.innerWidth || 0) / 2 &&
          !(nav && nav.width > 0 && r.top >= vh / 2 && r.left < nav.right && r.right > nav.left)) continue;
      if (r.top < vh / 2) t = Math.max(t, Math.round(Math.min(r.bottom, vh)));
      else b = Math.max(b, Math.round(vh - Math.max(r.top, 0)));
    }
    var key = t + ',' + b;
    if (key === last) return;
    last = key;
    root.style.setProperty('--ad-top', t + 'px');
    root.style.setProperty('--ad-bottom', b + 'px');
    root.classList.toggle('ad-anchor-bottom', b > 0);   // #1508: the test's Back/Next bar sticks above it
    try { document.dispatchEvent(new CustomEvent('ptl-ad-clearance', { detail: { top: t, bottom: b } })); } catch (err) {}
  }
  function queue() { if (!raf) raf = window.requestAnimationFrame(measure); }
  if (window.MutationObserver) {
    // The whole document, not just the body (#1787). Our own changes to <html> queue one more measure, which stops there.
    new MutationObserver(queue).observe(root, {
      childList: true, subtree: true, attributes: true,
      attributeFilter: ['style', 'class', 'data-anchor-status', 'data-anchor-shown']
    });
  }
  window.addEventListener('resize', queue);
  // An ad that slides into place is measured again once it stops moving.
  document.addEventListener('transitionend', queue);
  document.addEventListener('animationend', queue);
  // Printing: hide every Google ad unit and Ad intents pill, including ones whose inline style uses !important (which beats the
  // print stylesheet), then put them back exactly as they were.
  var hidden = [];
  window.addEventListener('beforeprint', function () {
    if (hidden.length) return;   // already hidden (some browsers fire beforeprint twice)
    // #1550: Ad intents pills are links inside page text, marked with the google-anno classes, and its "Discover
    // more" boxes are <ins> elements without the adsbygoogle class. The site's own pages use no <ins>.
    var els = document.querySelectorAll('ins, .google-auto-placed, iframe[id^="aswift_"], iframe[id^="google_ads_iframe"], ' +
                                        '.google-anno, [class*="google-anno"]:not(.google-anno-skip), [id^="google-anno"]');
    for (var i = 0; i < els.length; i++) {
      var e = els[i];
      hidden.push([e, e.style.getPropertyValue('display'), e.style.getPropertyPriority('display')]);
      e.style.setProperty('display', 'none', 'important');
    }
  });
  window.addEventListener('afterprint', function () {
    for (var i = 0; i < hidden.length; i++) {
      var h = hidden[i];
      if (h[1]) h[0].style.setProperty('display', h[1], h[2]); else h[0].style.removeProperty('display');
    }
    hidden = [];
  });
  queue();
  // #1795: no ad script (blocked, offline or a preview build), so give back the space held for the top slot.
  function noAds() { root.classList.toggle('no-ads', !(window.adsbygoogle && window.adsbygoogle.loaded)); }
  if (document.readyState === 'complete') noAds(); else window.addEventListener('load', noAds);
})();
