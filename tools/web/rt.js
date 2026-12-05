/* macyun page runtime: expands the page template ({{holes}}, <sc-for>, <sc-if>) from the values a page script returns.
   The same file renders pages at build time (Node) and re-renders them in the browser after a click. */
(function (root) {
  var ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' };
  function esc(v) { return String(v == null ? '' : v).replace(/[&<>"]/g, function (c) { return ESC[c]; }); }
  function get(scope, path) {
    var parts = path.split('.'), v, i;
    for (i = scope.length - 1; i >= 0; i--) { if (scope[i] && parts[0] in scope[i]) { v = scope[i][parts[0]]; break; } }
    for (i = 1; i < parts.length && v != null; i++) v = v[parts[i]];
    return v;
  }
  var TAG = /<sc-for\s+list="\{\{\s*([\w.]+)\s*\}\}"\s+as="(\w+)"[^>]*>|<\/sc-for>|<sc-if\s+value="\{\{\s*([\w.]+)\s*\}\}"[^>]*>|<\/sc-if>/g;
  function parse(tpl) {
    var top = { kids: [] }, stack = [top], last = 0, m;
    TAG.lastIndex = 0;
    while ((m = TAG.exec(tpl))) {
      var cur = stack[stack.length - 1];
      if (m.index > last) cur.kids.push({ text: tpl.slice(last, m.index) });
      last = TAG.lastIndex;
      if (m[0].charAt(1) === '/') { stack.pop(); continue; }
      var node = m[1] ? { list: m[1], as: m[2], kids: [] } : { cond: m[3], kids: [] };
      cur.kids.push(node); stack.push(node);
    }
    if (last < tpl.length) top.kids.push({ text: tpl.slice(last) });
    return top;
  }
  function fill(s, scope, H) {
    s = s.replace(/\son([A-Za-z]+)="\{\{\s*([\w.]+)\s*\}\}"/g, function (m, ev, p) { H.push(get(scope, p)); return ' data-on-' + ev.toLowerCase() + '="' + (H.length - 1) + '"'; });
    s = s.replace(/\s(disabled|checked|hidden)="\{\{\s*([\w.]+)\s*\}\}"/g, function (m, a, p) { return get(scope, p) ? ' ' + a : ''; });
    return s.replace(/\{\{\s*([\w.]+)\s*\}\}/g, function (m, p) { return esc(get(scope, p)); });
  }
  function out(node, scope, H) {
    var s = '', i, j;
    for (i = 0; i < node.kids.length; i++) {
      var k = node.kids[i];
      if (k.text != null) s += fill(k.text, scope, H);
      else if (k.list) {
        var list = get(scope, k.list) || [];
        for (j = 0; j < list.length; j++) { var o = {}; o[k.as] = list[j]; s += out(k, scope.concat([o]), H); }
      } else if (get(scope, k.cond)) s += out(k, scope, H);
    }
    return s;
  }
  function render(tpl, vals, H) { return out(parse(tpl), [vals], H || []); }

  function DCLogic() {}
  DCLogic.prototype.setState = function (patch) {
    this.state = Object.assign({}, this.state, patch);
    if (this.__paint) this.__paint();
  };

  function mount(Comp, props, tpl, el) {
    var c = new Comp(), H = [];
    c.props = props || {};
    c.__paint = function () {
      var keep = {}, i, id, nodes = el.querySelectorAll('input[id],textarea[id]');
      for (i = 0; i < nodes.length; i++) keep[nodes[i].id] = nodes[i].type === 'checkbox' ? nodes[i].checked : nodes[i].value;
      var act = document.activeElement, focus = null;
      if (act && el.contains(act)) focus = act.id ? '#' + act.id : act.hasAttribute('data-on-click') ? '[data-on-click="' + act.getAttribute('data-on-click') + '"]' : null;
      H = [];
      el.innerHTML = render(tpl, c.renderVals(), H);
      for (id in keep) { var n = document.getElementById(id); if (n) { if (n.type === 'checkbox') n.checked = keep[id]; else n.value = keep[id]; } }
      if (focus) { var f = el.querySelector(focus); if (f) f.focus({ preventScroll: true }); }
      if (typeof CustomEvent === 'function') document.dispatchEvent(new CustomEvent('mb:paint'));
    };
    el.addEventListener('click', function (e) {
      var t = e.target.closest ? e.target.closest('[data-on-click]') : null;
      if (!t || !el.contains(t) || t.disabled) return;
      var f = H[+t.getAttribute('data-on-click')];
      if (typeof f === 'function') f(e);
    });
    el.addEventListener('submit', function (e) {   // forms never reload the page; Enter runs the form's handler
      var t = e.target.closest ? e.target.closest('[data-on-submit]') : null;
      e.preventDefault();
      if (!t || !el.contains(t)) return;
      var f = H[+t.getAttribute('data-on-submit')];
      if (typeof f === 'function') f(e);
    });
    c.__paint();
    if (typeof c.didMount === 'function') c.didMount();   // live pages load their data here (never at build time)
    return c;
  }

  // JSON calls to the site's own back end. Resolves to { ok, status, data } and never rejects.
  function call(method, path, body, extra) {
    var headers = { 'X-MB': '1', 'Accept': 'application/json', 'Content-Type': 'application/json' };
    if (extra) for (var k in extra) headers[k] = extra[k];
    return fetch(path, {
      method: method, credentials: 'same-origin', headers: headers,
      body: body == null ? undefined : JSON.stringify(body)
    }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (d) { return { ok: r.ok, status: r.status, data: d || {} }; });
    }, function () { return { ok: false, status: 0, data: { error: 'network' } }; });
  }

  // Prices. A page carries the prices of the last build; the live site replaces them with the ones in force (the back
  // office can change prices without a new build). prices(baked, component) returns what to use now and repaints the
  // component once when the live prices arrive and differ.
  var live = { data: null, wait: null };
  function loadPrices() {
    if (!live.wait) {
      live.wait = typeof fetch !== 'function' ? Promise.resolve(null) : fetch('/api/prices', { credentials: 'same-origin', headers: { 'Accept': 'application/json' } })
        .then(function (r) { return r.ok ? r.json() : null; }).then(function (d) { if (d && d.mac) live.data = d; return live.data; }, function () { return null; });
    }
    return live.wait;
  }
  function same(a, b) { try { return JSON.stringify([a.mac, a.ai, a.terms]) === JSON.stringify([b.mac, b.ai, b.terms]); } catch (e) { return true; } }
  function prices(baked, comp) {
    if (live.data) return live.data;
    if (typeof window !== 'undefined' && comp && comp.props && comp.props.live && !comp.__prices) {
      comp.__prices = true;
      loadPrices().then(function (d) { if (d && !same(d, baked) && comp.__paint) comp.__paint(); });
    }
    return baked;
  }
  function hostPrice(kind, baked, comp) {
    if (live.data && live.data.hosting && live.data.hosting[kind] != null) return live.data.hosting[kind] / 100;
    if (typeof window !== 'undefined' && comp && comp.props && comp.props.live && !comp.__hprices) {
      comp.__hprices = true;
      loadPrices().then(function (d) { if (d && d.hosting && d.hosting[kind] != null && d.hosting[kind] / 100 !== baked && comp.__paint) comp.__paint(); });
    }
    return baked;
  }
  // Static pages ("from $99.90 a month"): <script type="application/json" id="baked-prices"> lists the amounts written
  // into the page and how this language writes money; text showing an amount that has changed is rewritten in place.
  function money(f, cents) {
    var a = Math.abs(cents), w = String(Math.floor(a / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, f.sep);
    return f.money.replace('{n}', a % 100 ? w + f.dec + (a % 100 < 10 ? '0' : '') + (a % 100) : w);
  }
  function liveAmounts(d) {
    var out = {}, i, j;
    for (i = 0; i < d.mac.length; i++) {
      var m = d.mac[i], lo = null;
      for (j = 0; j < m.chips.length; j++) { out['c:' + m.model + '|' + m.chips[j].chip] = m.chips[j].base; lo = lo === null ? m.chips[j].base : Math.min(lo, m.chips[j].base); }
      if (lo !== null) out['m:' + m.model] = lo;
    }
    for (var k in (d.hosting || {})) out['h:' + k] = d.hosting[k];
    return out;
  }
  function refreshStatic() {
    var tag = typeof document !== 'undefined' && document.getElementById('baked-prices');
    if (!tag) return;
    var f;
    try { f = JSON.parse(tag.textContent); } catch (e) { return; }
    loadPrices().then(function (d) {
      if (!d) return;
      var now = liveAmounts(d), swap = {}, clash = {}, k;
      for (k in f.items) {
        if (!(k in now) || now[k] === f.items[k]) continue;
        var from = money(f, f.items[k]), to = money(f, now[k]);
        if (swap[from] !== undefined && swap[from] !== to) clash[from] = 1;
        swap[from] = to;
      }
      for (k in clash) delete swap[k];
      var keys = Object.keys(swap);
      if (!keys.length) return;
      var walk = document.createTreeWalker(document.body, 4), n, list = [];
      while ((n = walk.nextNode())) list.push(n);
      list.forEach(function (t) {
        var p = t.parentNode && t.parentNode.nodeName;
        if (p === 'SCRIPT' || p === 'STYLE') return;
        var v = t.nodeValue, changed = false;
        keys.forEach(function (from) { if (v.indexOf(from) >= 0) { v = v.split(from).join(swap[from]); changed = true; } });
        if (changed) t.nodeValue = v;
      });
    });
  }
  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', refreshStatic); else refreshStatic();
  }

  // Cloudflare Turnstile (when switched on in the back office): captcha() resolves to a one-time token, or '' when the
  // check is off or could not run. The widget lives outside the page template (repaints would remove it) and only
  // shows itself when Cloudflare wants the visitor to click.
  var ts = { cfg: null, wid: null, ready: null, waiters: [] };
  function tsKey() {
    if (!ts.cfg) ts.cfg = call('GET', '/api/config').then(function (r) { return r.ok ? r.data.turnstile || null : null; });
    return ts.cfg;
  }
  function tsLang() {
    var l = (document.documentElement.lang || '').toLowerCase();
    var map = { 'zh-hans': 'zh-cn', 'zh-cn': 'zh-cn', 'zh-hant': 'zh-tw', 'zh-tw': 'zh-tw', 'pt': 'pt-br', 'pt-br': 'pt-br' };
    return map[l] || (/^(en|ja|ko|es|fr|de|ru)$/.test(l) ? l : 'auto');
  }
  function tsBoot(key) {
    if (ts.ready) return ts.ready;
    ts.ready = new Promise(function (resolve) {
      var box = document.createElement('div');
      box.id = 'mb-captcha';
      box.setAttribute('style', 'position: fixed; left: 50%; bottom: 24px; transform: translateX(-50%); z-index: 1000');
      document.body.appendChild(box);
      window.mbTurnstileLoaded = function () {
        try {
          ts.wid = window.turnstile.render(box, {
            sitekey: key, execution: 'execute', appearance: 'interaction-only', language: tsLang(),
            callback: function (t) { var w = ts.waiters; ts.waiters = []; w.forEach(function (f) { f(t); }); },
            'error-callback': function () { var w = ts.waiters; ts.waiters = []; w.forEach(function (f) { f(''); }); return true; },
            'expired-callback': function () {}
          });
        } catch (e) { ts.wid = null; }
        resolve(ts.wid);
      };
      var sc = document.createElement('script');
      sc.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit&onload=mbTurnstileLoaded';
      sc.async = true;
      sc.onerror = function () { resolve(null); };
      document.head.appendChild(sc);
    });
    return ts.ready;
  }
  function captchaWarm() { if (typeof document === 'undefined') return; tsKey().then(function (k) { if (k) tsBoot(k); }); }
  function captcha() {
    if (typeof document === 'undefined') return Promise.resolve('');
    return tsKey().then(function (key) {
      if (!key) return '';
      return tsBoot(key).then(function (wid) {
        if (wid === null || !window.turnstile) return '';
        return new Promise(function (resolve) {
          var done = false, finish = function (t) { if (!done) { done = true; resolve(t); } };
          ts.waiters.push(finish);
          setTimeout(function () { finish(''); }, 120000);
          try { window.turnstile.reset(wid); window.turnstile.execute(wid); } catch (e) { finish(''); }
        });
      });
    });
  }

  // Orders bought without an account: the browser that placed one keeps its follow-up token (the last 20 orders), so the
  // order status page can show it before the buyer has signed up.
  function guestAll() { try { return JSON.parse(localStorage.getItem('mb_guest') || '{}') || {}; } catch (e) { return {}; } }
  function guestSave(no, token) {
    try {
      var m = guestAll(); delete m[no]; m[no] = token;
      var keys = Object.keys(m);
      while (keys.length > 20) delete m[keys.shift()];
      localStorage.setItem('mb_guest', JSON.stringify(m));
    } catch (e) {}
  }
  function guestToken(no) { return guestAll()[no] || ''; }

  var api = { render: render, guestSave: guestSave, guestToken: guestToken, DCLogic: DCLogic, mount: mount, api: call, prices: prices, hostPrice: hostPrice, captcha: captcha, captchaWarm: captchaWarm };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.MacyunRT = api;
})(typeof window !== 'undefined' ? window : this);
