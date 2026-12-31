/* Tools in action: 3-step phone demos that autoplay in view + sticky tab highlight */
(function () {
  var root = document.getElementById('tools'); if (!root) return;
  var STEP = 2800;
  root.querySelectorAll('.tl-block').forEach(function (b) {
    var scr = b.querySelectorAll('.tp-screen'), st = b.querySelectorAll('.tl-step');
    var pp = b.querySelector('.tl-pp'), re = b.querySelector('.tl-re');
    var i = 0, t0 = 0, paused = false, vis = false, raf = 0, acc = 0;
    function show(n) { i = n; scr.forEach(function (s, k) { s.classList.toggle('on', k === n); });
      st.forEach(function (s, k) { s.classList.toggle('on', k === n); s.querySelector('i').style.setProperty('--p', k < n ? 1 : 0); }); }
    function tick(ts) { if (!t0) t0 = ts; var e = acc + ts - t0, p = Math.min(1, e / STEP);
      st[i].querySelector('i').style.setProperty('--p', p);
      if (p >= 1) { acc = 0; t0 = ts; show((i + 1) % scr.length); }
      raf = requestAnimationFrame(tick); }
    function play() { if (paused || !vis || raf) return; t0 = 0; raf = requestAnimationFrame(tick); }
    function stop() { if (raf) { cancelAnimationFrame(raf); raf = 0; acc += t0 ? performance.now() - t0 : 0; } }
    show(0);
    pp.addEventListener('click', function () { paused = !paused; pp.classList.toggle('paused', paused);
      pp.setAttribute('aria-label', paused ? 'Play demo' : 'Pause demo'); paused ? stop() : play(); });
    re.addEventListener('click', function () { stop(); acc = 0; show(0); paused = false; pp.classList.remove('paused'); play(); });
    st.forEach(function (s, k) { s.style.cursor = 'pointer'; s.addEventListener('click', function () { stop(); acc = 0; show(k); play(); }); });
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { paused = true; pp.classList.add('paused'); }
    new IntersectionObserver(function (es) { es.forEach(function (e) { vis = e.isIntersecting; vis ? play() : stop(); }); }, { threshold: 0.35 }).observe(b);
  });
  var tabs = root.querySelectorAll('.tl-tab'), nav = root.querySelector('.tl-nav-in');
  function setOn(id) { tabs.forEach(function (a) { var on = a.dataset.t === id; a.classList.toggle('on', on);
    if (on && nav.scrollWidth > nav.clientWidth) nav.scrollTo({ left: a.offsetLeft - nav.clientWidth / 2 + a.offsetWidth / 2, behavior: 'smooth' }); }); }
  setOn(tabs[0].dataset.t);
  var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) setOn(e.target.dataset.t); }); },
    { rootMargin: '-45% 0px -50% 0px' });
  root.querySelectorAll('.tl-block').forEach(function (b) { io.observe(b); });
})();
