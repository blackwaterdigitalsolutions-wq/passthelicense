/* NCLEX legal notices (#1571).
   1. The one-time acknowledgement: until the reader chooses "I understand" on this device, every NCLEX practice
      tool on the page ([data-ngn], [data-ngn-case], [data-ngn-sim]) stays hidden behind the approved disclaimer.
      build.py renders the panel (#ngn-ack) with the approved text, so the wording lives in one place.
   2. The line under every rationale: "Practice content, not clinical advice. Report an error.", where Report an
      error opens a short form that sends a question report to /api/feedback (with an email link as a fallback).
   Loads before ngn-render.js and ngn-case.js; the renderer calls PTL_NGN_LEGAL.footer(item) after the rationale. */
(function (root) {
  'use strict';
  var KEY = 'ptl-nclex-ack';
  var TOOLS = '[data-ngn],[data-ngn-case],[data-ngn-sim]';
  var CONTACT = 'hello@passthelicense.com';
  var seq = 0;

  function acked() { try { return root.localStorage.getItem(KEY) === '1'; } catch (e) { return false; } }
  function remember() { try { root.localStorage.setItem(KEY, '1'); } catch (e) { /* private mode: ask again next visit */ } }

  function el(tag, props, text) {
    var n = document.createElement(tag);
    for (var k in props || {}) {
      if (k === 'className' || k === 'id' || k === 'type' || k === 'href' || k === 'hidden') n[k] = props[k];
      else n.setAttribute(k, props[k]);
    }
    if (text != null) n.textContent = text;
    return n;
  }
  function add(p) { for (var i = 1; i < arguments.length; i++) if (arguments[i]) p.appendChild(arguments[i]); return p; }

  function mailHref(id, note) {
    return 'mailto:' + CONTACT + '?subject=' + encodeURIComponent('NCLEX item ' + id) +
      '&body=' + encodeURIComponent('Item ID: ' + id + '\nPage: ' + location.pathname + '\nReport: ' + (note || ''));
  }

  /* The note under an item's rationale, with its Report an error form. */
  function footer(item) {
    var id = String(item && item.item_id || ''), n = ++seq;
    var box = el('div', {className: 'ngn-legal'});
    var open = el('button', {type: 'button', className: 'linkish ngn-report-open', 'aria-expanded': 'false',
                             'aria-controls': 'ngn-report-' + n}, 'Report an error');
    add(box, add(el('p', {className: 'ngn-legal-line'}, 'Practice content, not clinical advice. '), open, document.createTextNode('.')));
    var form = el('div', {className: 'ngn-report', id: 'ngn-report-' + n, hidden: true});
    var label = el('label', {'for': 'ngn-report-note-' + n}, 'What is wrong with item ' + id + '? Name the fact and, if you can, the source that says otherwise.');
    var note = el('textarea', {id: 'ngn-report-note-' + n, className: 'ngn-report-note', rows: '3', maxlength: '900'});
    var send = el('button', {type: 'button', className: 'btn ngn-report-send'}, 'Send report');
    var mail = el('a', {className: 'ngn-report-mail', href: mailHref(id, '')}, 'email this report');
    var status = el('p', {className: 'ngn-report-status', role: 'status'});
    add(form, label, note, add(el('div', {className: 'ngn-actions'}), send),
        add(el('p', {className: 'fine'}, 'You can also '), mail, document.createTextNode('.')), status);
    add(box, form);

    open.addEventListener('click', function () {
      var show = form.hidden;
      form.hidden = !show;
      open.setAttribute('aria-expanded', show ? 'true' : 'false');
      if (show) note.focus();
    });
    note.addEventListener('input', function () { mail.href = mailHref(id, note.value.trim()); });
    send.addEventListener('click', function () {
      var value = note.value.trim(), endpoint = root.PTL_FEEDBACK_ENDPOINT;
      if (!value) { status.textContent = 'Describe the problem before sending.'; note.focus(); return; }
      if (!endpoint || typeof fetch !== 'function') {
        status.textContent = 'Reporting is unavailable right now. Use the email link above.';
        return;
      }
      send.disabled = true;
      status.textContent = 'Sending report...';
      fetch(endpoint, {method: 'POST', headers: {'Content-Type': 'application/json'},
                       body: JSON.stringify({rating: 'question report', question_id: id, note: value, page: location.pathname})})
        .then(function (r) {
          if (!r.ok) throw new Error(r.status === 429 ? 'slow' : 'failed');
          status.textContent = 'Report received for item ' + id + '. Thank you. Corrections are listed in the NCLEX correction log.';
          note.value = '';
          mail.href = mailHref(id, '');
        })
        .catch(function (e) {
          status.textContent = e && e.message === 'slow' ? 'Too many reports. Wait a bit and try again, or use the email link above.'
            : 'The report was not delivered. Check your connection and try again, or use the email link above.';
        })
        .then(function () { send.disabled = false; });
    });
    return box;
  }

  /* The one-time acknowledgement before the first practice tool on the page. */
  function gate() {
    var panel = document.getElementById('ngn-ack');
    var tools = document.querySelectorAll(TOOLS);
    if (!panel || !tools.length) return;
    if (acked()) { panel.hidden = true; return; }
    var i;
    for (i = 0; i < tools.length; i++) tools[i].hidden = true;
    panel.hidden = false;
    var btn = panel.querySelector('.ngn-ack-ok');
    btn.addEventListener('click', function () {
      remember();
      panel.hidden = true;
      for (var j = 0; j < tools.length; j++) tools[j].hidden = false;
      var first = tools[0].querySelector('h2,h3,[tabindex]') || tools[0];
      if (!first.hasAttribute('tabindex')) first.setAttribute('tabindex', '-1');
      first.focus();
    });
  }

  var api = {footer: footer, acked: acked, KEY: KEY};
  if (typeof module === 'object' && module && module.exports) { module.exports = api; return; }
  root.PTL_NGN_LEGAL = api;
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', gate); else gate();
}(typeof window !== 'undefined' ? window : this));
