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
  function call(method, path, body) {
    return fetch(path, {
      method: method, credentials: 'same-origin',
      headers: { 'X-MB': '1', 'Accept': 'application/json', 'Content-Type': 'application/json' },
      body: body == null ? undefined : JSON.stringify(body)
    }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (d) { return { ok: r.ok, status: r.status, data: d || {} }; });
    }, function () { return { ok: false, status: 0, data: { error: 'network' } }; });
  }

  var api = { render: render, DCLogic: DCLogic, mount: mount, api: call };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.MacyunRT = api;
})(typeof window !== 'undefined' ? window : this);
