/* Back office: confirmation before destructive actions (no inline scripts, so the page can use a strict CSP). */
document.addEventListener('submit', function (e) {
  var msg = e.target.getAttribute && e.target.getAttribute('data-confirm');
  if (msg && !window.confirm(msg)) e.preventDefault();
});
document.addEventListener('click', function (e) {
  var el = e.target.closest ? e.target.closest('[data-confirm-click]') : null;
  if (el && !window.confirm(el.getAttribute('data-confirm-click'))) e.preventDefault();
});
