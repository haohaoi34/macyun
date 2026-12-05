/* Charts on ordinary back-office pages (the operations screen has its own, screen.js).
   <div data-chart="revenue12" data-src="island-id"> reads <script type="application/json" id="island-id">;
   <div data-chart="machine" data-machine="7" data-range="24h"> fetches /admin/api/machines/7/metrics. */
(function () {
  'use strict';
  if (typeof echarts === 'undefined') return;
  var NUM = '"Barlow SC", "PingFang SC", "Microsoft YaHei", sans-serif';
  var s = getComputedStyle(document.documentElement), v = function (n) { return s.getPropertyValue(n).trim(); };
  var C = { ink: v('--ink'), sub: v('--sub'), line: v('--line'), soft: v('--line-soft'), panel: v('--panel'), s1: v('--accent'), s2: v('--s2'), s3: v('--s3'),
            quiet: v('--quiet'), good: v('--good'), warning: v('--warning'), serious: v('--serious'), critical: v('--critical'), raise: v('--raise') };
  var all = [];
  function axis(extra) {
    var a = { axisLine: { lineStyle: { color: C.line } }, axisTick: { show: false }, axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM }, splitLine: { lineStyle: { color: C.soft } } };
    for (var k in extra) a[k] = extra[k];
    return a;
  }
  function tip(kind, fmt) {
    var t = { trigger: 'axis', backgroundColor: C.panel, borderColor: C.line, borderWidth: 1, padding: [8, 12], textStyle: { color: C.ink, fontSize: 13 },
              axisPointer: kind === 'line' ? { type: 'line', lineStyle: { color: C.sub, width: 1 } } : { type: 'shadow', shadowStyle: { color: 'rgba(127,127,127,.08)' } } };
    if (fmt) t.valueFormatter = fmt;
    return t;
  }
  function init(el) { var c = echarts.init(el, null, { renderer: 'canvas' }); all.push(c); return c; }
  function island(el) { var id = el.getAttribute('data-src'), n = id && document.getElementById(id); return n ? JSON.parse(n.textContent) : null; }
  var usd = function (c) { return c == null ? '—' : '$' + Math.round(c / 100).toLocaleString('en-US'); };
  var usdAxis = function (c) { c = c / 100; return c >= 1000 ? '$' + c / 1000 + 'k' : '$' + c; };
  function rate(bps) {
    if (bps == null) return '—';
    var x = bps * 8, u = ['bps', 'Kbps', 'Mbps', 'Gbps'], i = 0;
    while (x >= 1000 && i < 3) { x /= 1000; i++; }
    return (x >= 100 || i === 0 ? Math.round(x) : x.toFixed(1)) + ' ' + u[i];
  }

  var DRAW = {
    revenue12: function (el) {
      var d = island(el); if (!d) return;
      var peak = 0; d.forEach(function (m, i) { if (m.total > d[peak].total) peak = i; });
      // Machine rent, AI subscriptions and card sales, stacked; the month's total is written on whichever part is on top.
      var hasCards = d.some(function (m) { return (m.cards || 0) > 0; });
      var top = function (key) { return function (m, i) { var v = m[key] || 0; return i === peak || i === d.length - 1 ? { value: v, label: { show: true, position: 'top', formatter: usd(m.total), color: C.ink, fontWeight: 600, fontFamily: NUM } } : v; }; };
      init(el).setOption({ grid: { left: 8, right: 14, top: 28, bottom: 4, containLabel: true }, tooltip: tip('bar', usd), textStyle: { fontFamily: NUM },
        xAxis: axis({ type: 'category', data: d.map(function (m) { return m.year + '年' + m.label; }), axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM, formatter: function (x) { return x.split('年')[1]; } } }),
        yAxis: axis({ type: 'value', splitNumber: 4, axisLine: { show: false }, axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM, formatter: usdAxis } }),
        series: [{ name: '机器租金', type: 'bar', stack: 'm', barMaxWidth: 28, itemStyle: { color: C.s1, borderColor: C.panel, borderWidth: 1 }, data: d.map(function (m) { return m.rent; }) },
                 { name: 'AI 订阅', type: 'bar', stack: 'm', barMaxWidth: 28, itemStyle: { color: C.s2, borderColor: C.panel, borderWidth: 1, borderRadius: hasCards ? 0 : [4, 4, 0, 0] },
                   data: d.map(hasCards ? function (m) { return m.ai; } : top('ai')) }]
          .concat(hasCards ? [{ name: '点卡', type: 'bar', stack: 'm', barMaxWidth: 28, itemStyle: { color: C.s3, borderColor: C.panel, borderWidth: 1, borderRadius: [4, 4, 0, 0] }, data: d.map(top('cards')) }] : []) });
    },
    machine: function (el) {
      var mid = el.getAttribute('data-machine'), range = el.getAttribute('data-range') || '24h';
      var use = init(el.querySelector('[data-part=use]')), net = init(el.querySelector('[data-part=net]')), disk = init(el.querySelector('[data-part=disk]'));
      echarts.connect([use, net, disk]);
      var note = el.querySelector('[data-part=note]');
      function load(r) {
        range = r;
        Array.prototype.forEach.call(document.querySelectorAll('[data-range-tab]'), function (a) { a.classList.toggle('on', a.getAttribute('data-range-tab') === r); });
        fetch('/admin/api/machines/' + mid + '/metrics?range=' + r, { credentials: 'same-origin', headers: { Accept: 'application/json' } })
          .then(function (x) { return x.json(); }).then(function (d) { draw(d); });
      }
      function draw(d) {
        var pts = d.points, col = function (i) { return pts.map(function (p) { return [p[0], p[i]]; }); };
        var gaps = d.gaps.map(function (g) { return [{ xAxis: g[0] }, { xAxis: g[1] }]; });
        var marks = d.jobs.map(function (j) {
          return { xAxis: j.t, lineStyle: { color: j.status === 'failed' ? C.critical : C.sub, type: [3, 3], width: 1 },
                   label: { show: false }, name: j.kind + (j.status === 'failed' ? '（失败）' : '') + (j.reason ? ' · ' + j.reason : '') };
        });
        var x = { type: 'time', min: d.since, max: d.until, axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM, hideOverlap: true }, axisLine: { lineStyle: { color: C.line } }, splitLine: { show: false } };
        var pctAxis = axis({ type: 'value', min: 0, max: 100, interval: 25, axisLine: { show: false }, axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM, formatter: '{value}%' } });
        var area = { silent: true, itemStyle: { color: C.critical, opacity: .1 }, label: { show: false }, data: gaps };
        var line = function (name, data, colour, extra) {
          var s0 = { name: name, type: 'line', data: data, symbol: 'none', connectNulls: false, lineStyle: { color: colour, width: 1.6 }, itemStyle: { color: colour }, sampling: 'lttb' };
          for (var k in extra) s0[k] = extra[k];
          return s0;
        };
        var grid = { left: 8, right: 16, top: 30, bottom: 4, containLabel: true }, lg = { top: 0, right: 0, itemWidth: 12, itemHeight: 8, textStyle: { color: C.sub, fontSize: 12 } };
        use.setOption({ grid: grid, legend: lg, tooltip: tip('line', function (v) { return v == null ? '—' : v + '%'; }), xAxis: x, yAxis: pctAxis, textStyle: { fontFamily: NUM },
          series: [line('CPU', col(1), C.s1, { markArea: area, markLine: { silent: false, symbol: 'none', data: marks, tooltip: { formatter: function (p) { return p.name; } } } }),
                   line('单分钟最高 CPU', col(2), C.s1, { lineStyle: { color: C.s1, width: 1, opacity: .35, type: [2, 3] } }),
                   line('内存', col(3), C.s2), line('GPU', col(5), C.warning)] }, true);
        net.setOption({ grid: grid, legend: lg, tooltip: tip('line', rate), xAxis: x, textStyle: { fontFamily: NUM },
          yAxis: axis({ type: 'value', splitNumber: 3, axisLine: { show: false }, axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM, formatter: rate } }),
          series: [line('下行', col(6), C.s1, { markArea: area, areaStyle: { color: C.s1, opacity: .1 } }), line('上行', col(7), C.s2)] }, true);
        disk.setOption({ grid: grid, legend: lg, tooltip: tip('line', function (v) { return v == null ? '—' : v + '%'; }), xAxis: x, yAxis: pctAxis, textStyle: { fontFamily: NUM },
          series: [line('磁盘', col(4), C.quiet, { markArea: area, markLine: { silent: true, symbol: 'none', lineStyle: { color: C.serious, type: [4, 4] }, label: { formatter: '85%', color: C.sub, fontSize: 11 }, data: [{ yAxis: 85 }] } })] }, true);
        if (note) note.textContent = pts.length ? ('共 ' + pts.length + ' 个点；红色区域是没有上报的时段，竖虚线是机器任务（红色为失败），鼠标停在线上查看。' +
          (r30(d.range) ? '30 天和 90 天用每小时的汇总数据。' : '')) : '这段时间没有数据。';
      }
      var r30 = function (r) { return r === '30d' || r === '90d'; };
      Array.prototype.forEach.call(document.querySelectorAll('[data-range-tab]'), function (a) {
        a.addEventListener('click', function (e) { e.preventDefault(); load(a.getAttribute('data-range-tab')); try { history.replaceState(null, '', '?range=' + a.getAttribute('data-range-tab') + '#monitor'); } catch (err) {} });
      });
      load(range);
    },
    bars: function (el) {
      // horizontal bars: [{name, value, note}] with an optional reference line (data-ref) and unit (data-unit)
      var d = island(el); if (!d) return;
      var unit = el.getAttribute('data-unit') || '', ref = parseFloat(el.getAttribute('data-ref'));
      init(el).setOption({ grid: { left: 8, right: 64, top: isNaN(ref) ? 6 : 24, bottom: 4, containLabel: true }, tooltip: tip('bar', function (x) { return x + unit; }), textStyle: { fontFamily: NUM },
        xAxis: axis({ type: 'value', min: 0, max: function (v) { return isNaN(ref) ? null : Math.max(v.max, ref * 2); }, minInterval: 1,
                      axisLabel: { color: C.sub, fontSize: 12, fontFamily: NUM, formatter: '{value}' + unit } }),
        yAxis: axis({ type: 'category', inverse: true, data: d.map(function (x) { return x.name; }), axisLabel: { color: C.sub, fontSize: 12 } }),
        series: [{ type: 'bar', barMaxWidth: 14, data: d.map(function (x) { return { value: x.value, itemStyle: { color: x.warn ? C.serious : C.s1, borderRadius: [0, 3, 3, 0] } }; }),
                   label: { show: true, position: 'right', formatter: function (p) { return d[p.dataIndex].label || (p.value + unit); }, color: C.ink, fontFamily: NUM, fontSize: 12, fontWeight: 600 },
                   markLine: isNaN(ref) ? undefined : { silent: true, symbol: 'none', lineStyle: { color: C.sub, type: [4, 4] }, label: { position: 'start', color: C.sub, fontSize: 11, formatter: el.getAttribute('data-ref-label') || '' }, data: [{ xAxis: ref }] } }] });
    }
  };
  Array.prototype.forEach.call(document.querySelectorAll('[data-chart]'), function (el) {
    var f = DRAW[el.getAttribute('data-chart')];
    if (f) f(el);
  });
  window.addEventListener('resize', function () { all.forEach(function (c) { c.resize(); }); });
})();
