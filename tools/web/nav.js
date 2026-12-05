/* Global navigation on phones: the menu button opens the links full screen, as on apple.com.
   The open state lives on <html>, so it survives a page script repainting the page. */
(function () {
  var html = document.documentElement, mq = window.matchMedia ? window.matchMedia('(max-width: 833px)') : null;
  function btn() { return document.querySelector('.gn-menu'); }
  function sync() {
    var b = btn(), open = html.classList.contains('gn-open');
    if (b) b.setAttribute('aria-expanded', open ? 'true' : 'false');
    var nav = document.querySelector('.gn');
    if (nav) {
      for (var sibling of nav.parentElement.children) if (sibling !== nav) sibling.inert = open;
    }
    for (var element of document.querySelectorAll('.skip-content,.language-suggestion')) element.inert = open;
  }
  function set(open, focusBack) {
    html.classList.toggle('gn-open', open);
    sync();
    var b = btn();
    if (open) {
      var first = document.querySelector('.gn-list a');
      if (first) first.focus({ preventScroll: true });
    } else if (focusBack && b) b.focus({ preventScroll: true });
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest ? e.target.closest('.gn-menu, .gn-list a') : null;
    if (!t) return;
    if (t.classList.contains('gn-menu')) set(!html.classList.contains('gn-open'), true);
    else if (html.classList.contains('gn-open')) set(false, false);
  });
  document.addEventListener('keydown', function (e) {
    if (!html.classList.contains('gn-open')) return;
    if (e.key === 'Escape') { set(false, true); return; }
    if (e.key !== 'Tab') return;
    // keep the keyboard inside the open menu
    var nav = document.querySelector('.gn');
    if (!nav) return;
    var items = nav.querySelectorAll('a, button'), first = items[0], last = items[items.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });
  window.addEventListener('pageshow', function () { html.classList.remove('gn-open'); sync(); });
  // Wider than a phone, but the links don't fit on one line (long labels in some languages, a narrow window):
  // fold them into the same menu as on phones instead of letting them wrap.
  var due = false;
  function fit() {
    due = false;
    var bar = document.querySelector('.gn-in');
    if (!bar) return;
    var was = html.classList.contains('gn-fold');
    if (mq && mq.matches) { if (was) html.classList.remove('gn-fold'); return; }
    if (html.classList.contains('gn-open') && was) return;      // measuring would close the open menu
    html.classList.remove('gn-fold');
    var tight = bar.scrollWidth > bar.clientWidth + 1;
    html.classList.toggle('gn-fold', tight);
    if (!tight && html.classList.contains('gn-open')) { html.classList.remove('gn-open'); sync(); }
  }
  function ask() { if (!due) { due = true; (window.requestAnimationFrame || window.setTimeout)(fit); } }
  window.addEventListener('resize', ask);
  document.addEventListener('mb:paint', ask);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(ask);
  fit();
  if (mq) {
    var off = function () { ask(); };             // fit() closes the menu once the links fit in the bar again
    if (mq.addEventListener) mq.addEventListener('change', off); else if (mq.addListener) mq.addListener(off);
  }
  document.addEventListener('mb:paint', sync);
  html.classList.add('mb-nav-ready');
})();

/* Configuration page: once the price at the top has scrolled away, a bar at the bottom keeps the monthly price and the way
   to the summary in view, and steps aside when the summary itself arrives. Elements are looked up each time, because the
   page script redraws them. */
(function () {
  if (!document.querySelector('.bb')) return;
  var html = document.documentElement, due = false;
  function check() {
    due = false;
    var top = document.querySelector('.cfg-price'), end = document.getElementById('summary');
    if (!top || !end) return;
    html.classList.toggle('bb-on', top.getBoundingClientRect().bottom < 0 && end.getBoundingClientRect().top > window.innerHeight - 96);
  }
  function ask() { if (!due) { due = true; (window.requestAnimationFrame || window.setTimeout)(check); } }
  window.addEventListener('scroll', ask, { passive: true });
  window.addEventListener('resize', ask);
  document.addEventListener('mb:paint', ask);
  ask();
})();

/* Product and support pages: blocks below the first screen fade up as they scroll into view.
   Nothing is hidden for visitors who prefer reduced motion, or in browsers without IntersectionObserver. */
