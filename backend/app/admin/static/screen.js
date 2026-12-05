/* Operations screen: the overview page in the back office, /admin/screen in a window, and the wall screen.
   Reads its settings from #screen-cfg and the first data from #screen-data (JSON, never executed), then asks
   /admin/api/screen every 5 seconds. Builds everything through the DOM: no HTML strings from data, no inline scripts. */
(function () {
  'use strict';
  var cfgEl = document.getElementById('screen-cfg'), dataEl = document.getElementById('screen-data'), root = document.getElementById('scr');
  if (!cfgEl || !dataEl || !root || typeof echarts === 'undefined') return;
  var cfg = JSON.parse(cfgEl.textContent), data = JSON.parse(dataEl.textContent);
  var SVG = 'http://www.w3.org/2000/svg', NUM = '"Barlow SC", "PingFang SC", "Microsoft YaHei", sans-serif';
  var charts = {}, lastOk = Date.now(), scene = cfg.scene, built = null, rackKey = '';
  var C = {};
  function colors() {
    var s = getComputedStyle(document.documentElement), v = function (n) { return s.getPropertyValue(n).trim(); };
    C = { ink: v('--ink'), sub: v('--sub'), line: v('--line'), soft: v('--line-soft'), panel: v('--panel'), s1: v('--accent'), s2: v('--s2'), s3: v('--s3'), quiet: v('--quiet'),
          good: v('--good'), warning: v('--warning'), serious: v('--serious'), critical: v('--critical'), raise: v('--raise') };
  }
  colors();

  /* ---------- small builders ---------- */
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function add(p) { for (var i = 1; i < arguments.length; i++) if (arguments[i]) p.appendChild(arguments[i]); return p; }
  function svg(tag, a) { var e = document.createElementNS(SVG, tag); for (var k in a) e.setAttribute(k, a[k]); return e; }
  function money(c) { return c == null ? '—' : '$' + Math.round(c / 100).toLocaleString('en-US'); }
  function pct(a, b) { return b ? Math.round(a * 100 / b) : 0; }
  var hidden = function (v) { return v == null; };

  // status marks: a different shape per level, so the level never rests on colour alone
  function mark(level, size) {
    var s = svg('svg', { viewBox: '0 0 22 22', 'class': 'ico', role: 'img', 'aria-label': { critical: '紧急', serious: '严重', warning: '注意', info: '提示', ok: '正常' }[level] });
    if (size) { s.setAttribute('width', size); s.setAttribute('height', size); s.style.width = size + 'px'; s.style.height = size + 'px'; }
    var bang = function (colour, dy) { dy = dy || 0; s.appendChild(svg('path', { d: 'M11 ' + (6 + dy) + 'v' + (6 - dy / 2) + 'M11 ' + (15.6 + dy / 2) + 'v.4', stroke: colour, 'stroke-width': 2.4, 'stroke-linecap': 'round', fill: 'none' })); };
    if (level === 'critical') { s.appendChild(svg('circle', { cx: 11, cy: 11, r: 10, fill: C.critical })); bang('#fff'); }
    else if (level === 'serious') { s.appendChild(svg('path', { d: 'M11 2 21 20H1z', fill: C.serious })); bang('#fff', 2.5); }
    else if (level === 'warning') { s.appendChild(svg('path', { d: 'M11 1.5 20.5 11 11 20.5 1.5 11z', fill: 'none', stroke: C.warning, 'stroke-width': 2 })); bang(C.warning); }
    else if (level === 'ok') { s.appendChild(svg('circle', { cx: 11, cy: 11, r: 10, fill: C.good })); s.appendChild(svg('path', { d: 'M6.5 11.3l3 3 6-6.3', fill: 'none', stroke: '#fff', 'stroke-width': 2.2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' })); }
    else { s.appendChild(svg('circle', { cx: 11, cy: 11, r: 9, fill: 'none', stroke: C.s1, 'stroke-width': 2 })); s.appendChild(svg('path', { d: 'M11 10v6M11 6.5v.5', stroke: C.s1, 'stroke-width': 2.2, 'stroke-linecap': 'round' })); }
    return s;
  }
  function spark(values, colour) {
    var w = 100, h = 34, max = Math.max.apply(null, values.concat([1])), s = svg('svg', { viewBox: '0 0 ' + w + ' ' + h, width: w, height: h, 'class': 'spark', 'aria-hidden': 'true' });
    var pts = values.map(function (v, i) { return [3 + i * (w - 8) / Math.max(1, values.length - 1), h - 4 - v / max * (h - 9)]; });
    s.appendChild(svg('path', { d: 'M' + pts.map(function (p) { return p[0].toFixed(1) + ' ' + p[1].toFixed(1); }).join('L'), fill: 'none', stroke: colour, 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }));
    var last = pts[pts.length - 1];
    if (last) s.appendChild(svg('circle', { cx: last[0], cy: last[1], r: 4, fill: colour, stroke: C.panel, 'stroke-width': 2 }));
    return s;
  }
  function kmeter(share) { var m = el('div', 'kmeter'), i = el('i'); i.style.width = Math.max(2, Math.min(100, share || 0)) + '%'; m.appendChild(i); return m; }
  function delta(now, base) {
    if (now == null || !base) return null;
    var d = Math.round((now - base) * 100 / base);
    return el('span', 'delta ' + (d >= 0 ? 'up' : 'down'), (d >= 0 ? '高 ' : '低 ') + Math.abs(d) + '%');
  }
  function ctx() { var c = el('div', 'ctx'); for (var i = 0; i < arguments.length; i++) { var a = arguments[i]; if (a) c.appendChild(typeof a === 'string' ? document.createTextNode(a) : a); } return c; }
  function strong(t) { return el('b', '', t); }
  function kpi(name, value, unit, side, context, isMoney) {
    var k = el('div', 'kpi'), v;
    if (isMoney && value === '—') v = el('div', 'v hid', '金额已隐藏');
    else { v = el('div', 'v', value); if (unit) v.appendChild(el('small', '', unit)); }
    return add(k, el('div', 'name', name), v, side, context);
  }
  function panel(cls, title, sub, legend) {
    var p = el('section', 'panel ' + (cls || '')), h = el('h2', '', title);
    if (sub) h.appendChild(el('small', '', sub));
    p.appendChild(h);
    if (legend) {
      var lg = el('div', 'lg');
      legend.forEach(function (it) { var s = el('span'), i = el('i', it[2] ? 'ln' : ''); if (!it[2]) i.style.background = it[1]; add(s, i, document.createTextNode(it[0])); lg.appendChild(s); });
      p.appendChild(lg);
    }
    return p;
  }
  function chartBox(p, id) { var b = el('div', 'ch'); b.id = 'ch-' + id; p.appendChild(b); return b; }

  /* ---------- header (window and wall) ---------- */
  function header() {
    var bar = el('header', 'sbar'), brand = el('div', 'brand2');
    add(brand, el('b', '', 'macyun'), el('span', '', '运营中控'), el('i', '', '金边机房'));
    var v = el('div', 'verdict'); v.id = 'verdict';
    var sc = el('nav', 'scenes'); sc.setAttribute('aria-label', '场景');
    cfg.scenes.forEach(function (pair) {
      var k = pair[0], a = el('a', k === scene ? 'on' : '', pair[1]);
      a.href = '?scene=' + k + (cfg.wall ? '&wall=1' : '') + (cfg.money ? '' : '&money=0') + (cfg.wall ? '&rotate=' + cfg.rotate : '');
      a.setAttribute('data-scene', k);
      if (cfg.wall && cfg.rotate) { var pr = el('span', 'prog'); pr.appendChild(el('i')); a.appendChild(pr); }
      a.addEventListener('click', function (e) { e.preventDefault(); go(k); });
      sc.appendChild(a);
    });
    var hl = el('ul', 'health'); hl.id = 'health'; hl.setAttribute('aria-label', '系统体检');
    var clock = el('div', 'clock'), t = el('b', '', '--:--:--'); t.id = 'clock';
    var d = el('span'); d.id = 'cdate';
    var f = el('span'); f.id = 'fresh';
    add(clock, t, d, f);
    return add(bar, brand, v, sc, hl, clock);
  }
  function fillHeader(d) {
    var v = document.getElementById('verdict');
    if (v) {
      v.textContent = '';
      var n = d.verdict.critical;
      v.className = 'verdict ' + (n ? 'bad' : 'ok');
      add(v, mark(n ? 'critical' : 'ok'), document.createTextNode(n ? n + ' 件事要立刻处理' : d.verdict.todo ? '没有紧急的事，' + d.verdict.todo + ' 件待办' : '一切正常'));
    }
    var hl = document.getElementById('health');
    if (hl) {
      hl.textContent = '';
      d.health.forEach(function (h) {
        var li = el('li', h.ok ? '' : 'down');
        li.title = h.note || '';
        add(li, el('span', 'led' + (h.ok ? '' : ' down')), document.createTextNode(h.name + (h.ok ? '' : (h.note ? '：' + h.note : ' 异常'))));
        hl.appendChild(li);
      });
    }
    var cd = document.getElementById('cdate');
    if (cd) cd.textContent = d.at.slice(0, 10) + ' 北京时间';
  }
  function tick() {
    var c = document.getElementById('clock');
    if (c) c.textContent = new Date().toLocaleTimeString('en-GB', { timeZone: 'Asia/Shanghai', hour12: false });
    var f = document.getElementById('fresh');
    if (f) {
      var stale = Date.now() - lastOk > 20000;
      f.className = stale ? 'stale' : '';
      f.textContent = stale ? '连接中断，显示 ' + data.at.slice(11) + ' 的数据' : (cfg.money ? '每 5 秒更新' : '每 5 秒更新，金额已隐藏');
    }
  }

  /* ---------- headline numbers ---------- */
  function kpis(d) {
    var k = d.kpi, box = el('section', 'kpis'); box.setAttribute('aria-label', '关键数字');
    var flag = null;
    if (k.rented_offline) { flag = el('span', 'flag'); add(flag, mark('critical', 15), document.createTextNode(k.rented_offline + ' 台出租中的机器离线')); }
    if (scene === 'business') {
      add(box,
        kpi('本月收款', money(k.month), '', kmeter(pct(k.month, k.last_month)), ctx('上月全月 ', strong(money(k.last_month)), k.last_month ? '，已到 ' + pct(k.month, k.last_month) + '%' : ''), true),
        kpi('今年收款', money(k.year), '', null, ctx('今天 ', strong(money(k.today))), true),
        kpi('累计收款', money(k.all), '', null, ctx('退款已扣除'), true),
        kpi('月经常性收入', money(k.mrr), '', null, ctx(k.mrr_devices + ' 台在租', k.mrr != null && k.mrr_devices ? '，平均每台 ' : '', k.mrr != null && k.mrr_devices ? strong(money(k.mrr / k.mrr_devices)) : null), true),
        kpi('续费率', k.renewal_rate == null ? '—' : String(k.renewal_rate), k.renewal_rate == null ? '' : '%', kmeter(k.renewal_rate), ctx('近 90 天到期的租用里续费的比例')),
        kpi('回本进度', k.payback == null ? '—' : String(k.payback), k.payback == null ? '' : '%', kmeter(k.payback), ctx(k.payback == null ? '填写机器采购成本后计算' : '机器租金 ÷ 采购成本')));
    } else if (scene === 'fleet') {
      add(box,
        kpi('机器总数', String(k.machines), '台', null, ctx(strong(k.free + ' 台'), ' 现货可卖')),
        kpi('出租率', String(pct(k.rented, k.machines)), '%', kmeter(pct(k.rented, k.machines)), ctx(strong(k.rented + ' / ' + k.machines), ' 台已出租')),
        kpi('在线率', String(pct(k.online, k.agents)), '%', kmeter(pct(k.online, k.agents)), flag ? ctx(flag) : ctx(strong(k.online + ' / ' + k.agents), ' 台在线')),
        kpi('平均 CPU', k.avg_cpu == null ? '—' : String(k.avg_cpu), k.avg_cpu == null ? '' : '%', kmeter(k.avg_cpu), ctx('出租中的机器')),
        kpi('高负载', String(k.hot), '台', null, ctx('CPU 80% 以上')),
        kpi('磁盘将满', String(k.disk_full), '台', null, ctx('磁盘用了 85% 以上')));
    } else {
      var last14 = d.daily.slice(-14).map(function (x) { return x.usd || 0; });
      add(box,
        kpi('今日收款', money(k.today), '', hidden(k.today) ? null : spark(last14, C.s1), hidden(k.today) ? ctx(k.today_orders + ' 笔') : ctx(k.today_orders + ' 笔，比 7 日均值 ' + money(k.avg7), delta(k.today, k.avg7)), true),
        kpi('本月收款', money(k.month), '', hidden(k.month) ? null : kmeter(pct(k.month, k.last_month)), hidden(k.month) ? ctx('') : ctx('上月全月 ', strong(money(k.last_month)), k.last_month ? '，已到 ' + pct(k.month, k.last_month) + '%' : ''), true),
        kpi('月经常性收入', money(k.mrr), '', null, hidden(k.mrr) ? ctx(k.mrr_devices + ' 台在租') : ctx(k.mrr_devices + ' 台在租', k.mrr_devices ? '，平均每台 ' : '', k.mrr_devices ? strong(money(k.mrr / k.mrr_devices)) : null), true),
        kpi('出租率', String(pct(k.rented, k.machines)), '%', kmeter(pct(k.rented, k.machines)), ctx(strong(k.rented + ' / ' + k.machines), ' 台已出租')),
        kpi('在线率', String(pct(k.online, k.agents)), '%', kmeter(pct(k.online, k.agents)), flag ? ctx(flag) : ctx(strong(k.online + ' / ' + k.agents), ' 台在线')),
        kpi('续费率', k.renewal_rate == null ? '—' : String(k.renewal_rate), k.renewal_rate == null ? '' : '%', kmeter(k.renewal_rate), ctx('近 90 天到期的租用里续费的比例')));
    }
    return box;
  }

  /* ---------- rack ---------- */
  var STATE = { rent: '出租中，在线', free: '空闲可交付', spare: '备用机', work: '初始化 / 维护 / 待清理', down: '出租中但离线', idle: '空闲但离线' };
  var tip = null;
  function rack(rows, box, legend) {
    box.textContent = ''; legend.textContent = '';
    var counts = {}, most = 0, total = 0;
    rows.forEach(function (r) { most = Math.max(most, r.machines.length); total += r.machines.length; });
    box.classList.toggle('compact', most > (cfg.wall ? 13 : 11) || total > 60);
    if (!total) { box.appendChild(el('div', 'empty2', '还没有机器。到「代理设置」复制安装命令，在 Mac 上运行后会出现在这里。')); return; }
    rows.forEach(function (r) {
      var shelf = el('div', 'shelf'), name = el('span'), macs = el('div', 'macs');
      add(name, el('b', '', r.name), document.createTextNode(r.machines.length + ' 台'));
      r.machines.forEach(function (m) {
        var st = m.state, cls = { rent: '', free: 'free', spare: 'spare', work: 'work', down: 'down', idle: 'idle' }[st];
        counts[st] = (counts[st] || 0) + 1;
        var mac = el(cfg.clickable ? 'a' : 'div', 'mac ' + cls + (m.model === 'Mac Studio' ? ' studio' : ''));
        if (cfg.clickable) mac.href = '/admin/machines/' + m.id;
        mac.setAttribute('aria-label', m.label + '，' + STATE[st]);
        var body = el('div', 'body');
        add(body, el('span', 'pw'));
        if (st === 'rent' && m.cpu != null) { var load = el('span', 'load' + (m.cpu >= 80 ? ' hot' : '')); load.style.width = Math.max(4, m.cpu) + '%'; body.appendChild(load); }
        var tag = st === 'spare' ? '备' : st === 'down' ? '离线' : st === 'work' ? ({ setup: '装机', maintenance: '维护', recycle: '待清' }[m.status] || '') : '';
        if (tag) body.appendChild(el('span', 'tag', tag));
        add(mac, body, el('label', '', m.short));
        if (!cfg.wall) {
          mac.addEventListener('mouseenter', function () {
            if (!tip) { tip = el('div', 'stip'); document.body.appendChild(tip); }
            tip.textContent = '';
            add(tip, el('b', '', m.label), el('span', '', '  ' + m.model + ' ' + m.chip + ' ' + m.mem + 'GB'), el('br'),
                document.createTextNode(STATE[st] + (st === 'down' || st === 'idle' ? (m.seen != null ? '，已 ' + (m.seen < 90 ? m.seen + ' 分钟' : Math.floor(m.seen / 60) + ' 小时') + '没联系' : '') : '')), el('br'));
            if (m.cpu != null) add(tip, el('span', '', 'CPU ' + Math.round(m.cpu) + '%　内存 ' + Math.round(m.memp || 0) + '%　磁盘 ' + Math.round(m.disk || 0) + '%'), el('br'));
            if (m.user) add(tip, el('span', '', '客户 ' + m.user + '，' + (m.ends > 0 ? Math.ceil(m.ends) + ' 天后到期' : '已到期')));
            tip.hidden = false;
            var b = mac.getBoundingClientRect();
            tip.style.left = Math.max(8, Math.min(b.left, window.innerWidth - 300)) + 'px'; tip.style.top = (b.bottom + 6) + 'px';
          });
          mac.addEventListener('mouseleave', function () { if (tip) tip.hidden = true; });
        }
        macs.appendChild(mac);
      });
      add(shelf, name, macs); box.appendChild(shelf);
    });
    [['rent', 'k-rent'], ['down', 'k-down'], ['free', 'k-free'], ['work', 'k-work'], ['idle', 'k-idle']].forEach(function (p) {
      var n = (counts[p[0]] || 0) + (p[0] === 'free' ? (counts.spare || 0) : 0);
      if (!n && (p[0] === 'idle' || p[0] === 'down')) return;
      var s = el('span'); add(s, el('i', p[1]), document.createTextNode(p[0] === 'free' ? '空闲可交付（含备用机）' : STATE[p[0]]), el('b', '', String(n))); legend.appendChild(s);
    });
    var s = el('span'); add(s, el('i', 'k-load'), document.createTextNode('机身底部的横条是 CPU 占用')); legend.appendChild(s);
    if (!box.classList.contains('compact')) {
      var first = box.querySelector('.macs');
      if (first && first.scrollHeight > 100) box.classList.add('compact');
    }
  }

  /* ---------- lists ---------- */
  function todoList(list, ul) {
    ul.textContent = '';
    if (!list.length) { var ok = el('li'); var p = el('div', 'ok'); add(p, mark('ok', 18), document.createTextNode('没有需要处理的事')); ok.appendChild(p); ul.appendChild(ok); return; }
    list.forEach(function (a) {
      var li = el('li', a.lv), inner = li;
      if (cfg.clickable && a.href) { inner = el('a'); inner.href = a.href; li.appendChild(inner); }
      add(inner, mark(a.lv), el('div', 't', a.text), el('div', 'm', a.meta));
      ul.appendChild(li);
    });
  }
  function feed(list, ul) {
    ul.textContent = '';
    list.forEach(function (e) {
      var ic = svg('svg', { viewBox: '0 0 18 18', 'aria-hidden': 'true' });
      if (e.kind === 'pay') { ic.appendChild(svg('circle', { cx: 9, cy: 9, r: 8, fill: C.s1 })); ic.appendChild(svg('path', { d: 'M5.5 9.3l2.4 2.4 4.6-5', fill: 'none', stroke: '#fff', 'stroke-width': 2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' })); }
      else if (e.kind === 'fail') { ic.appendChild(svg('path', { d: 'M9 1.5 17 16H1z', fill: C.serious })); ic.appendChild(svg('path', { d: 'M9 7v4M9 13.4v.3', stroke: '#fff', 'stroke-width': 2, 'stroke-linecap': 'round' })); }
      else if (e.kind === 'ticket') { ic.appendChild(svg('path', { d: 'M2 3h14v9H7l-5 4z', fill: 'none', stroke: C.sub, 'stroke-width': 1.6, 'stroke-linejoin': 'round' })); }
      else { ic.appendChild(svg('rect', { x: 2, y: 5, width: 14, height: 8, rx: 2.5, fill: 'none', stroke: C.sub, 'stroke-width': 1.6 })); ic.appendChild(svg('circle', { cx: 12.5, cy: 9, r: 1.2, fill: C.sub })); }
      ul.appendChild(add(el('li'), el('time', '', e.t), ic, el('span', 'x', e.text), el('span', 'm', e.meta)));
    });
  }
  function stockList(list, ul) {
    ul.textContent = '';
    var HORIZON = 60, ALERT = 14;
    if (!list.length) { ul.appendChild(add(el('li'), el('div', 'note', '还没有机器或订单数据。'))); return; }
    list.forEach(function (r) {
      var li = el('li'), n = el('div', 'n', r.name), bar = el('div', 'b'), fill = el('i'), line = el('u'), v = el('div', 'v');
      n.appendChild(el('small', '', r.mem + 'GB'));
      line.style.left = (ALERT * 100 / HORIZON) + '%';
      if (!r.stock) { fill.style.width = '0'; add(v, mark(r.sold30 ? 'critical' : 'warning', 16), document.createTextNode(r.buy ? '要补 ' + r.buy + ' 台' : '没有现货')); }
      else if (r.days == null) { fill.style.width = '100%'; fill.style.background = C.quiet; add(v, document.createTextNode(r.stock + ' 台'), el('small', '', '近期无新单')); }
      else { fill.style.width = Math.min(100, r.days * 100 / HORIZON) + '%'; if (r.days < ALERT) fill.style.background = C.serious; add(v, document.createTextNode('约 ' + Math.round(r.days) + ' 天'), el('small', '', r.stock + ' 台')); }
      add(bar, fill, line); add(li, n, bar, v); ul.appendChild(li);
    });
    ul.appendChild(el('li')).appendChild(el('div', 'note', '竖线是 ' + ALERT + ' 天的补货提醒线，横条满格为 ' + HORIZON + ' 天'));
  }
  function jobsList(list, ul) {
    ul.textContent = '';
    if (!list.length) { ul.appendChild(add(el('li'), el('span'), el('span', 'sub', '没有排队或失败的任务'))); return; }
    list.forEach(function (j) {
      var mid = el('div'); add(mid, document.createTextNode(j.machine + ' ' + j.kind), el('small', '', [j.reason, j.message].filter(Boolean).join('，')));
      var li = add(el('li'), el('time', '', j.t), mid, el('span', 's ' + j.status, { failed: '失败', queued: '排队', sent: '执行中' }[j.status] || j.status));
      if (cfg.clickable) { li.style.cursor = 'pointer'; li.addEventListener('click', function () { location.href = j.href; }); }
      ul.appendChild(li);
    });
  }

  // On the wall nothing scrolls: list rows that would be cut by the bottom of their panel are left out.
  function trim(ul) {
    if (!ul) return;
    var p = ul.closest('.panel'); if (!p) return;
    var bottom = p.getBoundingClientRect().bottom - 8, items = Array.prototype.slice.call(ul.children);
    for (var i = items.length - 1; i > 0; i--) { if (items[i].getBoundingClientRect().bottom > bottom) ul.removeChild(items[i]); else break; }
  }

  /* ---------- charts ---------- */
  function axis(extra) {
    var a = { axisLine: { lineStyle: { color: C.line } }, axisTick: { show: false }, axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM }, splitLine: { lineStyle: { color: C.soft } } };
    for (var k in extra) a[k] = extra[k];
    return a;
  }
  function tipStyle(type) {
    return { trigger: 'axis', backgroundColor: C.panel, borderColor: C.line, borderWidth: 1, padding: [8, 12], textStyle: { color: C.ink, fontSize: 13 },
             axisPointer: type === 'line' ? { type: 'line', lineStyle: { color: C.sub, width: 1 } } : { type: 'shadow', shadowStyle: { color: 'rgba(127,127,127,.08)' } } };
  }
  var GRID = { left: 8, right: 14, top: 26, bottom: 4, containLabel: true };
  function usdAxis(v) { v = v / 100; return v >= 1000 ? '$' + (v / 1000) + 'k' : '$' + v; }
  function usd(v) { return v == null ? '—' : '$' + Math.round(v / 100).toLocaleString('en-US'); }
  function chart(id, option) {
    var box = document.getElementById('ch-' + id);
    if (!box) return;
    var c = charts[id];
    if (!c) { c = charts[id] = echarts.init(box, null, { renderer: 'canvas' }); }
    option.animationDuration = 400; option.textStyle = { fontFamily: NUM };
    c.setOption(option, { notMerge: true, lazyUpdate: true });
  }
  function noMoney(id) {
    var box = document.getElementById('ch-' + id);
    if (box && !box.getAttribute('data-hid')) { box.setAttribute('data-hid', '1'); box.className = 'empty2'; box.textContent = '金额已隐藏'; }
  }
  function moneyChart(id, d, fn) { if (!d.money) noMoney(id); else fn(); }

  var CH = {
    daily: function (d) {
      moneyChart('daily', d, function () {
        var mean = d.daily.map(function (_, i) { var w = d.daily.slice(Math.max(0, i - 6), i + 1); return Math.round(w.reduce(function (s, x) { return s + x.usd; }, 0) / w.length); });
        chart('daily', { grid: GRID, tooltip: tipStyle(),
          xAxis: axis({ type: 'category', data: d.daily.map(function (x) { return x.d; }), axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM, interval: 6 } }),
          yAxis: axis({ type: 'value', splitNumber: 3, axisLine: { show: false }, axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM, formatter: usdAxis } }),
          series: [{ name: '当日收款', type: 'bar', barMaxWidth: 10, itemStyle: { color: C.s1, borderRadius: [3, 3, 0, 0] }, data: d.daily.map(function (x) { return x.usd; }), tooltip: { valueFormatter: usd } },
                   { name: '7 日均线', type: 'line', data: mean, symbol: 'none', lineStyle: { color: C.sub, width: 2, type: [5, 4] }, tooltip: { valueFormatter: usd } }] });
      });
    },
    monthly: function (d) {
      moneyChart('monthly', d, function () {
        // Three parts of every month, stacked: machine rent, AI subscriptions, card sales. The total is written over the
        // best month and the current one, on whichever part is on top.
        var sum = function (m) { return m.rent + m.ai + (m.cards || 0); };
        var hasCards = d.monthly.some(function (m) { return (m.cards || 0) > 0; });
        var peak = 0; d.monthly.forEach(function (m, i) { if (sum(m) > sum(d.monthly[peak])) peak = i; });
        var top = function (key) { return function (m, i) { var v = m[key] || 0; return (i === peak || i === d.monthly.length - 1) ? { value: v, label: { show: true, position: 'top', formatter: usd(sum(m)), color: C.ink, fontSize: 13, fontWeight: 600, fontFamily: NUM } } : v; }; };
        var plain = function (key) { return function (m) { return m[key] || 0; }; };
        chart('monthly', { grid: GRID, tooltip: tipStyle(),
          xAxis: axis({ type: 'category', data: d.monthly.map(function (m) { return m.label; }) }),
          yAxis: axis({ type: 'value', splitNumber: 3, axisLine: { show: false }, axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM, formatter: usdAxis } }),
          series: [{ name: '机器租金', type: 'bar', stack: 'm', barMaxWidth: 24, itemStyle: { color: C.s1, borderColor: C.panel, borderWidth: 1 }, data: d.monthly.map(plain('rent')), tooltip: { valueFormatter: usd } },
                   { name: 'AI 订阅', type: 'bar', stack: 'm', barMaxWidth: 24, itemStyle: { color: C.s2, borderColor: C.panel, borderWidth: 1, borderRadius: hasCards ? 0 : [4, 4, 0, 0] }, tooltip: { valueFormatter: usd }, data: d.monthly.map(hasCards ? plain('ai') : top('ai')) }]
            .concat(hasCards ? [{ name: '点卡', type: 'bar', stack: 'm', barMaxWidth: 24, itemStyle: { color: C.s3, borderColor: C.panel, borderWidth: 1, borderRadius: [4, 4, 0, 0] }, tooltip: { valueFormatter: usd }, data: d.monthly.map(top('cards')) }] : []) });
      });
    },
    expiring: function (d) {
      chart('expiring', { grid: GRID, tooltip: tipStyle(),
        xAxis: axis({ type: 'category', data: d.expiring.map(function (x) { return x.d; }), axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM, interval: 6 } }),
        yAxis: axis({ type: 'value', minInterval: 1, min: 0, max: function (v) { return Math.max(4, v.max + 1); }, axisLine: { show: false } }),
        series: [{ name: '手动续费', type: 'bar', stack: 'e', barMaxWidth: 8, itemStyle: { color: C.s1, borderColor: C.panel, borderWidth: 1 }, data: d.expiring.map(function (x) { return x.manual; }) },
                 { name: '自动续费', type: 'bar', stack: 'e', barMaxWidth: 8, itemStyle: { color: C.quiet, borderColor: C.panel, borderWidth: 1, borderRadius: [3, 3, 0, 0] }, data: d.expiring.map(function (x) { return x.auto; }) }] });
    },
    load: function (d) {
      var end = function (p) { return Math.round(p.value) + '%'; };
      chart('load', { grid: { left: 8, right: 46, top: 26, bottom: 4, containLabel: true }, tooltip: Object.assign(tipStyle('line'), { valueFormatter: function (v) { return v + '%'; } }),
        xAxis: axis({ type: 'category', boundaryGap: false, data: d.load.map(function (x) { return x.t; }), axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM, interval: 11, showMaxLabel: true } }),
        yAxis: axis({ type: 'value', min: 0, max: 100, interval: 25, axisLine: { show: false }, axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM, formatter: '{value}%' } }),
        series: [{ name: '平均', type: 'line', data: d.load.map(function (x) { return x.avg; }), symbol: 'none', smooth: .25, lineStyle: { color: C.s1, width: 2 }, itemStyle: { color: C.s1 },
                   areaStyle: { color: C.s1, opacity: .12 }, markArea: { silent: true, itemStyle: { color: C.serious, opacity: .1 }, data: [[{ yAxis: 80 }, { yAxis: 100 }]] },
                   endLabel: { show: true, formatter: end, color: C.ink, fontWeight: 600, fontSize: 13, fontFamily: NUM } },
                 { name: '单台最高', type: 'line', data: d.load.map(function (x) { return x.max; }), symbol: 'none', smooth: .25, lineStyle: { color: C.s2, width: 2 }, itemStyle: { color: C.s2 },
                   endLabel: { show: true, formatter: end, color: C.ink, fontWeight: 600, fontSize: 13, fontFamily: NUM } }] });
    },
    heat: function (d) {
      var h = d.heat;
      chart('heat', { grid: { left: 8, right: 8, top: 8, bottom: 40, containLabel: true },
        tooltip: { backgroundColor: C.panel, borderColor: C.line, textStyle: { color: C.ink, fontSize: 13 }, formatter: function (p) { return h.machines[p.value[1]] + '  ' + h.hours[p.value[0]] + ':00<br>平均 CPU ' + p.value[2] + '%'; } },
        xAxis: axis({ type: 'category', data: h.hours, splitArea: { show: false }, axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM, interval: 2 } }),
        yAxis: axis({ type: 'category', data: h.machines, axisLabel: { color: C.sub, fontSize: 11, fontFamily: NUM, interval: Math.max(0, Math.ceil(h.machines.length / (cfg.wall ? 16 : 24)) - 1) }, inverse: true }),
        visualMap: { min: 0, max: 100, calculable: false, orient: 'horizontal', left: 'center', bottom: 0, itemWidth: 12, itemHeight: 160, text: ['100%', '0%'],
                     textStyle: { color: C.sub, fontFamily: NUM }, inRange: { color: [C.raise, '#9cc8f5', C.s1, C.serious] } },
        series: [{ type: 'heatmap', data: h.cells, itemStyle: { borderColor: C.panel, borderWidth: 1 }, emphasis: { itemStyle: { borderColor: C.ink, borderWidth: 1 } } }] });
    },
    specs: function (d) {
      var names = d.specs.map(function (s) { return s.name; }), keys = [['rent', '出租中', C.s1], ['down', '出租中但离线', C.critical], ['free', '空闲', C.s2], ['spare', '备用机', C.quiet], ['work', '装机/维护/待清', C.warning], ['idle', '空闲但离线', C.raise]];
      chart('specs', { grid: { left: 8, right: 18, top: 30, bottom: 4, containLabel: true }, tooltip: tipStyle(),
        legend: { top: 0, right: 0, itemWidth: 10, itemHeight: 10, textStyle: { color: C.sub, fontSize: 12 } },
        xAxis: axis({ type: 'value', minInterval: 1 }), yAxis: axis({ type: 'category', data: names, inverse: true, axisLabel: { color: C.sub, fontSize: 12 } }),
        series: keys.map(function (k) { return { name: k[1], type: 'bar', stack: 's', barMaxWidth: 16, itemStyle: { color: k[2], borderColor: C.panel, borderWidth: 1 }, data: d.specs.map(function (s) { return s[k[0]] || 0; }) }; }) });
    },
    composition: function (d) { CH.monthly(Object.assign({}, d)); },
    newrenew: function (d) {
      moneyChart('newrenew', d, function () {
        chart('newrenew', { grid: GRID, tooltip: tipStyle(),
          xAxis: axis({ type: 'category', data: d.monthly.map(function (m) { return m.label; }) }),
          yAxis: axis({ type: 'value', splitNumber: 3, axisLine: { show: false }, axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM, formatter: usdAxis } }),
          series: [{ name: '新租', type: 'bar', barMaxWidth: 14, itemStyle: { color: C.s1, borderRadius: [3, 3, 0, 0] }, data: d.monthly.map(function (m) { return m['new']; }), tooltip: { valueFormatter: usd } },
                   { name: '续费', type: 'bar', barMaxWidth: 14, itemStyle: { color: C.s2, borderRadius: [3, 3, 0, 0] }, data: d.monthly.map(function (m) { return m.renew; }), tooltip: { valueFormatter: usd } }] });
      });
    },
    renewal: function (d) {
      chart('renewal', { grid: { left: 8, right: 30, top: 26, bottom: 4, containLabel: true }, tooltip: Object.assign(tipStyle('line'), { valueFormatter: function (v) { return v == null ? '无数据' : v + '%'; } }),
        xAxis: axis({ type: 'category', boundaryGap: false, data: d.renewal.map(function (x) { return x.label; }) }),
        yAxis: axis({ type: 'value', min: 0, max: 100, interval: 25, axisLine: { show: false }, axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM, formatter: '{value}%' } }),
        series: [{ name: '续费率', type: 'line', data: d.renewal.map(function (x) { return x.rate; }), connectNulls: true, symbolSize: 8, lineStyle: { color: C.s1, width: 2 }, itemStyle: { color: C.s1, borderColor: C.panel, borderWidth: 2 },
                   label: { show: true, formatter: function (p) { return p.value == null ? '' : p.value + '%'; }, color: C.ink, fontFamily: NUM, fontSize: 12, fontWeight: 600 } }] });
    },
    payback: function (d) {
      var list = d.payback.filter(function (x) { return x.pct != null; });
      if (!list.length) { var b = document.getElementById('ch-payback'); if (b) { b.className = 'empty2'; b.textContent = '在机器页面填写采购成本后计算'; } return; }
      chart('payback', { grid: { left: 8, right: 46, top: 10, bottom: 4, containLabel: true }, tooltip: Object.assign(tipStyle(), { valueFormatter: function (v) { return v + '%'; } }),
        xAxis: axis({ type: 'value', min: 0, max: function (v) { return Math.max(120, Math.ceil(v.max / 20) * 20); }, axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM, formatter: '{value}%' } }),
        yAxis: axis({ type: 'category', data: list.map(function (x) { return x.name; }), inverse: true, axisLabel: { color: C.sub, fontSize: 12 } }),
        series: [{ name: '回本进度', type: 'bar', barMaxWidth: 14, data: list.map(function (x) { return { value: x.pct, itemStyle: { color: x.pct >= 100 ? C.good : C.s1, borderRadius: [0, 3, 3, 0] } }; }),
                   label: { show: true, position: 'right', formatter: '{c}%', color: C.ink, fontFamily: NUM, fontSize: 12, fontWeight: 600 },
                   markLine: { silent: true, symbol: 'none', lineStyle: { color: C.sub, type: [4, 4] }, label: { formatter: '回本线', position: 'insideEndTop', color: C.sub, fontSize: 11 }, data: [{ xAxis: 100 }] } }] });
    },
    pay: function (d) {
      moneyChart('pay', d, function () {
        chart('pay', { grid: { left: 8, right: 60, top: 10, bottom: 4, containLabel: true }, tooltip: Object.assign(tipStyle(), { valueFormatter: usd }),
          xAxis: axis({ type: 'value', axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM, formatter: usdAxis } }),
          yAxis: axis({ type: 'category', data: d.pay.map(function (x) { return x.name; }), inverse: true, axisLabel: { color: C.sub, fontSize: 13 } }),
          series: [{ name: '收款', type: 'bar', barMaxWidth: 16, itemStyle: { color: C.s1, borderRadius: [0, 3, 3, 0] }, data: d.pay.map(function (x) { return x.amount; }),
                     label: { show: true, position: 'right', formatter: function (p) { return usd(p.value); }, color: C.ink, fontFamily: NUM, fontSize: 12, fontWeight: 600 } }] });
      });
    }
  };

  /* ---------- scenes ---------- */
  function build(d) {
    Object.keys(charts).forEach(function (k) { charts[k].dispose(); delete charts[k]; });
    rackKey = '';
    root.textContent = '';
    if (cfg.mode === 'rack') {          // the fleet page: only the drawing
      var rk0 = el('div', 'rack'); rk0.id = 'rack'; var rl0 = el('div', 'rlegend'); rl0.id = 'rlegend';
      add(root, rk0, rl0); built = scene; fill(d); return;
    }
    if (cfg.mode !== 'shell') root.appendChild(header());
    root.appendChild(kpis(d));
    var g = el('div', 'sgrid L-' + scene);
    if (scene === 'overview') {
      var c1 = el('div', 'scol c1'), c2 = el('div', 'scol c2'), c3 = el('div', 'scol c3');
      var p1 = panel('', '近 30 天每日收款', '美元', [['当日收款', C.s1], ['7 日均线', C.sub, true]]); chartBox(p1, 'daily');
      var p2 = panel('', '近 12 个月收款', '美元', [['机器租金', C.s1], ['AI 订阅', C.s2], ['点卡', C.s3]]); chartBox(p2, 'monthly');
      var p3 = panel('', '现货还能卖几天'); var sl = el('ul', 'stockl'); sl.id = 'stock'; p3.appendChild(sl);
      add(c1, p1, p2, p3);
      var hero = panel('hero', '机柜态势', ''); hero.querySelector('h2 small') || hero.querySelector('h2').appendChild(el('small'));
      hero.querySelector('h2 small').id = 'hero-sub';
      var rk = el('div', 'rack'); rk.id = 'rack'; var rl = el('div', 'rlegend'); rl.id = 'rlegend'; add(hero, rk, rl);
      var pair = el('div', 'pair');
      var p4 = panel('', '出租中机器的 CPU 负载', '过去 24 小时', [['平均', C.s1], ['单台最高', C.s2], ['高负载区', C.serious]]); chartBox(p4, 'load');
      var p5 = panel('', '未来 30 天到期', '台', [['手动续费', C.s1], ['自动续费', C.quiet]]); chartBox(p5, 'expiring');
      add(pair, p4, p5); add(c2, hero, pair);
      var p6 = panel('', '需要处理'); var em = el('em'); em.id = 'todo-n'; p6.querySelector('h2').appendChild(em); var tl = el('ul', 'todo2'); tl.id = 'todo'; p6.appendChild(tl);
      var p7 = panel('', '实时动态'); var fl = el('ul', 'feed'); fl.id = 'feed'; p7.appendChild(fl);
      add(c3, p6, p7);
      add(g, c1, c2, c3);
    } else if (scene === 'fleet') {
      var heroF = panel('hero', '机柜态势', ''); heroF.querySelector('h2').appendChild(el('small')).id = 'hero-sub';
      var rkF = el('div', 'rack'); rkF.id = 'rack'; var rlF = el('div', 'rlegend'); rlF.id = 'rlegend'; add(heroF, rkF, rlF);
      var right = el('div', 'scol');
      var pj = panel('', '任务队列', '排队、执行中和 24 小时内失败的'); var jl = el('ul', 'jobs'); jl.id = 'jobs'; pj.appendChild(jl);
      var pt = panel('', '机器相关的待办'); var tl2 = el('ul', 'todo2'); tl2.id = 'todo'; pt.appendChild(tl2);
      add(right, pt, pj);
      var ph = panel('heat', '出租中机器每小时的平均 CPU', '过去 24 小时'); chartBox(ph, 'heat');
      var ps = panel('', '各配置的机器状态', '台'); chartBox(ps, 'specs');
      add(g, heroF, right, ph, ps);
    } else {
      var b1 = panel('wide', '近 12 个月收款构成', '美元', [['机器租金', C.s1], ['AI 订阅', C.s2], ['点卡', C.s3]]); chartBox(b1, 'monthly');
      var b2 = panel('', '续费率', '按月'); chartBox(b2, 'renewal');
      var b3 = panel('wide', '新租和续费', '美元，按月', [['新租', C.s1], ['续费', C.s2]]); chartBox(b3, 'newrenew');
      var b4 = panel('', '各机型回本进度', '机器租金 ÷ 采购成本'); chartBox(b4, 'payback');
      var b5 = panel('', '收款方式', '近 90 天，含充值'); chartBox(b5, 'pay');
      var b6 = panel('wide', '近 30 天每日收款', '美元', [['当日收款', C.s1], ['7 日均线', C.sub, true]]); chartBox(b6, 'daily');
      add(g, b1, b2, b3, b4, b5, b6);
    }
    root.appendChild(g);
    built = scene;
    fill(d);
  }

  function fill(d) {
    data = d;
    if (cfg.mode === 'rack') { var r0 = document.getElementById('rack'), k0 = JSON.stringify(d.rows); if (k0 !== rackKey) { rackKey = k0; rack(d.rows, r0, document.getElementById('rlegend')); } return; }
    fillHeader(d);
    var oldK = root.querySelector('.kpis');
    if (oldK) root.replaceChild(kpis(d), oldK);
    var rk = document.getElementById('rack');
    if (rk && d.rows) {
      var key = JSON.stringify(d.rows);
      if (key !== rackKey) { rackKey = key; rack(d.rows, rk, document.getElementById('rlegend')); }
      var n = 0; d.rows.forEach(function (r) { n += r.machines.length; });
      var hs = document.getElementById('hero-sub');
      if (hs) hs.textContent = d.rows.length + ' 排 ' + n + ' 台' + (cfg.clickable ? '，鼠标停在机器上看详情，点击进入机器页' : '');
    }
    var td = document.getElementById('todo');
    if (td) todoList(d.todo || [], td);
    var tn = document.getElementById('todo-n');
    if (tn) tn.textContent = d.verdict.todo;
    var fe = document.getElementById('feed'); if (fe && d.events) feed(d.events, fe);
    var st = document.getElementById('stock'); if (st && d.stock) stockList(d.stock, st);
    var jb = document.getElementById('jobs'); if (jb && d.jobs) jobsList(d.jobs, jb);
    if (cfg.wall) ['todo', 'feed', 'jobs'].forEach(function (id) { trim(document.getElementById(id)); });
    if (scene === 'overview') { CH.daily(d); CH.monthly(d); CH.load(d); CH.expiring(d); }
    else if (scene === 'fleet') { CH.heat(d); CH.specs(d); }
    else { CH.monthly(d); CH.renewal(d); CH.newrenew(d); CH.payback(d); CH.pay(d); CH.daily(d); }
    tick();
  }

  /* ---------- data, scene changes, wall ---------- */
  var busy = false;
  function load(sc, then) {
    if (busy) return;
    busy = true;
    fetch(cfg.api + '?scene=' + encodeURIComponent(sc) + (cfg.money ? '' : '&money=0'), { credentials: 'same-origin', headers: { Accept: 'application/json' }, cache: 'no-store' })
      .then(function (r) { if (r.redirected || r.status === 401 || r.status === 303) { location.reload(); return null; } return r.ok ? r.json() : null; })
      .then(function (d) { busy = false; if (d && (d.kpi || d.rows)) { lastOk = Date.now(); then(d); } tick(); }, function () { busy = false; tick(); });
  }
  function go(sc) {
    if (sc === scene) return;
    scene = sc;
    $$('.scenes a').forEach(function (a) { a.classList.toggle('on', a.getAttribute('data-scene') === sc); });
    if (cfg.mode === 'shell') { $$('[data-scene-tab]').forEach(function (a) { a.classList.toggle('on', a.getAttribute('data-scene-tab') === sc); }); }
    try { history.replaceState(null, '', location.pathname + '?scene=' + sc + (cfg.wall ? '&wall=1&rotate=' + cfg.rotate : '') + (cfg.money ? '' : '&money=0')); } catch (e) {}
    load(sc, function (d) { build(d); });
    rotStart = Date.now();
  }
  function $$(s) { return Array.prototype.slice.call(document.querySelectorAll(s)); }
  $$('[data-scene-tab]').forEach(function (a) { a.addEventListener('click', function (e) { e.preventDefault(); go(a.getAttribute('data-scene-tab')); }); });

  function fit() {
    if (!cfg.wall) return;
    var s = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
    root.style.transform = 'translate(' + Math.max(0, (window.innerWidth - 1920 * s) / 2) + 'px,' + Math.max(0, (window.innerHeight - 1080 * s) / 2) + 'px) scale(' + s + ')';
  }
  var rotStart = Date.now(), order = cfg.scenes.map(function (p) { return p[0]; });
  if (cfg.wall) {
    document.body.classList.add('wall-body');
    window.addEventListener('resize', fit);
    var idle;
    document.addEventListener('mousemove', function () { document.body.classList.add('pointer'); clearTimeout(idle); idle = setTimeout(function () { document.body.classList.remove('pointer'); }, 3000); });
  }
  window.addEventListener('resize', function () { Object.keys(charts).forEach(function (k) { charts[k].resize(); }); });

  build(data);
  fit();
  if (cfg.wall) Object.keys(charts).forEach(function (k) { charts[k].resize(); });
  setInterval(function () { if (!document.hidden) load(scene, function (d) { if (built === scene) fill(d); else build(d); }); }, cfg.mode === 'rack' ? 15000 : 5000);
  setInterval(function () {
    tick();
    if (cfg.wall && cfg.rotate) {
      var p = (Date.now() - rotStart) / (cfg.rotate * 1000);
      var bar = document.querySelector('.scenes a.on .prog i'); if (bar) bar.style.width = Math.min(100, p * 100) + '%';
      $$('.scenes a:not(.on) .prog i').forEach(function (i) { i.style.width = '0'; });
      if (p >= 1) go(order[(order.indexOf(scene) + 1) % order.length]);
    }
  }, 1000);
})();
