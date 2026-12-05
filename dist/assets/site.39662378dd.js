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
    // {{{name}}}: HTML the back end has already made safe (a product description), written as it is
    s = s.replace(/\{\{\{\s*([\w.]+)\s*\}\}\}/g, function (m, p) { var v = get(scope, p); return v == null ? '' : String(v); });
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
    var markup, composing = false, queued = false;
    var tree = parse(tpl);
    c.props = props || {};
    c.__paint = function () {
      if (composing) { queued = true; return; }
      queued = false;
      H = [];
      var next = out(tree, [c.renderVals()], H);
      if (next === markup) return;
      markup = next;
      var keep = {}, i, id, nodes = el.querySelectorAll('input[id],textarea[id]');
      for (i = 0; i < nodes.length; i++) keep[nodes[i].id] = nodes[i].type === 'checkbox' ? nodes[i].checked : nodes[i].value;
      var act = document.activeElement, focus = null, selection = null;
      if (act && el.contains(act)) focus = act.id ? '#' + act.id : act.hasAttribute('data-on-click') ? '[data-on-click="' + act.getAttribute('data-on-click') + '"]' : null;
      if (focus && typeof act.selectionStart === 'number') selection = [act.selectionStart, act.selectionEnd, act.selectionDirection];
      el.innerHTML = next;
      for (id in keep) { var n = document.getElementById(id); if (n) { if (n.type === 'checkbox') n.checked = keep[id]; else n.value = keep[id]; } }
      if (focus) {
        var f = el.querySelector(focus);
        if (f) {
          f.focus({ preventScroll: true });
          if (selection && typeof f.selectionStart === 'number') f.setSelectionRange.apply(f, selection);
        }
      }
      if (typeof CustomEvent === 'function') document.dispatchEvent(new CustomEvent('mb:paint'));
    };
    el.addEventListener('compositionstart', function () { composing = true; });
    el.addEventListener('compositionend', function () {
      composing = false;
      if (queued) setTimeout(function () { if (queued) c.__paint(); }, 0);
    });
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

  // Data the back end wrote into a page it served (<script type="application/json" id="page-data">): the shop pages
  // carry their products, so they show them at once instead of asking for them again.
  var seed;
  function pageData() {
    if (seed === undefined) {
      seed = null;
      try { var n = typeof document !== 'undefined' && document.getElementById('page-data'); if (n) seed = JSON.parse(n.textContent); } catch (e) { seed = null; }
    }
    return seed;
  }

  // A product tile of the shop (shop page, product page, home page). The back end builds the same values when it
  // serves the shop pages (backend/app/shop_pages.py tile()); keep the two in step.
  function shopTile(L, p, href, money, fmt) {
    var look = { in: ['#dff3e4', '#0d5c26', L.st_in], pre: ['#ffe9c7', '#7a3d00', L.st_pre], out: ['#e8e8ed', '#6e6e73', L.st_out] };
    var k = look[p.state] || look.out;
    return { href: href, brand: p.brand, name: p.name, region: p.region || '', badge: (p.badge && L['badge_' + p.badge]) || '',
             from: p.from == null ? '' : fmt(L.from, { p: money(p.from / 100) }), state: k[2], bg: k[0], ink: k[1],
             cta: p.state === 'out' ? L.cta_view : L.cta_buy };
  }

  // JSON calls to the site's own back end. Resolves to { ok, status, data } and never rejects.
  function call(method, path, body, headers) {
    var controller = new AbortController();
    var timeout = setTimeout(function () { controller.abort(); }, 15000);
    return fetch(path, {
      method: method, credentials: 'same-origin', signal: controller.signal,
      headers: Object.assign({ 'X-MB': '1', 'Accept': 'application/json', 'Content-Type': 'application/json' }, headers),
      body: body == null ? undefined : JSON.stringify(body)
    }).then(function (r) {
      var retryHeader = r.headers.get('Retry-After');
      var retryAfter = /^\d+$/.test(retryHeader || '') ? Number(retryHeader) : 0;
      return r.json().then(function (d) { return { ok: r.ok, status: r.status, data: d || {}, retryAfter: retryAfter }; }, function (err) {
        if (err.name === 'AbortError' || r.ok) throw err;
        return { ok: false, status: r.status, data: {}, retryAfter: retryAfter };
      });
    }).catch(function () { return { ok: false, status: 0, data: { error: 'network' } }; })
      .finally(function () { clearTimeout(timeout); });
  }

  function languageState(query, hash, route, hasPage, dir) {
    var original = new URLSearchParams(query), out = new URLSearchParams();
    var allowed = {
      'orders/': { no: /^MB\d+$/ },
      'account/': { tab: /^(overview|devices|orders|balance|tickets|api|settings)$/, topup: /^TU\d+$/ },
      'cards/buy/': { p: /^[a-z0-9][a-z0-9-]{0,62}$/ },
      'cards/order/': { no: /^CD\d+$/ },
      'order-status/': { no: /^(MB|CD)\d+$/ }
    }[route] || {};
    Object.keys(allowed).forEach(function (name) {
      var value = original.get(name);
      if (value && allowed[name].test(value)) out.set(name, value);
    });
    var next = original.get('next');
    if ((route === 'login/' || route === 'register/') && next) {
      var parsed = next.match(/^\/[a-z-]+\/([a-z0-9/-]*)(?:\?([^#]*))?(#[-\w]*)?$/);
      if (parsed && parsed[1] !== 'login/' && parsed[1] !== 'register/' && hasPage(parsed[1])) {
        out.set('next', '/' + dir + '/' + parsed[1] + languageState(parsed[2], parsed[3], parsed[1], hasPage, dir));
      }
    }
    var search = out.toString();
    return (search ? '?' + search : '') + (hash && /^#[\w-]+$/.test(hash) ? hash : '');
  }

  var pendingCheckouts = new Map();
  // Retain the approved amount and opaque request ID while a response is uncertain. The storage key is a digest
  // of the account, route and submitted fields. Raw input and customer identifiers are not persisted here.
  async function checkout(path, quotePath, body, quoteBody, userId, approve) {
    try {
      var intent = new TextEncoder().encode(JSON.stringify([userId, path, body]));
      var digest = await crypto.subtle.digest('SHA-256', intent);
      var key = 'mb_checkout_' + Array.from(new Uint8Array(digest), function (byte) { return byte.toString(16).padStart(2, '0'); }).join('');
      async function send() {
        var approved = pendingCheckouts.get(key);
        try { approved = JSON.parse(localStorage.getItem(key)) || approved; } catch (e) {}
        if (!approved) {
          var quote = await call('POST', quotePath, quoteBody);
          if (!quote.ok) return quote;
          var caps = { max_total: quote.data.total };
          if (body.pay_method === 'alipay') caps.expected_total_cny = quote.data.total_cny;
          if (!Number.isSafeInteger(caps.max_total) || caps.max_total < 0 ||
              (body.pay_method === 'alipay' && (!Number.isSafeInteger(caps.expected_total_cny) || caps.expected_total_cny < 0))) {
            return { ok: false, data: { error: 'pay_unavailable' } };
          }
          if (!approve(quote.data)) return { ok: false, cancelled: true };
          approved = { id: crypto.randomUUID(), caps: caps };
          pendingCheckouts.set(key, approved);
          try { localStorage.setItem(key, JSON.stringify(approved)); } catch (e) {}
        }
        var result = await call('POST', path, Object.assign({}, body, approved.caps), { 'Idempotency-Key': approved.id });
        result.uncertain = !result.status || result.status >= 500;
        if (result.ok || result.data.error === 'price_changed' || [400, 402, 422].includes(result.status)) {
          pendingCheckouts.delete(key);
          try { localStorage.removeItem(key); } catch (e) {}
        }
        return result;
      }
      return await (navigator.locks ? navigator.locks.request(key, send) : send());
    } catch (e) {
      return { ok: false, data: { error: 'pay_unavailable' } };
    }
  }

  // Prices. A page carries the prices of the last build; the live site replaces them with the ones in force (the back
  // office can change prices without a new build). prices(baked, component) returns what to use now and repaints the
  // component once when the live prices arrive and differ.
  var live = { data: null, wait: null };
  function loadPrices() {
    if (!live.wait) {
      live.wait = typeof fetch !== 'function' ? Promise.resolve(null) : call('GET', '/api/prices')
        .then(function (r) { if (r.ok && r.data.mac) live.data = r.data; return live.data; });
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

  // Return a one-time Turnstile token or an empty string when the check is off.
  // Auth forms provide an inline slot and receive null if the provider could not run.
  var ts = { cfg: null, ready: null, pending: Promise.resolve() };
  function tsKey() {
    if (!ts.cfg) ts.cfg = call('GET', '/api/config').then(function (r) {
      if (r.ok) return r.data.turnstile || null;
      ts.cfg = null;
      return undefined;
    });
    return ts.cfg;
  }
  function tsLang() {
    var l = (document.documentElement.lang || '').toLowerCase();
    var map = { 'zh-hans': 'zh-cn', 'zh-cn': 'zh-cn', 'zh-hant': 'zh-tw', 'zh-tw': 'zh-tw', 'pt': 'pt-br', 'pt-br': 'pt-br' };
    return map[l] || (/^(en|ja|ko|es|fr|de|ru)$/.test(l) ? l : 'auto');
  }
  function tsBoot() {
    if (ts.ready) return ts.ready;
    ts.ready = new Promise(function (resolve) {
      var sc = document.createElement('script');
      var timeout = setTimeout(function () { finish(false); }, 15000);
      function finish(ready) {
        clearTimeout(timeout);
        if (!ready) {
          sc.remove();
          ts.ready = null;
        }
        resolve(ready);
      }
      window.mbTurnstileLoaded = function () { finish(Boolean(window.turnstile)); };
      sc.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit&onload=mbTurnstileLoaded';
      sc.async = true;
      sc.onerror = function () { finish(false); };
      document.head.appendChild(sc);
    });
    return ts.ready;
  }

  function captchaChallenge(key, action, slot) {
    return new Promise(function (resolve) {
      var container = slot && document.querySelector(slot);
      if (slot && !container) { resolve(null); return; }
      var box = document.createElement('div');
      box.id = 'mb-captcha';
      if (container) {
        container.hidden = false;
        container.appendChild(box);
      } else {
        box.setAttribute('style', 'position: fixed; left: 50%; bottom: 24px; transform: translateX(-50%); z-index: 1000');
        document.body.appendChild(box);
      }
      var widget = null;
      var unavailable = slot ? null : '';
      var timer = setTimeout(function () { finish(unavailable); }, 120000);
      var done = false;
      function onPaint() {
        if (!box.isConnected) finish(unavailable);
      }
      function finish(token) {
        if (done) return;
        done = true;
        clearTimeout(timer);
        document.removeEventListener('mb:paint', onPaint);
        if (widget !== null) {
          try { window.turnstile.remove(widget); } catch (e) { /* widget may already be gone */ }
        }
        box.remove();
        if (container) container.hidden = true;
        resolve(token);
      }
      if (container) document.addEventListener('mb:paint', onPaint);
      try {
        widget = window.turnstile.render(box, {
          sitekey: key, execution: 'execute', appearance: container ? 'always' : 'interaction-only',
          size: container && container.clientWidth < 300 ? 'compact' : 'normal', language: tsLang(), action: action,
          'response-field': false,
          callback: finish,
          'error-callback': function () { finish(unavailable); return true; },
          'expired-callback': function () { finish(unavailable); }
        });
        if (done) window.turnstile.remove(widget);
        else {
          if (container) box.scrollIntoView({ block: 'nearest' });
          window.turnstile.execute(box);
        }
      } catch (e) { finish(unavailable); }
    });
  }

  function captchaWarm() { if (typeof document !== 'undefined') tsKey().then(function (k) { if (k) tsBoot(); }); }
  function captcha(action, slot) {
    if (typeof document === 'undefined') return Promise.resolve('');
    return tsKey().then(function (key) {
      if (key === undefined && slot) return null;
      if (!key) return '';
      return tsBoot().then(function (ready) {
        if (!ready) return slot ? null : '';
        ts.pending = ts.pending.then(function () { return captchaChallenge(key, action, slot); });
        return ts.pending;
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

  var api = { render: render, DCLogic: DCLogic, mount: mount, api: call, checkout: checkout, languageState: languageState,
              prices: prices, hostPrice: hostPrice, captcha: captcha, captchaWarm: captchaWarm,
              guestSave: guestSave, guestToken: guestToken, pageData: pageData, shopTile: shopTile };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.MacyunRT = api;
})(typeof window !== 'undefined' ? window : this);

/* Language suggestion: when the browser prefers another language that this page exists in, offer it above the navigation.
   The visitor decides; nothing is redirected automatically. */
(function () {
  var html = document.documentElement, cur = html.getAttribute('data-lang');
  var have = (html.getAttribute('data-langs') || '').split(' ');
  if (!cur) return;
  var T = {"zh-cn": {"lang": "zh-Hans", "msg": "这个页面有简体中文版。", "yes": "切换到简体中文", "no": "不用了", "routes": ["", "mac-mini/", "mac-studio/", "hosting/", "support/", "developers/", "partners/", "cards/", "configure/mac-mini/", "configure/mac-studio/", "hosting/apply/", "orders/", "cards/buy/", "cards/order/", "order-status/", "account/", "login/", "register/", "legal/terms/", "legal/privacy/", "legal/refund/"]}, "zh-tw": {"lang": "zh-Hant", "msg": "這個頁面有繁體中文版。", "yes": "切換到繁體中文", "no": "不用了", "routes": ["", "mac-mini/", "mac-studio/", "hosting/", "support/", "developers/", "partners/", "cards/", "configure/mac-mini/", "configure/mac-studio/", "hosting/apply/", "orders/", "cards/buy/", "cards/order/", "order-status/", "account/", "login/", "register/", "legal/terms/", "legal/privacy/", "legal/refund/"]}, "en": {"lang": "en", "msg": "This page is available in English.", "yes": "Switch to English", "no": "No thanks", "routes": ["", "mac-mini/", "mac-studio/", "hosting/", "support/", "developers/", "partners/", "cards/", "configure/mac-mini/", "configure/mac-studio/", "hosting/apply/", "orders/", "cards/buy/", "cards/order/", "order-status/", "account/", "login/", "register/", "legal/terms/", "legal/privacy/", "legal/refund/"]}, "ja": {"lang": "ja", "msg": "このページは日本語でもご覧いただけます。", "yes": "日本語に切り替える", "no": "このまま表示", "routes": ["", "mac-mini/", "mac-studio/", "hosting/", "support/", "developers/", "partners/", "cards/", "configure/mac-mini/", "configure/mac-studio/", "hosting/apply/", "orders/", "cards/buy/", "cards/order/", "order-status/", "account/", "login/", "register/", "legal/terms/", "legal/privacy/", "legal/refund/"]}, "ko": {"lang": "ko", "msg": "이 페이지는 한국어로도 볼 수 있습니다.", "yes": "한국어로 보기", "no": "괜찮습니다", "routes": ["", "mac-mini/", "mac-studio/", "hosting/", "support/", "developers/", "partners/", "cards/", "configure/mac-mini/", "configure/mac-studio/", "hosting/apply/", "orders/", "cards/buy/", "cards/order/", "order-status/", "account/", "login/", "register/", "legal/terms/", "legal/privacy/", "legal/refund/"]}, "es": {"lang": "es", "msg": "Esta página está disponible en español.", "yes": "Cambiar a español", "no": "No, gracias", "routes": ["", "mac-mini/", "mac-studio/", "hosting/", "support/", "developers/", "partners/", "cards/", "configure/mac-mini/", "configure/mac-studio/", "hosting/apply/", "orders/", "cards/buy/", "cards/order/", "order-status/", "account/", "login/", "register/", "legal/terms/", "legal/privacy/", "legal/refund/"]}, "fr": {"lang": "fr", "msg": "Cette page existe en français.", "yes": "Passer au français", "no": "Non merci", "routes": ["", "mac-mini/", "mac-studio/", "hosting/", "support/", "developers/", "partners/", "cards/", "configure/mac-mini/", "configure/mac-studio/", "hosting/apply/", "orders/", "cards/buy/", "cards/order/", "order-status/", "account/", "login/", "register/", "legal/terms/", "legal/privacy/", "legal/refund/"]}, "de": {"lang": "de", "msg": "Diese Seite gibt es auch auf Deutsch.", "yes": "Zu Deutsch wechseln", "no": "Nein danke", "routes": ["", "mac-mini/", "mac-studio/", "hosting/", "support/", "developers/", "partners/", "cards/", "configure/mac-mini/", "configure/mac-studio/", "hosting/apply/", "orders/", "cards/buy/", "cards/order/", "order-status/", "account/", "login/", "register/", "legal/terms/", "legal/privacy/", "legal/refund/"]}, "pt": {"lang": "pt", "msg": "Esta página está disponível em português.", "yes": "Mudar para português", "no": "Não, obrigado", "routes": ["", "mac-mini/", "mac-studio/", "hosting/", "support/", "developers/", "partners/", "cards/", "configure/mac-mini/", "configure/mac-studio/", "hosting/apply/", "orders/", "cards/buy/", "cards/order/", "order-status/", "account/", "login/", "register/", "legal/terms/", "legal/privacy/", "legal/refund/"]}, "ru": {"lang": "ru", "msg": "Эта страница доступна на русском языке.", "yes": "Перейти на русский", "no": "Нет, спасибо", "routes": ["", "mac-mini/", "mac-studio/", "hosting/", "support/", "developers/", "partners/", "cards/", "configure/mac-mini/", "configure/mac-studio/", "hosting/apply/", "orders/", "cards/buy/", "cards/order/", "order-status/", "account/", "login/", "register/", "legal/terms/", "legal/privacy/", "legal/refund/"]}};
  var route = html.getAttribute('data-route');
  document.addEventListener('click', function (event) {
    var link = event.target.closest('a[href*="/choose-language/"]');
    if (!link) return;
    var chooser = new URL(link.href);
    chooser.search = MacyunRT.languageState(location.search, '', route, function (path) { return T[cur].routes.indexOf(path) >= 0; }, cur);
    link.href = chooser.href;
  });
  function dirOf(tag) {
    tag = String(tag || '').toLowerCase();
    if (tag.indexOf('zh') === 0) return /hant|tw|hk|mo/.test(tag) ? 'zh-tw' : 'zh-cn';
    var base = tag.split('-')[0];
    return T[base] ? base : null;
  }
  var prefs = navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language];
  var want = null;
  for (var i = 0; i < prefs.length && !want; i++) want = dirOf(prefs[i]);
  if (!want || want === cur || have.indexOf(want) < 0) return;
  try { if (localStorage.getItem('mb-lang-no') === want) return; } catch (e) {}
  var available = function (path) { return T[want].routes.indexOf(path) >= 0; };
  var href = '/' + want + '/' + route + MacyunRT.languageState(location.search, location.hash, route, available, want);
  var bar = document.createElement('div');
  bar.className = 'language-suggestion';
  bar.setAttribute('role', 'region');
  bar.setAttribute('aria-label', T[want].msg);
  bar.setAttribute('lang', T[want].lang);
  bar.style.cssText = 'background:#f5f5f7;border-bottom:1px solid #d2d2d7;font-size:14px;line-height:1.43';
  var box = document.createElement('div');
  box.style.cssText = 'max-width:1080px;margin:0 auto;padding:8px 22px;box-sizing:border-box;display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:4px 18px';
  var p = document.createElement('span'); p.textContent = T[want].msg;
  var a = document.createElement('a'); a.href = href; a.hreflang = T[want].lang; a.textContent = T[want].yes + ' ›';
  a.style.cssText = 'display:inline-flex;align-items:center;min-height:44px';
  var b = document.createElement('button'); b.type = 'button'; b.textContent = T[want].no;
  b.style.cssText = 'min-height:44px;padding:0 4px;background:none;border:0;color:#424245;font-size:14px';
  b.onclick = function () {
    try { localStorage.setItem('mb-lang-no', want); } catch (e) {}
    bar.remove();
    var skip = document.querySelector('.skip-content');
    if (skip) skip.focus({ preventScroll: true });
  };
  box.appendChild(p); box.appendChild(a); box.appendChild(b); bar.appendChild(box);
  document.body.insertBefore(bar, document.getElementById('app'));
})();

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

/* The support button floats at the top right, 12px under the bars still on screen: the global bar scrolls away; a
   product page's own bar and the configurator's price bar stick to the top (and can wrap onto two lines on phones). */
(function () {
  var queued = false;
  function place() {
    queued = false;
    if (!document.querySelector('.cs-fab')) return;
    var top = 0;
    for (var bar of document.querySelectorAll('.gn, .ln, .cfg-topbar')) {
      var r = bar.getBoundingClientRect();
      if (r.bottom > top && r.top < window.innerHeight / 2) top = r.bottom;
    }
    // on <html>, which page scripts never repaint (the button itself can be re-rendered with the page)
    document.documentElement.style.setProperty('--cs-top', Math.round(top + 12) + 'px');
  }
  function queue() {
    if (!queued) { queued = true; window.requestAnimationFrame(place); }
  }
  window.addEventListener('scroll', queue, { passive: true });
  window.addEventListener('resize', queue);
  window.addEventListener('load', queue);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', queue);
  else queue();
})();