(function () {
  var groups = document.querySelectorAll('[data-rv-group]');
  if (!groups.length || !('IntersectionObserver' in window)) return;
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var vh = window.innerHeight, wait = [], i, j, k;
  function add(el) { if (el.getBoundingClientRect().top > vh * 0.92) { el.classList.add('rv-wait'); wait.push(el); } }
  for (i = 0; i < groups.length; i++) {
    var box = groups[i].children.length === 1 ? groups[i].children[0] : groups[i];
    for (j = 0; j < box.children.length; j++) {
      var c = box.children[j], many = c.children.length > 1 && c.children.length <= 8;
      if (many && (c.tagName === 'UL' || c.tagName === 'OL' || c.style.display === 'grid')) {
        for (k = 0; k < c.children.length; k++) add(c.children[k]);
      } else add(c);
    }
  }
  if (!wait.length) return;
  var io = new IntersectionObserver(function (entries) {
    var n = 0;
    entries.forEach(function (e) {
      if (!e.isIntersecting) return;
      var el = e.target;
      io.unobserve(el);
      el.style.transitionDelay = (n++ * 70) + 'ms';      // tiles that arrive together follow one another
      el.classList.add('rv-go');
      el.classList.remove('rv-wait');
      el.addEventListener('transitionend', function done(ev) {
        if (ev.target !== el) return;
        el.removeEventListener('transitionend', done);
        el.classList.remove('rv-go'); el.style.transitionDelay = '';
      });
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.01 });
  for (i = 0; i < wait.length; i++) io.observe(wait[i]);
})();

/* Signed in or not, on every page: the header shows "Sign in" or the account menu. The flag in localStorage lets the
   page draw the right header before anything loads (a tiny inline script in <head> sets html.mb-in); /api/me then
   confirms it, so a session that ended elsewhere turns the header back. The state lives on <html> and the menu is
   filled again after each repaint, because page scripts redraw the header with the rest of the page. */
(function () {
  var html = document.documentElement, me = null, KEY = 'mb_in';
  function flag(on) {
    try { if (on) localStorage.setItem(KEY, '1'); else localStorage.removeItem(KEY); } catch (e) {}
    html.classList.toggle('mb-in', !!on);
    if (!on) html.classList.remove('gn-me-open');
  }
  function paint() {
    var i, n;
    if (me) {
      n = document.querySelectorAll('.gn-me-mail');
      for (i = 0; i < n.length; i++) n[i].textContent = me.email;
      n = document.querySelectorAll('.gn-av');
      for (i = 0; i < n.length; i++) n[i].textContent = (me.email || '?').charAt(0);
    }
    n = document.querySelectorAll('.gn-me-btn');
    for (i = 0; i < n.length; i++) n[i].setAttribute('aria-expanded', html.classList.contains('gn-me-open') ? 'true' : 'false');
  }
  function check() {
    if (typeof fetch !== 'function') return;
    fetch('/api/me', { credentials: 'same-origin', headers: { 'X-MB': '1', 'Accept': 'application/json' } }).then(function (r) {
      if (r.status === 401 || r.status === 403) { me = null; flag(false); return null; }
      return r.ok ? r.json() : null;
    }).then(function (d) { if (d && d.email) { me = d; flag(true); paint(); } }, function () {});
  }
  window.MacyunNav = {
    signedIn: function (u) { if (u && u.email) me = u; flag(true); paint(); },
    signedOut: function () { me = null; flag(false); paint(); }
  };
  var on = false;
  try { on = localStorage.getItem(KEY) === '1'; } catch (e) {}
  if (on) check();
  function open(v) { html.classList.toggle('gn-me-open', v); paint(); }
  document.addEventListener('click', function (e) {
    var t = e.target;
    if (!t.closest) return;
    if (t.closest('.gn-me-btn')) { open(!html.classList.contains('gn-me-open')); return; }
    if (t.closest('.gn-out')) {
      e.preventDefault();
      var home = (document.querySelector('.gn-logo') || {}).href || '/';
      fetch('/api/auth/logout', { method: 'POST', credentials: 'same-origin', headers: { 'X-MB': '1' } })
        .then(function () {}, function () {}).then(function () { flag(false); location.href = home; });
      return;
    }
    if (!t.closest('.gn-me-menu')) open(false);
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && html.classList.contains('gn-me-open')) {
      open(false);
      var b = document.querySelector('.gn-me-btn'); if (b) b.focus({ preventScroll: true });
    }
  });
  window.addEventListener('pageshow', function () { html.classList.remove('gn-me-open'); paint(); });
  document.addEventListener('mb:paint', paint);
})();

/* The support button floats at the bottom right. Where the configurator's bottom bar slides in (html.bb-on), the
   button moves up by the bar's height, measured here because the bar's height changes with the screen width. */
(function () {
  var queued = false;
  function measure() {
    queued = false;
    var bar = document.querySelector('.bb');
    if (bar) document.documentElement.style.setProperty('--cs-bb', bar.offsetHeight + 'px');
  }
  function queue() {
    if (!queued) { queued = true; window.requestAnimationFrame(measure); }
  }
  window.addEventListener('resize', queue);
  window.addEventListener('load', queue);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', queue);
  else queue();
})();
