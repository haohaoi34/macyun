/* Back office behaviour. No inline scripts anywhere (strict CSP): pages describe what they want with data attributes.
   - confirm before destructive actions: data-confirm (forms), data-confirm-click (links, buttons)
   - fleet batch actions: #batch, #select-all
   - global search: Ctrl/⌘ K, live results from /admin/api/search
   - sortable tables: <table class="sortable">, every header with text sorts its column (data-v on a cell overrides its text)
   - picking rows: <table data-select="orders"> with <input type="checkbox" class="pick">; a bar offers CSV export and copy
   - auto refresh: <div data-autorefresh="30"> reloads the page while nobody is typing or picking
   - copy: <button data-copy="#id"> copies that element's text
   - charts: <div data-chart="name" data-src="island-id">, drawn by charts.js when the page loads it */
(function () {
  'use strict';
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  document.addEventListener('submit', function (e) {
    var msg = e.target.getAttribute && e.target.getAttribute('data-confirm');
    if (msg && !window.confirm(msg)) e.preventDefault();
  });
  document.addEventListener('click', function (e) {
    var el = e.target.closest ? e.target.closest('[data-confirm-click]') : null;
    if (el && !window.confirm(el.getAttribute('data-confirm-click'))) e.preventDefault();
  });

  /* Fleet table: "select all", and a confirmation that names the action and how many Macs it hits. */
  document.addEventListener('change', function (e) {
    var t = e.target;
    if (t && t.id === 'select-all') {
      $$('input[name="id"]').forEach(function (c) { c.checked = t.checked; c.closest('tr').classList.toggle('sel', t.checked); });
    } else if (t && t.name === 'id') {
      t.closest('tr').classList.toggle('sel', t.checked);
    }
  });
  document.addEventListener('submit', function (e) {
    var f = e.target;
    if (!f || f.id !== 'batch') return;
    var sel = f.querySelector('select[name="action"]');
    var n = $$('input[name="id"]:checked').length;
    if (!sel || !sel.value || !n) return;
    var label = sel.options[sel.selectedIndex].text;
    var warn = sel.value === 'shutdown' ? '\n\n关机后只能到现场按电源键开机！' : sel.value === 'setup' ? '\n\n会重新创建客户账户并更换所有连接信息。' :
               sel.value === 'lock' ? '\n\n客户将无法远程连接。' : '';
    if (!window.confirm('对选中的 ' + n + ' 台机器执行「' + label + '」？' + warn)) e.preventDefault();
  });

  /* ---------- global search ---------- */
  var box = $('#gsearch'), pop = $('#gsearch-pop'), timer = null, items = [], cur = -1;
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function show(list, q) {
    items = list; cur = list.length ? 0 : -1;
    if (!q) { pop.hidden = true; return; }
    pop.innerHTML = list.length ? list.map(function (r, i) {
      return '<a href="' + esc(r.href) + '" class="' + (i === cur ? 'on' : '') + '"><i>' + esc(r.kind) + '</i><span>' + esc(r.title) + '</span><small>' + esc(r.meta) + '</small></a>';
    }).join('') : '<p>没有找到“' + esc(q) + '”。按回车搜索全部。</p>';
    pop.hidden = false;
  }
  function mark() { $$('a', pop).forEach(function (a, i) { a.classList.toggle('on', i === cur); if (i === cur) a.scrollIntoView({ block: 'nearest' }); }); }
  if (box && pop) {
    box.addEventListener('input', function () {
      clearTimeout(timer);
      var q = box.value.trim();
      if (q.length < 2) { show([], ''); return; }
      timer = setTimeout(function () {
        fetch('/admin/api/search?q=' + encodeURIComponent(q), { credentials: 'same-origin', headers: { Accept: 'application/json' } })
          .then(function (r) { return r.ok ? r.json() : { results: [] }; }).then(function (d) { if (box.value.trim() === q) show(d.results || [], q); }, function () {});
      }, 180);
    });
    box.addEventListener('keydown', function (e) {
      if (pop.hidden) return;
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); cur = (cur + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % Math.max(items.length, 1); mark(); }
      else if (e.key === 'Enter' && cur >= 0 && items[cur]) { e.preventDefault(); location.href = items[cur].href; }
      else if (e.key === 'Escape') { pop.hidden = true; }
    });
    box.addEventListener('blur', function () { setTimeout(function () { pop.hidden = true; }, 160); });
  }
  document.addEventListener('keydown', function (e) {
    if ((e.ctrlKey || e.metaKey) && (e.key === 'k' || e.key === 'K') && box) { e.preventDefault(); box.focus(); box.select(); }
    else if (e.key === '/' && box && !/INPUT|TEXTAREA|SELECT/.test((document.activeElement || {}).tagName || '')) { e.preventDefault(); box.focus(); }
  });

  /* ---------- sortable tables ---------- */
  function cellValue(td) {
    if (!td) return '';
    if (td.hasAttribute('data-v')) return td.getAttribute('data-v');
    return td.textContent.replace(/\s+/g, ' ').trim();
  }
  function asNumber(v) {
    var s = String(v).replace(/[,，\s]/g, '').replace(/^[^\d\-−.]*/, '').replace('−', '-');
    var n = parseFloat(s);
    return isNaN(n) ? null : n;
  }
  $$('table.sortable').forEach(function (table) {
    var head = table.rows[0];
    if (!head) return;
    Array.prototype.forEach.call(head.cells, function (th, idx) {
      if (th.tagName !== 'TH' || th.hasAttribute('data-nosort') || !th.textContent.trim()) return;
      th.setAttribute('data-sort', '');
      th.setAttribute('tabindex', '0');
      var run = function () {
        var dir = th.getAttribute('aria-sort') === 'ascending' ? 'descending' : 'ascending';
        Array.prototype.forEach.call(head.cells, function (c) { c.removeAttribute('aria-sort'); });
        th.setAttribute('aria-sort', dir);
        var body = head.parentNode, rows = Array.prototype.slice.call(table.rows, 1).filter(function (r) { return r.parentNode === body || r.parentNode.tagName === 'TBODY'; });
        var vals = rows.map(function (r) { return [r, cellValue(r.cells[idx])]; });
        var numeric = vals.every(function (x) { return x[1] === '' || x[1] === '—' || asNumber(x[1]) !== null; });
        vals.sort(function (a, b) {
          var x = a[1], y = b[1], r;
          if (numeric) { x = asNumber(x); y = asNumber(y); r = (x === null ? -Infinity : x) - (y === null ? -Infinity : y); }
          else r = String(x).localeCompare(String(y), 'zh-Hans-CN', { numeric: true });
          return dir === 'ascending' ? r : -r;
        });
        vals.forEach(function (x) { x[0].parentNode.appendChild(x[0]); });
      };
      th.addEventListener('click', run);
      th.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); run(); } });
    });
  });

  /* ---------- picking rows: CSV export and copy ---------- */
  $$('table[data-select]').forEach(function (table) {
    var name = table.getAttribute('data-select') || 'rows';
    var bar = document.createElement('div');
    bar.className = 'selbar';
    bar.innerHTML = '<span></span><button type="button" class="btn small" data-x="csv">导出所选为 CSV</button><button type="button" class="btn ghost small" data-x="copy">复制编号</button><button type="button" class="btn ghost small" data-x="none">取消选择</button>';
    table.parentNode.insertBefore(bar, table.nextSibling);
    var head = table.rows[0];
    var all = head && head.querySelector('input.pick-all');
    function picked() { return $$('input.pick:checked', table).map(function (c) { return c.closest('tr'); }); }
    function sync() {
      var rows = picked();
      $$('input.pick', table).forEach(function (c) { c.closest('tr').classList.toggle('sel', c.checked); });
      bar.classList.toggle('on', rows.length > 0);
      bar.firstChild.textContent = '已选 ' + rows.length + ' 条';
      if (all) all.checked = rows.length > 0 && rows.length === $$('input.pick', table).length;
    }
    table.addEventListener('change', function (e) {
      if (e.target === all) $$('input.pick', table).forEach(function (c) { c.checked = all.checked; });
      if (e.target.classList.contains('pick') || e.target === all) sync();
    });
    function csvCell(v) {
      v = String(v == null ? '' : v);
      if (/^[=+\-@\t\r]/.test(v)) v = "'" + v;              // spreadsheet formulas: shown as text
      return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v;
    }
    bar.addEventListener('click', function (e) {
      var x = e.target.getAttribute && e.target.getAttribute('data-x');
      if (!x) return;
      var rows = picked();
      if (x === 'none') { $$('input.pick', table).forEach(function (c) { c.checked = false; }); sync(); return; }
      var cols = Array.prototype.map.call(head.cells, function (c, i) { return [i, c.textContent.trim()]; }).filter(function (c) { return c[1]; });
      if (x === 'copy') {
        var keys = rows.map(function (r) { return r.getAttribute('data-key') || cellValue(r.cells[cols[0][0]]); });
        try { navigator.clipboard.writeText(keys.join('\n')); e.target.textContent = '已复制 ' + keys.length + ' 个'; } catch (err) {}
        setTimeout(function () { e.target.textContent = '复制编号'; }, 1600);
        return;
      }
      var lines = [cols.map(function (c) { return csvCell(c[1]); }).join(',')].concat(rows.map(function (r) {
        return cols.map(function (c) { return csvCell(cellValue(r.cells[c[0]])); }).join(',');
      }));
      var blob = new Blob(['﻿' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' });
      var a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = name + '-' + new Date().toISOString().slice(0, 10) + '.csv';
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
    });
  });

  /* ---------- copy buttons: <button data-copy="#id"> copies that element's text ---------- */
  $$('[data-copy]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var src = $(btn.getAttribute('data-copy')), label = btn.textContent;
      if (!src) return;
      var done = function () { btn.textContent = '已复制'; setTimeout(function () { btn.textContent = label; }, 1600); };
      var text = src.textContent.trim();
      try { navigator.clipboard.writeText(text).then(done, function () { select(src); }); } catch (err) { select(src); }
    });
    function select(node) {            // no clipboard access (http, old browser): select it so Ctrl/⌘+C works
      var r = document.createRange(); r.selectNodeContents(node);
      var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r);
    }
  });

  /* ---------- auto refresh ---------- */
  var ar = $('[data-autorefresh]');
  if (ar) {
    var every = Math.max(10, parseInt(ar.getAttribute('data-autorefresh'), 10) || 30), left = every;
    var key = 'mb_ar:' + location.pathname, on = true;
    try { on = localStorage.getItem(key) !== '0'; } catch (err) {}
    ar.innerHTML = '<label class="check" style="margin:0"><input type="checkbox"' + (on ? ' checked' : '') + '> 自动刷新 <span class="sub"></span></label>';
    var cb = $('input', ar), out = $('span', ar);
    cb.addEventListener('change', function () { on = cb.checked; left = every; try { localStorage.setItem(key, on ? '1' : '0'); } catch (err) {} tick(); });
    var busy = function () {
      var a = document.activeElement;
      return (a && /INPUT|TEXTAREA|SELECT/.test(a.tagName) && a !== cb && a.type !== 'checkbox') || $$('input[type=checkbox]:checked').some(function (c) { return c !== cb; }) ||
             String(window.getSelection ? window.getSelection() : '').length > 0 || !!$('details[open] form');   // a form someone opened to fill in
    };
    var tick = function () { out.textContent = on ? left + ' 秒后' : ''; };
    setInterval(function () {
      if (!on || document.hidden) return;
      if (busy()) { left = every; tick(); return; }
      left -= 1; tick();
      if (left <= 0) location.reload();
    }, 1000);
    tick();
  }

  /* ---------- language tabs of the shop product form: [data-langtabs] buttons switch [data-panel] blocks ---------- */
  $$('[data-langtabs]').forEach(function (bar) {
    var form = bar.closest('form') || document;
    function show(code) {
      $$('[data-tab]', bar).forEach(function (b) { var on = b.getAttribute('data-tab') === code; b.classList.toggle('on', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); });
      $$('[data-panel]', form).forEach(function (p) { p.hidden = p.getAttribute('data-panel') !== code; });
    }
    bar.addEventListener('click', function (e) { var b = e.target.closest('[data-tab]'); if (b) show(b.getAttribute('data-tab')); });
    // the dot on a tab follows its name field; a required name left empty opens its tab when the form is sent
    $$('[data-panel]', form).forEach(function (p) {
      var name = $('[data-name]', p), dot = $('[data-tab="' + p.getAttribute('data-panel') + '"] .dot', bar);
      if (name && dot) name.addEventListener('input', function () { dot.classList.toggle('full', !!name.value.trim()); });
      if (name) name.addEventListener('invalid', function () { show(p.getAttribute('data-panel')); });
    });
  });

  /* ---------- character counts: <input data-count="60"> and <span class="count" data-count-for="id"> ---------- */
  $$('[data-count]').forEach(function (el) {
    var out = $('[data-count-for="' + el.id + '"]'), max = parseInt(el.getAttribute('data-count'), 10);
    if (!out) return;
    function upd() { var n = el.value.length; out.textContent = n ? ' 现在 ' + n + ' 字，建议不超过 ' + max + ' 字。' : ''; out.className = 'count' + (n > max ? ' warn' : ''); }
    el.addEventListener('input', upd); upd();
  });

  /* ---------- description preview: <button data-preview="field id"> shows the page's rendering below the box ---------- */
  $$('[data-preview]').forEach(function (btn) {
    var id = btn.getAttribute('data-preview'), box = document.getElementById(id), out = $('[data-preview-out="' + id + '"]');
    if (!box || !out) return;
    btn.addEventListener('click', function () {
      if (!out.hidden && btn.getAttribute('aria-pressed') === 'true') { out.hidden = true; btn.setAttribute('aria-pressed', 'false'); btn.textContent = '预览'; return; }
      var csrf = $('input[name=csrf]', btn.closest('form'));
      var body = new URLSearchParams(); body.set('csrf', csrf ? csrf.value : ''); body.set('text', box.value);
      fetch('/admin/cards/preview', { method: 'POST', credentials: 'same-origin', body: body }).then(function (r) { return r.ok ? r.text() : ''; }).then(function (html) {
        out.innerHTML = html || '<p class="sub">预览失败，请稍后再试。</p>';   // the server's own rendering: escaped text and a few safe tags
        out.hidden = false; btn.setAttribute('aria-pressed', 'true'); btn.textContent = '收起预览';
      });
    });
  });

  /* charts.js draws [data-chart] blocks once ECharts is there */
  window.MB = { $: $, $$: $$, esc: esc };
})();
