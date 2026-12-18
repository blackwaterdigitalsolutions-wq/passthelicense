/* Pass the License: share your score (issue #1747, master #1745). Plain ES5, no network calls of its own.
   After a practice test the results screen shows a row of share buttons next to "Copy my score":
   the device share sheet (navigator.share) where the browser has one, Post on X, Share on Facebook, Copy link.
   Privacy: the score stays on this device. The shared link is the exam's practice page with no query string
   (exam only, no personal data); the score appears only in the share text the visitor chooses to post.
   Wording follows #297: the text says what was measured, never readiness, pass or fail.
   The link builders at the top are pure so scripts/test_share.cjs can run them in Node. */
(function (root) {
  'use strict';

  // The exam's practice page: the canonical URL when the page has one, else this page without query or hash.
  function pageUrl(doc, loc) {
    var c = doc && doc.querySelector && doc.querySelector('link[rel="canonical"]');
    var href = c && c.getAttribute('href');
    if (href && /^https:\/\//.test(href)) return href.split('#')[0].split('?')[0];
    return loc ? loc.origin + loc.pathname : '';
  }

  function links(text, url) {
    var t = encodeURIComponent(text || ''), u = encodeURIComponent(url || '');
    return {
      x: 'https://twitter.com/intent/tweet?text=' + t + '&url=' + u,
      facebook: 'https://www.facebook.com/sharer/sharer.php?u=' + u
    };
  }

  function track(exam, channel) {
    try { if (typeof root.gtag === 'function') root.gtag('event', 'share_score', {exam_id: exam || '', share_channel: channel}); } catch (e) {}
  }

  /* Fill host (an empty element) with the share buttons. o: {text, url, exam}.
     The text has no URL in it; each channel adds the link itself. */
  function render(host, o) {
    if (!host) return;
    var doc = host.ownerDocument, nav = root.navigator || {};
    host.textContent = '';
    host.setAttribute('role', 'group');
    host.setAttribute('aria-label', 'Share your score');
    var status = doc.createElement('p');
    status.className = 'fine share-status';
    status.setAttribute('role', 'status');
    var l = links(o.text, o.url);

    function button(label, channel, fn) {
      var b = doc.createElement('button');
      b.type = 'button'; b.className = 'linkbtn'; b.setAttribute('data-share', channel); b.textContent = label;
      b.addEventListener('click', function () { track(o.exam, channel); fn(); });
      host.appendChild(b);
    }
    function anchor(label, channel, href) {
      var a = doc.createElement('a');
      a.className = 'share-link'; a.href = href; a.target = '_blank'; a.rel = 'noopener';
      a.setAttribute('data-share', channel); a.textContent = label;
      a.addEventListener('click', function () { track(o.exam, channel); });
      host.appendChild(a);
    }

    if (typeof nav.share === 'function') {
      button('Share', 'native', function () {
        try { nav.share({title: 'Pass the License', text: o.text, url: o.url}).catch(function () {}); } catch (e) {}
      });
    }
    anchor('Post on X', 'x', l.x);
    anchor('Share on Facebook', 'facebook', l.facebook);
    button('Copy link', 'link', function () {
      function done() { status.textContent = 'Link copied: ' + o.url; }
      function fail() { status.textContent = 'Copying was blocked. The link is ' + o.url; }
      try {
        if (nav.clipboard && nav.clipboard.writeText) nav.clipboard.writeText(o.url).then(done, fail);
        else fail();
      } catch (e) { fail(); }
    });
    host.appendChild(status);
  }

  var api = {links: links, pageUrl: pageUrl, render: render};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.PTL_SHARE = api;
})(typeof window !== 'undefined' ? window : this);
