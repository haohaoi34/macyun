/* Back office: confirmation before destructive actions (no inline scripts, so the page can use a strict CSP). */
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
    document.querySelectorAll('input[name="id"]').forEach(function (c) { c.checked = t.checked; c.closest('tr').classList.toggle('sel', t.checked); });
  } else if (t && t.name === 'id') {
    t.closest('tr').classList.toggle('sel', t.checked);
  }
});
document.addEventListener('submit', function (e) {
  var f = e.target;
  if (!f || f.id !== 'batch') return;
  var sel = f.querySelector('select[name="action"]');
  var n = document.querySelectorAll('input[name="id"]:checked').length;
  if (!sel || !sel.value || !n) return;
  var label = sel.options[sel.selectedIndex].text;
  var warn = sel.value === 'shutdown' ? '\n\n关机后只能到现场按电源键开机！' : sel.value === 'setup' ? '\n\n会重新创建客户账户并更换所有连接信息。' :
             sel.value === 'lock' ? '\n\n客户将无法远程连接。' : '';
  if (!window.confirm('对选中的 ' + n + ' 台机器执行「' + label + '」？' + warn)) e.preventDefault();
});
