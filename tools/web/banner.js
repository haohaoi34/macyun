/* Language suggestion: when the browser prefers another language that this page exists in, offer it above the navigation.
   The visitor decides; nothing is redirected automatically. */
(function () {
  var html = document.documentElement, cur = html.getAttribute('data-lang');
  var have = (html.getAttribute('data-langs') || '').split(' ');
  if (!cur) return;
  var T = /*BANNER*/{};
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
