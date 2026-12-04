/* Language suggestion: when the browser prefers another language that this page exists in, offer it in a bar at the bottom.
   The visitor decides; nothing is redirected automatically. */
(function () {
  var html = document.documentElement, cur = html.getAttribute('data-lang');
  var have = (html.getAttribute('data-langs') || '').split(' ');
  if (!cur) return;
  var T = /*BANNER*/{};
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
  var href = location.pathname.replace('/' + cur + '/', '/' + want + '/') + location.hash;
  // Floats over the bottom of the window instead of pushing the page down, so nothing on the page jumps.
  var bar = document.createElement('div');
  bar.setAttribute('role', 'region');
  bar.setAttribute('aria-label', T[want].msg);
  bar.setAttribute('lang', T[want].lang);
  bar.style.cssText = 'position:fixed;left:0;right:0;bottom:0;z-index:9000;background:rgba(245,245,247,.96);border-top:1px solid #d2d2d7;'
    + 'box-shadow:0 -4px 16px rgba(0,0,0,.06);font-size:14px;line-height:1.43;padding-bottom:env(safe-area-inset-bottom)';
  var box = document.createElement('div');
  box.style.cssText = 'max-width:1080px;margin:0 auto;padding:8px 22px;box-sizing:border-box;display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:4px 18px';
  var p = document.createElement('span'); p.textContent = T[want].msg;
  var a = document.createElement('a'); a.href = href; a.hreflang = T[want].lang; a.textContent = T[want].yes + ' ›';
  a.style.cssText = 'display:inline-flex;align-items:center;min-height:44px';
  var b = document.createElement('button'); b.type = 'button'; b.textContent = T[want].no;
  b.style.cssText = 'min-height:44px;padding:0 4px;background:none;border:0;color:#6e6e73;font-size:14px';
  b.onclick = function () { try { localStorage.setItem('mb-lang-no', want); } catch (e) {} bar.parentNode.removeChild(bar); document.body.style.paddingBottom = ''; };
  box.appendChild(p); box.appendChild(a); box.appendChild(b); bar.appendChild(box);
  document.body.appendChild(bar);
  document.body.style.paddingBottom = bar.offsetHeight + 'px';   // the end of the page can still be scrolled into view above the bar
})();
