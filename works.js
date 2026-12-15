// Reader theme toggle. Dark by default. The site keeps no storage, so the choice
// rides in the URL hash (#light) and is passed along on links between pages.
(function () {
  var root = document.documentElement;
  var btn = document.getElementById('theme');
  if (!btn) return;
  function apply(light) {
    root.classList.toggle('light', light);
    btn.textContent = light ? 'Dark' : 'Light';
    btn.setAttribute('aria-pressed', String(light));
    document.querySelectorAll('a[href$=".html"], a[href$=".html#light"]').forEach(function (a) {
      var href = a.getAttribute('href').replace(/#light$/, '');
      a.setAttribute('href', light ? href + '#light' : href);
    });
    history.replaceState(null, '', light ? '#light' : location.pathname + location.search);
  }
  apply(location.hash === '#light');
  btn.addEventListener('click', function () { apply(!root.classList.contains('light')); });
})();
