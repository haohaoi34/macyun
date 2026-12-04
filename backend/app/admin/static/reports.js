// 报表导出: keep the download links in step with the chosen dates.
(function () {
  var since = document.getElementById('since'), until = document.getElementById('until');
  if (!since || !until) return;
  function update() {
    var links = document.querySelectorAll('a[data-report]');
    for (var i = 0; i < links.length; i++) {
      links[i].href = '/admin/reports/' + links[i].getAttribute('data-report') + '.csv?since=' + encodeURIComponent(since.value) + '&until=' + encodeURIComponent(until.value);
    }
  }
  since.addEventListener('change', update);
  until.addEventListener('change', update);
  document.getElementById('range').addEventListener('submit', function (e) { e.preventDefault(); });
})();
