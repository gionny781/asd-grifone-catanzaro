/* Aria natalizia: attiva da sola ogni anno dall'8 dicembre al 6 gennaio (compresi).
   Neve leggera (spegnibile con ❄️), cappello sul logo, ghirlanda e auguri in home. */
(function () {
  var d = new Date(), m = d.getMonth() + 1, g = d.getDate();
  var prova = /[?&]natale/.test(location.search);
  if (!prova && !((m === 12 && g >= 8) || (m === 1 && g <= 6))) return;
  document.documentElement.classList.add('natale');

  function cappello(img, cls) {
    if (!img || img.parentNode.classList.contains('xh')) return;
    var w = document.createElement('span');
    w.className = 'xh ' + (cls || '');
    img.parentNode.insertBefore(w, img);
    w.appendChild(img);
    var h = document.createElement('img');
    h.src = 'images/natale/cappello.png'; h.alt = ''; h.className = 'xh-hat'; h.setAttribute('aria-hidden', 'true');
    w.appendChild(h);
  }

  function ghirlanda(hero) {
    var W = 1200, n = 6, seg = W / n, p = 'M0 6', luci = '', col = ['#E8202A', '#F4C20D', '#FFFFFF', '#2EC4FF'];
    for (var i = 0; i < n; i++) {
      var x0 = i * seg, x1 = x0 + seg;
      p += ' Q' + (x0 + seg / 2) + ' 66 ' + x1 + ' 6';
      for (var k = 1; k < 5; k++) {
        var t = k / 5, x = (1 - t) * (1 - t) * x0 + 2 * (1 - t) * t * (x0 + seg / 2) + t * t * x1,
            y = (1 - t) * (1 - t) * 6 + 2 * (1 - t) * t * 66 + t * t * 6;
        var c = col[(i * 4 + k) % col.length];
        luci += '<g class="lx" style="animation-delay:' + ((i * 4 + k) % 7) * 0.35 + 's">' +
          '<rect x="' + (x - 3) + '" y="' + (y + 2) + '" width="6" height="5" rx="1" fill="#2b3a2f"/>' +
          '<ellipse cx="' + x + '" cy="' + (y + 13) + '" rx="6" ry="9" fill="' + c + '"/></g>';
      }
    }
    var fiocchi = '';
    for (var j = 0; j <= n; j++) {
      var fx = j * seg;
      fiocchi += '<g transform="translate(' + fx + ' 8)"><path d="M0 0 C-22 -16 -30 6 -4 4 M0 0 C22 -16 30 6 4 4" fill="#D3111B" stroke="#8a0710" stroke-width="2"/>' +
        '<path d="M-2 3 L-10 26 M2 3 L10 26" stroke="#D3111B" stroke-width="5" stroke-linecap="round"/><circle r="5" fill="#B00D16"/></g>';
    }
    var s = document.createElement('div');
    s.className = 'xg'; s.setAttribute('aria-hidden', 'true');
    s.innerHTML = '<svg viewBox="-10 -10 1220 100" preserveAspectRatio="none">' +
      '<path d="' + p + '" fill="none" stroke="#0E4D2A" stroke-width="18" stroke-linecap="round"/>' +
      '<path d="' + p + '" fill="none" stroke="#1F7A3F" stroke-width="10" stroke-dasharray="3 7" stroke-linecap="round"/>' +
      '<path d="' + p + '" fill="none" stroke="#2FA35A" stroke-width="4" stroke-dasharray="2 9" stroke-linecap="round"/>' +
      luci + fiocchi + '</svg>';
    hero.insertBefore(s, hero.firstChild);
  }

  function auguri(hero) {
    var t = hero.querySelector('.hero-txt');
    if (!t || t.querySelector('.xa')) return;
    var a = document.createElement('div');
    a.className = 'xa';
    a.innerHTML = '🎄 <b>Buone feste dal Grifone!</b> <span>Auguri a tutti i tifosi giallo-verdi 💚💛</span>';
    t.insertBefore(a, t.firstChild);
  }

  function neve() {
    var off = false;
    try { off = localStorage.getItem('grifone-neve') === 'off'; } catch (e) {}
    var btn = document.createElement('button');
    btn.className = 'xs-btn'; btn.type = 'button';
    btn.title = 'Neve accesa/spenta'; btn.setAttribute('aria-label', 'Accendi o spegni la neve');
    btn.textContent = '❄️';
    document.body.appendChild(btn);
    if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) { btn.remove(); return; }
    var cv = document.createElement('canvas'), ctx = cv.getContext('2d'), fl = [], W, H, raf;
    cv.className = 'xs'; cv.setAttribute('aria-hidden', 'true');
    document.body.appendChild(cv);
    function size() {
      var r = Math.min(window.devicePixelRatio || 1, 2);
      W = innerWidth; H = innerHeight; cv.width = W * r; cv.height = H * r; ctx.setTransform(r, 0, 0, r, 0, 0);
      var n = Math.round(Math.min(70, W * H / 16000));
      while (fl.length < n) fl.push(nuovo(true));
      fl.length = n;
    }
    function nuovo(ovunque) {
      return { x: Math.random() * W, y: ovunque ? Math.random() * H : -10, r: 1 + Math.random() * 2.6,
               v: 0.35 + Math.random() * 0.9, o: Math.random() * 6.28, a: 0.45 + Math.random() * 0.45 };
    }
    function giro() {
      ctx.clearRect(0, 0, W, H);
      for (var i = 0; i < fl.length; i++) {
        var f = fl[i];
        f.y += f.v; f.o += 0.012; f.x += Math.sin(f.o) * 0.35;
        if (f.y > H + 10) fl[i] = f = nuovo(false);
        ctx.globalAlpha = f.a; ctx.fillStyle = '#fff';
        ctx.beginPath(); ctx.arc(f.x, f.y, f.r, 0, 6.283); ctx.fill();
      }
      raf = requestAnimationFrame(giro);
    }
    function stato() {
      btn.classList.toggle('off', off);
      cv.hidden = off;
      cancelAnimationFrame(raf);
      if (!off) giro();
    }
    btn.onclick = function () {
      off = !off;
      try { localStorage.setItem('grifone-neve', off ? 'off' : 'on'); } catch (e) {}
      stato();
    };
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) cancelAnimationFrame(raf); else if (!off) { cancelAnimationFrame(raf); giro(); }
    });
    addEventListener('resize', size);
    size(); stato();
  }

  function via() {
    cappello(document.querySelector('header .brand img'));
    var hero = document.querySelector('.hero');
    if (hero) {
      cappello(hero.querySelector('.hero-logo img'), 'xh-big');
      ghirlanda(hero);
      auguri(hero);
    }
    neve();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', via); else via();
})();
