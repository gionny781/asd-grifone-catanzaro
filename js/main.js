{
  const $ = (s, el = document) => el.querySelector(s);
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  // Pages CMS salva i percorsi immagine: li rendiamo relativi così funzionano anche sotto /asd-grifone-catanzaro/
  const img = (p) => (p ? String(p).replace(/^\/+/, '') : '');
  const paras = (t) => String(t || '').trim().split(/\n\s*\n/).filter(Boolean).map((p) => `<p>${esc(p).replace(/\n/g, '<br>')}</p>`).join('');
  const fmtData = (d) => {
    if (!d) return '';
    const x = new Date(d);
    return isNaN(x) ? esc(d) : x.toLocaleDateString('it-IT', { day: 'numeric', month: 'long', year: 'numeric' });
  };
  const byDate = (a, b) => String(b.data || '').localeCompare(String(a.data || ''));
  const arr = (x) => (Array.isArray(x) ? x : []);
  // Ordina per il campo "Posizione" del pannello (10, 20, 15…); chi non ce l'ha resta in fondo, nell'ordine del pannello
  const byOrdine = (list) => list
    .map((x, i) => ({ x, i, o: parseFloat(String(x.ordine ?? '').replace(',', '.')) }))
    .sort((a, b) => (isNaN(a.o) ? Infinity : a.o) - (isNaN(b.o) ? Infinity : b.o) || a.i - b.i)
    .map((e) => e.x);
  const cache = {};
  const load = (f) => (cache[f] ||= fetch(`data/${f}.json`, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null));
  const show = (id, yes) => { const el = $(id); if (el) el.hidden = !yes; };

  $('#anno').textContent = new Date().getFullYear();
  // indirizzo della sede in testata e piè di pagina: preso da Contatti nel pannello
  load('contatti').then((c) => {
    const sede = c && typeof c === 'object' ? String(c.sede_indirizzo || '').trim() : '';
    if (sede) document.querySelectorAll('.f-sede').forEach((el) => { el.textContent = sede.replace(/,\s*(?=[^,]*$)/, ' – '); });
  });

  /* ---------- COOKIE E GOOGLE ANALYTICS ----------
     Analytics parte solo se il visitatore preme "Accetta". La scelta resta nel browser. */
  const GA = 'G-6QMFZE4225';
  const CK = 'grifone-cookie';
  const leggi = () => { try { return localStorage.getItem(CK); } catch (e) { return null; } };
  const salva = (v) => { try { localStorage.setItem(CK, v); } catch (e) { /* niente */ } };
  const avviaGA = () => {
    if (window.gtag || !GA) return;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag('js', new Date());
    window.gtag('config', GA);
    const sc = document.createElement('script');
    sc.async = true;
    sc.src = `https://www.googletagmanager.com/gtag/js?id=${GA}`;
    document.head.appendChild(sc);
  };
  const togliCookieGA = () => {
    document.cookie.split(';').map((c) => c.split('=')[0].trim()).filter((n) => /^_ga/.test(n)).forEach((n) => {
      const dom = location.hostname.replace(/^www\./, '');
      [`; domain=.${dom}`, `; domain=${location.hostname}`, ''].forEach((d) => { document.cookie = `${n}=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/${d}`; });
    });
  };
  const banner = $('#cookie');
  if (banner) {
    const scelta = leggi();
    if (scelta === 'si') avviaGA();
    else if (scelta !== 'no') banner.hidden = false;
    banner.addEventListener('click', (e) => {
      const b = e.target.closest('button[data-c]');
      if (!b) return;
      const prima = leggi();
      salva(b.dataset.c);
      banner.hidden = true;
      if (b.dataset.c === 'si') avviaGA();
      else if (prima === 'si') { togliCookieGA(); location.reload(); }
    });
    document.querySelectorAll('.cookie-pref').forEach((b) => b.addEventListener('click', () => { banner.hidden = false; $('button[data-c="si"]', banner).focus(); }));
  }

  /* ---------- MODALITÀ MANUTENZIONE ----------
     Si attiva dal pannello (voce "Modalità manutenzione").
     Per vedere comunque il sito mentre è in pausa: aggiungi ?anteprima all'indirizzo (es. www.asdgrifonecz.it/?anteprima).
     Per uscire dall'anteprima: ?anteprima=no */
  const unlock = () => document.documentElement.classList.remove('chk');
  {
    const q = new URLSearchParams(location.search);
    try {
      if (q.has('anteprima')) {
        if (q.get('anteprima') === 'no') localStorage.removeItem('grifone-anteprima');
        else localStorage.setItem('grifone-anteprima', '1');
      }
    } catch (e) { /* storage non disponibile */ }
    let anteprima = false;
    try { anteprima = localStorage.getItem('grifone-anteprima') === '1'; } catch (e) { anteprima = q.has('anteprima') && q.get('anteprima') !== 'no'; }
    load('manutenzione').then((m) => {
      if (m && m.attiva === true) {
        if (anteprima) {
          document.body.insertAdjacentHTML('beforeend', '<div class="mnt-prev">Sito in pausa: lo vedi solo tu in anteprima · <a href="?anteprima=no">esci</a></div>');
        } else {
          const social = [...document.querySelectorAll('.topbar .social a')].map((a) => a.outerHTML).join('');
          document.body.insertAdjacentHTML('beforeend', `<div class="mnt" role="main">
            <div class="mnt-box">
              <div class="mnt-tape" aria-hidden="true"></div>
              ${m.immagine ? `<img class="mnt-img" src="${esc(img(m.immagine))}" alt="">` : '<img class="mnt-logo" src="images/logo.png" alt="Stemma A.S.D. Grifone Catanzaro">'}
              <h1>${esc(m.titolo || 'Sito in aggiornamento').replace(/^(\S+)/, '<span>$1</span>')}</h1>
              ${paras(m.messaggio)}
              ${m.fino_al ? `<span class="quando">Torniamo online: ${esc(m.fino_al)}</span>` : ''}
              <nav class="social" aria-label="Social">${social}</nav>
              <div class="mnt-tape" aria-hidden="true"></div>
            </div></div>`);
          document.title = `${m.titolo || 'Sito in aggiornamento'} – A.S.D. Grifone Catanzaro`;
          document.body.style.overflow = 'hidden';
        }
      }
      unlock();
    });
  }

  /* ---------- header, menu, torna su ---------- */
  const header = $('header');
  const totop = $('.totop');
  const onScroll = () => {
    const y = window.scrollY;
    header.classList.toggle('scrolled', y > 40);
    totop.classList.toggle('show', y > 600);
  };
  window.addEventListener('scroll', onScroll, { passive: true });
  // "Torna su": l'header è fisso (sticky), quindi l'ancora #top non basta: si va a scroll 0
  totop.addEventListener('click', (e) => {
    e.preventDefault();
    const smooth = !matchMedia('(prefers-reduced-motion: reduce)').matches;
    window.scrollTo({ top: 0, behavior: smooth ? 'smooth' : 'auto' });
    $('.brand')?.focus({ preventScroll: true });
  });
  onScroll();

  const burger = $('.burger');
  const menu = $('#menu');
  burger.addEventListener('click', () => {
    const open = burger.getAttribute('aria-expanded') !== 'true';
    burger.setAttribute('aria-expanded', open);
    burger.setAttribute('aria-label', open ? 'Chiudi il menu' : 'Apri il menu');
    menu.classList.toggle('open', open);
  });

  /* ---------- comparsa allo scroll ---------- */
  const reveal = new IntersectionObserver((entries) => {
    entries.forEach((en) => { if (en.isIntersecting) { en.target.classList.add('in'); reveal.unobserve(en.target); } });
  }, { threshold: 0.12 });
  const watch = (root = document) => root.querySelectorAll('.reveal:not(.in), .sec-h').forEach((el, i) => {
    if (el.classList.contains('stagger')) el.style.transitionDelay = `${(i % 6) * 70}ms`;
    reveal.observe(el);
  });
  watch();

  /* ---------- logo che segue il mouse (home) ---------- */
  const heroLogo = $('.hero-logo img');
  const hero = $('.hero');
  if (heroLogo && matchMedia('(hover:hover) and (prefers-reduced-motion:no-preference)').matches) {
    hero.addEventListener('mousemove', (e) => {
      const r = hero.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width - 0.5;
      const y = (e.clientY - r.top) / r.height - 0.5;
      heroLogo.style.transform = `rotateY(${x * 18}deg) rotateX(${-y * 18}deg)`;
    });
    hero.addEventListener('mouseleave', () => { heroLogo.style.transform = ''; });
  }

  /* ---------- finestra (news e foto) ---------- */
  const modal = $('#modal');
  const box = $('.modal-box');
  const body = $('#modal-body');
  let lastFocus = null;
  const open = (html, photo = false) => {
    lastFocus = document.activeElement;
    body.innerHTML = html;
    box.classList.toggle('photo', photo);
    modal.hidden = false;
    document.body.style.overflow = 'hidden';
    $('.modal-x').focus();
  };
  const close = () => {
    modal.hidden = true;
    document.body.style.overflow = '';
    body.innerHTML = '';
    if (lastFocus) lastFocus.focus();
  };
  modal.addEventListener('click', (e) => { if (e.target.closest('[data-close]')) close(); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !modal.hidden) close(); });

  /* ---------- SOCIETÀ (foto squadra, chi siamo, email) ---------- */
  load('societa').then((s) => {
    s = s && typeof s === 'object' && !Array.isArray(s) ? s : {};
    if (s.email) {
      document.querySelectorAll('.f-email').forEach((el) => { el.innerHTML = `<a href="mailto:${esc(s.email)}">${esc(s.email)}</a>`; });
    }
    if ($('#about-teaser') && s.chi_siamo) {
      const t = String(s.chi_siamo).trim().split(/\n\s*\n/)[0];
      $('#about-teaser').textContent = t.length > 320 ? t.slice(0, 317).replace(/\s+\S*$/, '') + '…' : t;
      show('#about-block', true);
    }
    if ($('#chi-siamo')) {
      $('#chi-siamo').innerHTML = paras(s.chi_siamo) || '<div class="empty">La storia del Grifone sarà pubblicata a breve.</div>';
      const facts = [
        ['Fondazione', s.fondazione],
        ['Campo di gioco', s.campo],
        ['Sede', $('.f-sede') ? $('.f-sede').textContent : ''],
        ['Colori sociali', s.colori || 'Giallo e verde'],
        ['Email', s.email ? `<a href="mailto:${esc(s.email)}">${esc(s.email)}</a>` : ''],
      ].filter(([, v]) => v);
      $('#facts').innerHTML = facts.map(([k, v]) => `<div><dt>${k}</dt><dd>${k === 'Email' ? v : esc(v)}</dd></div>`).join('');
    }
  });

  /* ---------- FOTO DELLA SQUADRA ATTUALE ---------- */
  if ($('#team-img')) {
    Promise.all([load('fotosquadra'), load('societa')]).then(([f, soc]) => {
      f = f && typeof f === 'object' && !Array.isArray(f) ? f : {};
      soc = soc && typeof soc === 'object' ? soc : {};
      const foto = f.foto || soc.foto_squadra; // compatibilità col vecchio campo
      const qui = document.body.dataset.page === 'index' ? f.home !== false : f.pagina_squadra !== false;
      if (!foto || !qui) return;
      $('#team-img').src = img(foto);
      if ($('#team-bg')) $('#team-bg').src = img(foto);
      const cap = f.didascalia || soc.didascalia_foto;
      if (cap) $('#team-cap').textContent = cap;
      show('#team-block', true);
    });
  }

  /* ---------- NEWS ---------- */
  const newsList = $('#news-list');
  if (newsList) {
    const more = $('#news-more');
    const filters = $('#news-filters');
    const step = +newsList.dataset.limit || 3;
    let all = [];
    let cat = '';
    let shown = step;
    const list = () => (cat ? all.filter((n) => n.categoria === cat) : all);
    const render = () => {
      const l = list();
      if (!l.length) {
        newsList.innerHTML = '<div class="empty" style="grid-column:1/-1">Le news arriveranno presto. Seguici sui social per gli aggiornamenti.</div>';
        if (more) more.hidden = true;
        return;
      }
      newsList.innerHTML = l.slice(0, shown).map((n) => `
        <button class="nc reveal stagger" data-i="${all.indexOf(n)}">
          <div class="img${n.foto ? ' fit' : ' noimg'}${n.categoria === 'Prossima partita' ? ' poster' : ''}">${n.foto ? `<img class="blurbg" src="${esc(img(n.foto))}" alt="" aria-hidden="true" loading="lazy">` : ''}<img class="main" src="${n.foto ? esc(img(n.foto)) : 'images/logo.png'}" alt="" loading="lazy"></div>
          <div class="t">
            <span class="cat">${esc(n.categoria || 'News')}${n.data ? ' · ' + fmtData(n.data) : ''}</span>
            <span class="tit">${esc(n.titolo)}</span>
            ${n.sommario ? `<span class="sum">${esc(n.sommario)}</span>` : ''}
            <span class="go">Leggi →</span>
          </div>
        </button>`).join('');
      if (more) more.hidden = shown >= l.length;
      watch(newsList);
    };
    const openNews = (n) => open(`<article class="art">
        ${n.foto ? `<div class="imgwrap"><img src="${esc(img(n.foto))}" alt=""></div>` : ''}
        <div class="in"><span class="cat" style="color:var(--verde);font-weight:700;font-size:13px;letter-spacing:1.5px;text-transform:uppercase">${esc(n.categoria || 'News')}${n.data ? ' · ' + fmtData(n.data) : ''}</span>
        <h3 id="modal-title">${esc(n.titolo)}</h3>${paras(n.testo || n.sommario)}</div></article>`);
    newsList.addEventListener('click', (e) => {
      const c = e.target.closest('.nc');
      if (c) openNews(all[+c.dataset.i]);
    });
    if (more) more.addEventListener('click', () => { shown += step; render(); });
    load('news').then((n) => {
      // News temporanee: spariscono da sole (scade_il, oppure 7 giorni dopo la data se "temporanea")
      const oggi = new Date();
      const scaduta = (x) => {
        let fine = null;
        if (x.scade_il) fine = new Date(`${x.scade_il}T23:59:59`);
        else if (x.temporanea === true && x.data) { fine = new Date(`${x.data}T23:59:59`); fine.setDate(fine.getDate() + 7); }
        return fine && !isNaN(fine) && oggi > fine;
      };
      all = arr(n).filter((x) => x && x.titolo && !scaduta(x)).sort(byDate);
      if (filters) {
        const cats = [...new Set(all.map((x) => x.categoria).filter(Boolean))];
        if (cats.length > 1) {
          filters.innerHTML = ['', ...cats].map((c) => `<button data-c="${esc(c)}" class="${c === '' ? 'on' : ''}">${c ? esc(c) : 'Tutte'}</button>`).join('');
          filters.addEventListener('click', (e) => {
            const b = e.target.closest('button');
            if (!b) return;
            cat = b.dataset.c;
            shown = step;
            filters.querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b));
            render();
          });
        }
      }
      render();
    });
  }

  /* ---------- GALLERIE (un carosello per partita) ---------- */
  // Ogni elemento della Fotogallery: { titolo, album, data, foto: [percorsi], home }
  // Compatibile anche col vecchio formato a foto singola.
  const normGal = (g) => arr(g).filter(Boolean).map((x) => ({
    titolo: x.titolo || x.didascalia || '',
    album: String(x.album || '').trim(),
    data: x.data || '',
    foto: [
      ...arr(x.foto_didascalia).filter((o) => o && o.immagine).map((o) => ({ src: o.immagine, cap: o.didascalia || '' })),
      ...(Array.isArray(x.foto) ? x.foto : [x.foto]).filter(Boolean).map((f) => (typeof f === 'object' ? { src: f.immagine || f.src, cap: f.didascalia || '' } : { src: f, cap: '' })),
    ].filter((o) => o.src),
    home: x.home === true || x.carosello === true,
  })).filter((x) => x.foto.length).sort(byDate);

  const ICON_L = '<svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const ICON_R = '<svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';

  // Finestra a schermo intero con frecce, per sfogliare tutte le foto di un carosello
  const lightbox = (fotos, start, titolo) => {
    let i = start;
    const draw = () => {
      const f = fotos[i];
      body.innerHTML = `<img src="${esc(img(f.src))}" alt="${esc(f.cap || titolo)}">
        <p id="modal-title">${f.cap ? `<b>${esc(f.cap)}</b><br>` : ''}${esc(titolo)}${fotos.length > 1 ? ` · ${i + 1} / ${fotos.length}` : ''}</p>
        ${fotos.length > 1 ? `<button class="lb-btn prev" aria-label="Foto precedente">${ICON_L}</button><button class="lb-btn next" aria-label="Foto successiva">${ICON_R}</button>` : ''}`;
    };
    open('', true);
    draw();
    const nav = (d) => { i = (i + d + fotos.length) % fotos.length; draw(); };
    const onClick = (e) => { if (e.target.closest('.lb-btn.prev')) nav(-1); else if (e.target.closest('.lb-btn.next')) nav(1); };
    const onKey = (e) => { if (e.key === 'ArrowLeft') nav(-1); if (e.key === 'ArrowRight') nav(1); };
    body.addEventListener('click', onClick);
    document.addEventListener('keydown', onKey);
    new MutationObserver((m, obs) => {
      if (modal.hidden) { body.removeEventListener('click', onClick); document.removeEventListener('keydown', onKey); obs.disconnect(); }
    }).observe(modal, { attributes: true, attributeFilter: ['hidden'] });
  };

  // Crea un carosello dentro "slot". sec = secondi di scorrimento automatico (0 = manuale)
  const makeCarousel = (slot, fotos, titolo, sec = 0) => {
    const many = fotos.length > 1;
    const dotsHtml = fotos.length <= 12
      ? fotos.map((_, i) => `<button role="tab" aria-label="Foto ${i + 1}" aria-selected="${i === 0}"></button>`).join('')
      : '';
    slot.innerHTML = `<div class="car" role="region" aria-roledescription="carosello" aria-label="${esc(titolo)}">
        <div class="car-bar" aria-hidden="true"></div>
        <div class="car-track" tabindex="0">${fotos.map((f, i) => `
          <button class="slide${i ? '' : ' on'}" data-i="${i}" aria-label="Foto ${i + 1} di ${fotos.length}${f.cap ? ': ' + esc(f.cap) : ''}. Apri a schermo intero">
            <img class="blurbg" src="${esc(img(f.src))}" alt="" aria-hidden="true" ${i ? 'loading="lazy"' : ''}>
            <img class="main" src="${esc(img(f.src))}" alt="${esc(f.cap || titolo + ' – foto ' + (i + 1))}" ${i ? 'loading="lazy"' : ''}>
            ${f.cap ? `<span class="cap">${esc(f.cap)}</span>` : ''}
          </button>`).join('')}</div>
        ${many ? `<button class="car-btn prev" aria-label="Foto precedente">${ICON_L}</button><button class="car-btn next" aria-label="Foto successiva">${ICON_R}</button>` : ''}
        ${many ? (dotsHtml ? `<div class="car-dots" role="tablist" aria-label="Scegli la foto">${dotsHtml}</div>` : `<div class="car-count" aria-live="polite">1 / ${fotos.length}</div>`) : ''}
      </div>`;
    const car = $('.car', slot);
    const track = $('.car-track', car);
    const dots = $('.car-dots', car);
    const count = $('.car-count', car);
    const slides = [...track.children];
    let cur = 0;
    const go = (i) => { cur = (i + slides.length) % slides.length; track.scrollTo({ left: slides[cur].offsetLeft, behavior: 'smooth' }); };
    let timer = 0;
    let paused = false;
    const auto = many && sec > 0 && !matchMedia('(prefers-reduced-motion: reduce)').matches;
    car.style.setProperty('--dur', `${sec}s`);
    const bar = $('.car-bar', car);
    const restart = () => {
      clearTimeout(timer);
      car.classList.remove('playing');
      if (!auto || paused || !modal.hidden || document.hidden) return;
      void bar.offsetWidth;
      car.classList.add('playing');
      timer = setTimeout(() => go(cur + 1), sec * 1000);
    };
    const mark = () => {
      const i = Math.min(Math.max(Math.round(track.scrollLeft / Math.max(1, track.clientWidth)), 0), slides.length - 1);
      if (i === cur && slides[i].classList.contains('on')) return;
      cur = i;
      slides.forEach((s, k) => s.classList.toggle('on', k === cur));
      if (dots) dots.querySelectorAll('button').forEach((d, k) => d.setAttribute('aria-selected', k === cur));
      if (count) count.textContent = `${cur + 1} / ${slides.length}`;
      restart();
    };
    let raf = 0;
    track.addEventListener('scroll', () => { cancelAnimationFrame(raf); raf = requestAnimationFrame(mark); }, { passive: true });
    $('.car-btn.prev', car)?.addEventListener('click', () => go(cur - 1));
    $('.car-btn.next', car)?.addEventListener('click', () => go(cur + 1));
    dots?.addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) go([...dots.children].indexOf(b)); });
    track.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight') { e.preventDefault(); go(cur + 1); }
      if (e.key === 'ArrowLeft') { e.preventDefault(); go(cur - 1); }
    });
    track.addEventListener('click', (e) => { const b = e.target.closest('.slide'); if (b) lightbox(fotos, +b.dataset.i, titolo); });
    if (auto) {
      car.addEventListener('mouseenter', () => { paused = true; restart(); });
      car.addEventListener('mouseleave', () => { paused = false; restart(); });
      car.addEventListener('focusin', () => { paused = true; restart(); });
      car.addEventListener('focusout', () => { paused = false; restart(); });
      document.addEventListener('visibilitychange', restart);
      new MutationObserver(restart).observe(modal, { attributes: true, attributeFilter: ['hidden'] });
      restart();
    }
  };

  /* Home: carosello della partita scelta + ultime foto */
  const carSec = $('[data-carousel="home"]');
  const photoList = $('#photo-list');
  if (carSec || photoList) {
    Promise.all([load('carosello'), load('gallery')]).then(([cfg, g]) => {
      cfg = cfg && typeof cfg === 'object' && !Array.isArray(cfg) ? cfg : {};
      const gals = normGal(g);
      if (carSec && cfg.home !== false) {
        const gal = gals.find((x) => x.home);
        if (gal) {
          const t = cfg.titolo || gal.titolo;
          if (t) $('.car-title', carSec).textContent = t; else $('.sec-h', carSec).remove();
          makeCarousel($('.car-slot', carSec), gal.foto, gal.titolo || 'Foto del Grifone', parseFloat(String(cfg.secondi ?? '5').replace(',', '.')) || 0);
          carSec.hidden = false;
          watch(carSec);
        }
      }
      if (photoList) {
        const ultime = gals.flatMap((x) => x.foto.map((f, i) => ({ f: f.src, cap: f.cap, i, gal: x }))).slice(0, +photoList.dataset.limit || 4);
        show('#home-gallery', ultime.length > 0);
        photoList.innerHTML = ultime.map((u, k) => `
          <button class="ph reveal stagger" data-k="${k}" aria-label="Apri foto: ${esc(u.gal.titolo)}">
            <img src="${esc(img(u.f))}" alt="${esc(u.cap || u.gal.titolo)}" loading="lazy"><span>${esc(u.cap || u.gal.titolo)}</span>
          </button>`).join('');
        photoList.addEventListener('click', (e) => {
          const b = e.target.closest('.ph');
          if (!b) return;
          const u = ultime[+b.dataset.k];
          lightbox(u.gal.foto, u.i, u.gal.titolo);
        });
        watch(photoList);
      }
    });
  }

  /* Pagina Foto e video: album / stagioni, un carosello per partita, video */
  const galList = $('#gal-list');
  const videoList = $('#video-list');
  const ytId = (u) => { const m = String(u || '').match(/(?:youtu\.be\/|v=|shorts\/|embed\/)([\w-]{11})/); return m ? m[1] : ''; };
  const isTT = (u) => /tiktok\.com/i.test(String(u || ''));
  const fonte = (x) => {
    const u = String(x.youtube || '');
    if (String(x.file || '').trim()) return 'file';
    if (ytId(u)) return 'yt';
    if (isTT(u)) return 'tt';
    if (/instagram\.com/i.test(u)) return 'ig';
    if (/facebook\.com|fb\.watch/i.test(u)) return 'fb';
    return '';
  };
  let vmeta = {};
  const SENZA = 'Altre foto';
  if (galList || videoList) {
    let gals = [];
    let videos = [];
    let album = null; // null = tutti
    const inAlbum = (x) => album === null || (String(x.album || '').trim() || SENZA) === album;
    const renderGals = () => {
      if (!galList) return;
      const l = gals.filter(inAlbum);
      galList.innerHTML = l.length ? l.map((x, k) => `
        <article class="gal reveal">
          <div class="gal-h"><h3>${esc(x.titolo)}</h3><span>${x.data ? fmtData(x.data) + ' · ' : ''}${x.foto.length} ${x.foto.length === 1 ? 'foto' : 'foto'}</span></div>
          <div class="car-slot" data-k="${k}"></div>
        </article>`).join('')
        : `<div class="empty">${gals.length ? 'Nessuna galleria in questo album.' : 'Le foto delle partite arriveranno presto.'}</div>`;
      galList.querySelectorAll('.car-slot').forEach((slot) => { const x = l[+slot.dataset.k]; makeCarousel(slot, x.foto, x.titolo, 0); });
      watch(galList);
    };
    const renderVideos = () => {
      if (!videoList) return;
      const l = videos.filter(inAlbum);
      const vh = $('#video-h');
      if (vh) vh.hidden = album !== null && !l.length;
      videoList.hidden = album !== null && !l.length;
      videoList.innerHTML = l.length ? l.map((x, k) => {
        const u = String(x.youtube || '').trim();
        const f = String(x.file || '').trim().replace(/^\//, '');
        const tipo = fonte(x);
        const mt = vmeta[f] || vmeta[u] || {};
        const href = tipo === 'yt' ? `https://www.youtube.com/watch?v=${ytId(u)}` : tipo === 'tt' ? (mt.url || u) : tipo === 'file' ? img(f) : u;
        const cop = x.copertina ? img(x.copertina) : mt.copertina ? img(mt.copertina) : tipo === 'yt' ? `https://img.youtube.com/vi/${ytId(u)}/hqdefault.jpg` : '';
        const etichetta = { tt: 'TikTok', ig: 'Instagram', fb: 'Facebook', file: '' }[tipo] || '';
        return `
        <a class="vc reveal stagger v-${tipo}" href="${esc(href)}" ${tipo === 'file' ? `data-v="${k}"` : 'target="_blank" rel="noopener"'}>
          ${cop ? `<img src="${esc(cop)}" alt="" loading="lazy">` : '<span class="tt-ph"><img src="images/logo.png" alt=""></span>'}
          ${etichetta ? `<span class="src-tag">${etichetta}</span>` : ''}
          <span class="play" aria-hidden="true"><svg width="26" height="26" viewBox="0 0 24 24"><path d="M8 5v14l11-7z" fill="#0B1F14"/></svg></span>
          <span class="vt">${esc(x.titolo)}</span>
        </a>`;
      }).join('') : '<div class="empty" style="grid-column:1/-1">I video arriveranno presto.</div>';
      videoList.onclick = (e) => {
        const a = e.target.closest('[data-v]');
        if (!a) return;
        e.preventDefault();
        const x = l[+a.dataset.v];
        const f = String(x.file || '').replace(/^\//, '');
        const mt = vmeta[f] || {};
        const poster = x.copertina ? img(x.copertina) : mt.copertina ? img(mt.copertina) : '';
        open(`<figure class="vplayer"><video src="${esc(img(f))}" ${poster ? `poster="${esc(poster)}"` : ''} controls autoplay playsinline></video><figcaption>${esc(x.titolo)}</figcaption></figure>`, true);
      };
      watch(videoList);
    };
    const setAlbum = (a) => {
      album = a;
      const t = $('#album-title');
      if (t) { t.hidden = a === null; t.innerHTML = a === null ? '' : esc(a).replace(/^(\S+)/, '<span>$1</span>'); }
      document.querySelectorAll('#album-filters button').forEach((b) => {
        const on = (b.dataset.a === '' ? null : b.dataset.a) === a;
        b.classList.toggle('on', on);
        b.setAttribute('aria-selected', on);
      });
      renderGals();
      renderVideos();
    };
    Promise.all([galList ? load('gallery') : null, videoList ? load('video') : null, videoList ? load('.video') : null]).then(([g, v, vm]) => {
      vmeta = vm && typeof vm === 'object' ? vm : {};
      gals = normGal(g);
      videos = arr(v).filter((x) => x && fonte(x)).sort(byDate);
      // album dal più recente; "Altre foto" in fondo
      const latest = {};
      [...gals, ...videos].forEach((x) => {
        const k = String(x.album || '').trim() || SENZA;
        const d = String(x.data || '');
        if (!(k in latest) || d > latest[k]) latest[k] = d;
      });
      const albums = Object.keys(latest).sort((x, y) => (x === SENZA) - (y === SENZA) || latest[y].localeCompare(latest[x]) || y.localeCompare(x, 'it'));
      const filtri = $('#album-filters');
      if (filtri && albums.length && !(albums.length === 1 && albums[0] === SENZA)) {
        filtri.innerHTML = albums.map((k) => `<button role="tab" data-a="${esc(k)}">${esc(k)}</button>`).join('') + '<button role="tab" data-a="">Tutti</button>';
        filtri.addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) setAlbum(b.dataset.a === '' ? null : b.dataset.a); });
        $('#album-bar').hidden = false;
        setAlbum(albums[0]);
      } else {
        setAlbum(null);
      }
    });
  }

  /* ---------- PERSONE (calciatori e staff) ---------- */
  const slug = (t) => String(t || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  const scheda = (tipo, p) => `persona.html?t=${tipo}&n=${encodeURIComponent(slug(p.nome))}`;
  const card = (p, numero, tipo = 'staff') => `
    <a class="pc reveal stagger" href="${scheda(tipo, p)}">
      <div class="pimg">${p.foto ? `<img src="${esc(img(p.foto))}" alt="${esc(p.nome)}" loading="lazy">` : '<img class="logo" src="images/logo.png" alt="">'}
        ${numero ? `<span class="num">${esc(numero)}</span>` : ''}${p.capitano ? '<span class="capt" title="Capitano">C</span>' : p.vicecapitano ? '<span class="capt vc" title="Vice capitano">VC</span>' : ''}</div>
      <div class="info"><span class="nome">${esc(p.nome)}</span><span class="ruo">${esc(p.dettaglio || p.ruolo || '')}${p.anno_nascita ? ' · ' + esc(p.anno_nascita) : ''}</span></div>
    </a>`;

  const rosa = $('#rosa');
  if (rosa) {
    const ordine = ['Portiere', 'Difensore', 'Centrocampista', 'Attaccante'];
    const plurale = { Portiere: 'Portieri', Difensore: 'Difensori', Centrocampista: 'Centrocampisti', Attaccante: 'Attaccanti' };
    load('calciatori').then((c) => {
      const list = arr(c).filter((x) => x && x.nome);
      if (!list.length) { rosa.innerHTML = '<div class="empty">La rosa della stagione sarà pubblicata a breve.</div>'; return; }
      const gruppi = [...ordine, ...new Set(list.map((x) => x.ruolo).filter((r) => r && !ordine.includes(r)))];
      const senza = list.filter((x) => !x.ruolo);
      rosa.innerHTML = gruppi.map((r) => {
        const g = list.filter((x) => x.ruolo === r).sort((a, b) => (parseInt(a.numero) || 99) - (parseInt(b.numero) || 99));
        return g.length ? `<div class="ruolo"><h2 class="reveal">${esc(plurale[r] || r)} <small>${g.length}</small></h2><div class="people">${g.map((p) => card({ ...p, ruolo: r }, p.numero, 'calciatori')).join('')}</div></div>` : '';
      }).join('') + (senza.length ? `<div class="ruolo"><h2 class="reveal">Rosa</h2><div class="people">${senza.map((p) => card(p, p.numero, 'calciatori')).join('')}</div></div>` : '');
      watch(rosa);
    });
  }

  const tecnico = $('#staff-tecnico');
  const dirig = $('#staff-dirigenza');
  if (tecnico || dirig) {
    load('staff').then((s) => {
      const list = byOrdine(arr(s).filter((x) => x && x.nome));
      const fill = (el, area, vuoto) => {
        if (!el) return;
        const g = list.filter((x) => (x.area || 'Dirigenza') === area);
        el.innerHTML = g.length ? g.map((p) => card(p)).join('') : `<div class="empty" style="grid-column:1/-1">${vuoto}</div>`;
        watch(el);
      };
      fill(tecnico, 'Staff tecnico', 'Lo staff tecnico sarà pubblicato a breve.');
      // Organigramma: un blocco per ruolo, nell'ordine in cui compaiono nel pannello
      if (dirig) {
        const g = list.filter((x) => (x.area || 'Dirigenza') === 'Dirigenza');
        if (!g.length) { dirig.innerHTML = '<div class="empty">L\'organigramma sarà pubblicato a breve.</div>'; return; }
        const ruoli = [...new Set(g.map((x) => (x.ruolo || 'Dirigenti').trim()))];
        dirig.innerHTML = ruoli.map((r) => {
          const persone = g.filter((x) => (x.ruolo || 'Dirigenti').trim() === r);
          return `<div class="org-row reveal"><h3>${esc(r)}</h3><div class="org-people">${persone.map((p) => `
            <a class="op" href="${scheda('staff', p)}">
              <div class="op-img">${p.foto ? `<img src="${esc(img(p.foto))}" alt="${esc(p.nome)}" loading="lazy">` : '<img class="logo" src="images/logo.png" alt="">'}</div>
              <span>${esc(p.nome)}</span>
            </a>`).join('')}</div></div>`;
        }).join('');
        watch(dirig);
      }
    });
  }

  /* ---------- SCHEDA PERSONALE ---------- */
  const schedaEl = $('#scheda');
  if (schedaEl) {
    const q = new URLSearchParams(location.search);
    const tipo = q.get('t') === 'calciatori' ? 'calciatori' : 'staff';
    const nome = q.get('n') || '';
    load(tipo).then((d) => {
      const list = tipo === 'staff' ? byOrdine(arr(d).filter((x) => x && x.nome)) : arr(d).filter((x) => x && x.nome);
      const isDir = (x) => (x.area || 'Dirigenza') === 'Dirigenza';
      const p = list.find((x) => slug(x.nome) === nome);
      const back = $('#p-back');
      if (!p) {
        schedaEl.innerHTML = '<div class="empty">Scheda non trovata. Torna alla <a href="squadra.html">squadra</a> o alla <a href="societa.html">società</a>.</div>';
        return;
      }
      const giocatore = tipo === 'calciatori';
      const dir = !giocatore && isDir(p);
      back.href = dir ? 'societa.html' : 'squadra.html';
      back.textContent = dir ? '← Torna all\'organigramma' : giocatore ? '← Torna alla rosa' : '← Torna allo staff';
      const ruolo = [p.ruolo || (giocatore ? 'Calciatore' : 'Staff'), giocatore && p.dettaglio && p.dettaglio !== p.ruolo ? p.dettaglio : ''].filter(Boolean).join(' · ');
      $('#p-ruolo').textContent = ruolo;
      $('#p-nome-h').textContent = p.nome;
      document.title = `${p.nome} – ${ruolo} – A.S.D. Grifone Catanzaro`;
      const dati = [
        ['Nome e cognome', p.nome],
        ['Ruolo', ruolo],
        giocatore ? ['Numero di maglia', p.numero] : null,
        giocatore && (p.capitano || p.vicecapitano) ? ['Fascia', p.capitano ? 'Capitano' : 'Vice capitano'] : null,
        [giocatore ? 'Nascita' : 'Data di nascita', giocatore ? p.anno_nascita : p.data_nascita],
        !giocatore ? ['Area', dir ? 'Dirigenza' : 'Staff tecnico'] : null,
      ].filter((x) => x && x[1]);
      schedaEl.innerHTML = `
        <div class="s-foto reveal">${p.foto_scheda || p.foto ? `<img src="${esc(img(p.foto_scheda || p.foto))}" alt="${esc(p.nome)}">` : '<div class="s-nofoto"><img src="images/logo.png" alt=""></div>'}
          ${giocatore && p.numero ? `<span class="s-num">${esc(p.numero)}</span>` : ''}${giocatore && p.capitano ? '<span class="capt big" title="Capitano">C</span>' : giocatore && p.vicecapitano ? '<span class="capt big vc" title="Vice capitano">VC</span>' : ''}</div>
        <div class="s-dati reveal">
          <h2>Dati anagrafici</h2>
          <dl>${dati.map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join('')}</dl>
          ${p.bio ? `<div class="prose">${paras(p.bio)}</div>` : ''}
        </div>`;
      // altri tesserati dello stesso gruppo: precedente / successivo
      const gruppo = giocatore ? list : list.filter((x) => isDir(x) === dir);
      const i = gruppo.indexOf(p);
      const prev = gruppo[i - 1];
      const next = gruppo[i + 1];
      $('#p-nav').innerHTML = (prev ? `<a href="${scheda(tipo, prev)}">← ${esc(prev.nome)}</a>` : '<span></span>') + (next ? `<a href="${scheda(tipo, next)}">${esc(next.nome)} →</a>` : '');
      watch(schedaEl);
    });
  }

  /* ---------- MATCHDAY: convocati e formazione ---------- */
  const mdPage = $('#pitch');
  const mdHome = $('#md-home');
  const nextCard = $('#next-card');
  // stemmi: il nostro fisso, gli avversari da data/squadre.json
  // stemmi: il nostro fisso, gli avversari da data/squadre.json, altrimenti quelli presi da Tuttocampo
  const tcLoghi = {};
  const stemma = (nome, squadre) => {
    if (slug(nome) === 'grifone-catanzaro') return 'images/logo.png';
    const s = arr(squadre).find((x) => x && x.nome && slug(x.nome) === slug(nome));
    return s && s.logo ? img(s.logo) : tcLoghi[slug(nome)] || '';
  };
  const crest = (nome, squadre, cls = 'crest') => {
    const src = stemma(nome, squadre);
    const sigla = String(nome).split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]).join('').toUpperCase();
    return src ? `<span class="${cls}"><img src="${esc(src)}" alt="Stemma ${esc(nome)}" loading="lazy"></span>` : `<span class="${cls} none"><b>${esc(sigla)}</b></span>`;
  };

  /* ---------- DATI TUTTOCAMPO con la grafica del sito ----------
     data/tuttocampo.json lo aggiorna GitHub ogni poche ore; se manca o è vecchio restano i widget. */
  const tcBoxes = [...document.querySelectorAll('[data-tc]')];
  const NOI = 'Grifone Catanzaro';
  const giorno = (iso, opt = { weekday: 'short', day: 'numeric', month: 'short' }) => (iso ? new Date(`${iso.slice(0, 10)}T12:00:00`).toLocaleDateString('it-IT', opt) : '');
  const traGiorni = (iso) => {
    const d = new Date(`${iso.slice(0, 10)}T12:00:00`); const oggi = new Date(); oggi.setHours(12, 0, 0, 0);
    const gg = Math.round((d - oggi) / 86400000);
    return gg === 0 ? 'Oggi' : gg === 1 ? 'Domani' : gg > 1 ? `Tra ${gg} giorni` : '';
  };
  const prossimaHtml = (x, squadre) => `
        <div class="nm-teams">
          <div class="nm-t">${crest(x.a, squadre)}<span class="nm-n">${esc(x.a)}</span></div>
          <div class="nm-mid"><span class="nm-vs">VS</span><span class="nm-when">${esc(traGiorni(x.data))}</span></div>
          <div class="nm-t">${crest(x.b, squadre)}<span class="nm-n">${esc(x.b)}</span></div>
        </div>
        <div class="nm-info"><b>${esc(giorno(x.data))}${x.ora ? ' · ore ' + esc(x.ora) : ''}</b>
          <span>${esc(x.sotto || '')}</span></div>`;
  const esitoNoi = (u) => {
    const gc = parseInt(u.gol_casa, 10); const go = parseInt(u.gol_ospite, 10);
    if (Number.isNaN(gc) || Number.isNaN(go)) return null;
    const noi = u.casa.noi ? gc - go : go - gc;
    return noi > 0 ? ['Vittoria', 'w'] : noi < 0 ? ['Sconfitta', 'l'] : ['Pareggio', 'd'];
  };
  const ultimaHtml = (u, squadre) => {
    // se il dato "in corso" è vecchio (Tuttocampo non riletto), non lo spaccio per diretta
    const vecchio = u.data && new Date(`${u.data.slice(0, 10)}T23:59:59`) < new Date();
    const finita = /terminat|finit/i.test(u.stato || '') || vecchio;
    const live = !finita && /corso|'|intervallo/i.test(u.stato || '');
    const es = finita ? esitoNoi(u) : null;
    const lista = (l) => (arr(l).length ? `<ul>${l.map((g) => `<li>${esc(g)}</li>`).join('')}</ul>` : '<ul><li class="nessuno">—</li></ul>');
    return `<div class="nm-card res">
        <div class="nm-teams">
          <div class="nm-t">${crest(u.casa.nome, squadre)}<span class="nm-n">${esc(u.casa.nome)}</span></div>
          <div class="nm-mid"><span class="nm-score">${esc(u.gol_casa || '-')}<i>–</i>${esc(u.gol_ospite || '-')}</span>${es ? `<span class="nm-esito ${es[1]}">${es[0]}</span>` : live ? `<span class="nm-live">● LIVE ${esc((u.stato.match(/\d+'/) || [''])[0])}</span>` : `<span class="nm-when">${esc(u.stato || '')}</span>`}</div>
          <div class="nm-t">${crest(u.ospite.nome, squadre)}<span class="nm-n">${esc(u.ospite.nome)}</span></div>
        </div>
        ${(arr(u.marcatori_casa).length || arr(u.marcatori_ospite).length) ? `<div class="nm-gol">${lista(u.marcatori_casa)}<span class="ball" aria-label="Marcatori">⚽</span>${lista(u.marcatori_ospite)}</div>` : ''}
        <div class="nm-info"><b>${esc(giorno(u.data))}</b><span>${esc(vecchio && /corso/i.test(u.stato || '') ? 'Risultato in attesa di conferma' : u.stato || '')}</span></div>
      </div>`;
  };
  const ZONE = { promotion: 'Promozione', playoff: 'Play-off', playout: 'Play-out', relegation: 'Retrocessione' };
  const classificaHtml = (t) => {
    const zone = [...new Set(t.classifica.map((r) => r.zona).filter(Boolean))];
    return `<div class="tc-tab-wrap"><table class="tc-class">
      <thead><tr><th class="pos">#</th><th class="sq">Squadra</th><th>PT</th><th>G</th><th class="x">V</th><th class="x">N</th><th class="x">P</th><th class="x">GF</th><th class="x">GS</th><th>DR</th></tr></thead>
      <tbody>${t.classifica.map((r) => `<tr class="${r.noi ? 'noi ' : ''}${r.zona ? 'z-' + r.zona : ''}">
        <td class="pos"><span>${r.pos}</span></td>
        <td class="sq">${crest(r.nome, [], 'mini-crest')}<span>${esc(r.nome)}</span></td>
        <td class="pt">${r.pt}</td><td>${r.g}</td><td class="x">${r.v}</td><td class="x">${r.n}</td><td class="x">${r.p}</td><td class="x">${r.f}</td><td class="x">${r.s}</td><td>${r.dr > 0 ? '+' : ''}${r.dr}</td>
      </tr>`).join('')}</tbody></table></div>
      ${zone.length ? `<p class="tc-legenda">${zone.map((z) => `<span class="z-${z}"><i></i>${ZONE[z] || z}</span>`).join('')}</p>` : ''}`;
  };
  const risultatiHtml = (t, n) => {
    const g = t.giornate.find((x) => x.n === n) || t.giornate[0];
    let gruppo = '';
    const righe = g.partite.map((p) => {
      const testa = p.giorno !== gruppo ? `<li class="tc-day">${esc(p.giorno)}</li>` : '';
      gruppo = p.giorno;
      const giocata = p.gol_casa !== '' && p.gol_ospite !== '';
      const noi = p.casa.noi || p.ospite.noi;
      return `${testa}<li class="tc-m${noi ? ' noi' : ''}">
        <span class="h">${esc(p.casa.nome)}${crest(p.casa.nome, [], 'mini-crest')}</span>
        <span class="sc${giocata ? '' : ' ora'}">${giocata ? `${esc(p.gol_casa)}<i>-</i>${esc(p.gol_ospite)}` : esc(p.ora || '–')}</span>
        <span class="a">${crest(p.ospite.nome, [], 'mini-crest')}${esc(p.ospite.nome)}</span></li>`;
    }).join('');
    return `<div class="tc-days" role="tablist" aria-label="Giornate">${t.giornate.map((x) => `<button type="button" role="tab" aria-selected="${x.n === g.n}" data-g="${x.n}">${x.n}</button>`).join('')}</div>
      <h3 class="tc-gt">Giornata ${g.n}</h3><ul class="tc-res">${righe}</ul>`;
  };
  const marcatoriHtml = (t, soloNoi, rosa, tutti = false) => {
    const tuttiL = t.marcatori.filter((m) => !soloNoi || m.noi);
    const l = soloNoi || tutti ? tuttiL : tuttiL.slice(0, 10);
    const nostro = (nome) => arr(rosa).find((r) => r && r.nome && slug(r.nome).split('-').sort().join() === slug(nome).split('-').sort().join());
    let pos = 0; let prev = null;
    return `<div class="tc-switch"><button type="button" data-f="tutti" aria-pressed="${!soloNoi}">Girone</button><button type="button" data-f="noi" aria-pressed="${soloNoi}">Solo Grifone</button></div>
      <ol class="tc-marc">${l.map((m, i) => {
        if (m.gol !== prev) { pos = i + 1; prev = m.gol; }
        const r = m.noi ? nostro(m.nome) : null;
        const nome = r ? `<a href="${scheda('calciatori', r)}">${esc(r.nome)}</a>` : esc(m.nome);
        const foto = r && r.foto ? `<img class="ph" src="${esc(img(r.foto))}" alt="" loading="lazy">` : crest(m.squadra, [], 'mini-crest');
        return `<li class="${m.noi ? 'noi' : ''}"><span class="pos">${pos}</span>${foto}<span class="nm">${nome}<small>${esc(m.squadra)}</small></span><span class="g">${m.gol}${m.rigori ? `<small>${m.rigori} rig.</small>` : ''}</span></li>`;
      }).join('') || '<li class="vuoto">Nessun marcatore</li>'}</ol>
      ${l.length < tuttiL.length ? `<button type="button" class="tc-more" data-f="tuttiall">Mostra tutti i ${tuttiL.length} marcatori</button>` : ''}`;
  };
  if (nextCard || tcBoxes.length) {
    Promise.all([load('tuttocampo'), load('partita'), load('squadre'), load('calciatori')]).then(([t, m, squadre, rosa]) => {
      const fresco = t && t.aggiornato && Date.now() - new Date(t.aggiornato).getTime() < 10 * 86400000;
      if (fresco) [...arr(t.classifica), ...arr(t.giornate).flatMap((g) => g.partite.flatMap((p) => [p.casa, p.ospite]))].forEach((x) => { if (x && x.logo) tcLoghi[slug(x.nome)] = img(x.logo); });
      // prossima partita: prima quella del pannello (Partita), poi quella di Tuttocampo
      m = m && typeof m === 'object' && !Array.isArray(m) ? m : {};
      let pross = null;
      if (m.avversario && m.data && new Date(`${m.data}T23:59:59`) >= new Date()) {
        const casa = m.casa !== false;
        pross = { a: casa ? NOI : m.avversario, b: casa ? m.avversario : NOI, data: m.data, ora: m.ora, sotto: [m.campo, m.competizione].filter(Boolean).join(' · ') };
      } else if (fresco && t.prossima && t.prossima.data && new Date(`${t.prossima.data.slice(0, 10)}T23:59:59`) >= new Date()) {
        const g = arr(t.giornate).find((x) => x.partite.some((p) => (p.casa.noi || p.ospite.noi) && p.data === t.prossima.data));
        pross = { a: t.prossima.casa.nome, b: t.prossima.ospite.nome, data: t.prossima.data, ora: t.prossima.data.slice(11, 16), sotto: `Terza Categoria – Girone D${g ? ` · ${g.n}ª giornata` : ''}` };
      }
      if (nextCard && pross) {
        nextCard.innerHTML = prossimaHtml(pross, squadre);
        nextCard.hidden = false;
        $('#next-w').hidden = true;
      }
      tcBoxes.forEach((box) => {
        const k = box.dataset.tc;
        const own = $('.tc-own', box);
        let html = '';
        if (k === 'prossima' && pross) html = `<a class="nm-card" href="partita.html">${prossimaHtml(pross, squadre)}</a>`;
        if (!fresco) return;
        if (k === 'ultima' && t.ultima && t.ultima.casa) html = ultimaHtml(t.ultima, squadre);
        if (k === 'classifica' && arr(t.classifica).length) html = classificaHtml(t);
        if (k === 'marcatori' && t.marcatori) html = marcatoriHtml(t, false, rosa);
        if (k === 'risultati' && arr(t.giornate).length) {
          // si parte dall'ultima giornata con risultati, oppure da quella in corso
          const giocate = t.giornate.filter((g) => g.partite.some((p) => p.gol_casa !== ''));
          const g0 = t.giornate.find((g) => g.n === t.giornata_corrente);
          const parte = g0 && g0.partite.some((p) => p.gol_casa !== '') ? g0.n : giocate.length ? giocate[giocate.length - 1].n : t.giornata_corrente;
          html = risultatiHtml(t, parte);
          own.addEventListener('click', (e) => {
            const b = e.target.closest('[data-g]');
            if (b) { own.innerHTML = risultatiHtml(t, +b.dataset.g) + fonte; centra(); }
          });
        }
        if (k === 'marcatori') {
          own.addEventListener('click', (e) => {
            const b = e.target.closest('[data-f]');
            if (b) own.innerHTML = marcatoriHtml(t, b.dataset.f === 'noi', rosa, b.dataset.f === 'tuttiall') + fonte;
          });
        }
        if (!html) return;
        const ora = new Date(t.aggiornato).toLocaleString('it-IT', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
        const fonte = `<p class="tc-fonte">Dati: <a href="https://www.tuttocampo.it" target="_blank" rel="noopener">Tuttocampo.it</a> · aggiornati ${esc(ora)}</p>`;
        const centra = () => { const sel = $('.tc-days [aria-selected="true"]', own); if (sel) sel.parentElement.scrollLeft = sel.offsetLeft - sel.parentElement.clientWidth / 2 + sel.clientWidth / 2; };
        own.innerHTML = html + (k === 'prossima' ? '' : fonte);
        own.hidden = false;
        const w = $('.widget', box);
        if (w) w.hidden = true;
        centra();
      });
    });
  }
  if (mdPage || mdHome) {
    Promise.all([load('partita'), load('calciatori'), load('squadre'), load('staff')]).then(([m, rosa, squadre, staff]) => {
      m = m && typeof m === 'object' && !Array.isArray(m) ? m : {};
      // allenatore: quello scritto nella partita, altrimenti quello dello staff
      const mister = String(m.allenatore || '').trim() || (arr(staff).find((x) => x && /^allenatore$/i.test(String(x.ruolo || '').trim())) || arr(staff).find((x) => x && /allenatore/i.test(String(x.ruolo || '')) && !/vice|portieri/i.test(x.ruolo)) || {}).nome || '';
      const roster = arr(rosa).filter((x) => x && x.nome);
      const find = (nome) => roster.find((r) => slug(r.nome) === slug(nome));
      const num = (p) => String(p.numero || find(p.nome)?.numero || '').trim();
      const link = (p, inner, cls) => (find(p.nome) ? `<a class="${cls}" href="${scheda('calciatori', find(p.nome))}">${inner}</a>` : `<div class="${cls}">${inner}</div>`);
      const cognome = (n) => { const parts = String(n).trim().split(/\s+/); return parts.length > 1 ? parts.slice(1).join(' ') : parts[0]; };
      const norm = (l) => arr(l).map((x) => (typeof x === 'string' ? { nome: x } : x)).filter((x) => x && x.nome);
      const conv = norm(m.convocati);
      const tit = norm(m.titolari);
      const pan = norm(m.panchina);
      const showConv = m.pubblica_convocati === true && conv.length > 0;
      const showForm = m.pubblica_formazione === true && tit.length > 0;
      // la partita è passata da più di un giorno? allora non mostriamo più l'avviso in Home
      const passata = m.data && new Date(`${m.data}T23:59:59`).getTime() + 86400000 < Date.now();
      const quando = [m.data ? fmtData(m.data) : '', m.ora ? `ore ${m.ora}` : '', m.campo].filter(Boolean).join(' · ');
      const noi = 'Grifone Catanzaro';
      const casa = m.casa !== false;

      if (mdHome && (showConv || showForm) && !passata) {
        const cosa = showForm ? 'Formazione ufficiale' : 'Convocati';
        $('.md-banner', mdHome).innerHTML = `<div><b>${cosa}${m.avversario ? ' – ' + esc(casa ? `${noi} vs ${m.avversario}` : `${m.avversario} vs ${noi}`) : ''}</b><small>${esc(quando)}</small></div><span class="go">Vedi →</span>`;
        mdHome.hidden = false;
        watch(mdHome);
      }
      if (!mdPage) return;

      if (m.avversario) {
        const t = (n) => `<span class="team">${crest(n, squadre, 'crest md')}<span>${esc(n)}</span></span>`;
        const a = `${t(casa ? noi : m.avversario)}<span class="vs">VS</span>${t(casa ? m.avversario : noi)}`;
        $('#md-head').innerHTML = a + `<span class="info">${esc([m.competizione, quando].filter(Boolean).join(' · '))}</span>`;
        $('#md-head').hidden = false;
      }
      if (m.note) { $('#md-note').innerHTML = paras(m.note); $('#md-note').hidden = false; }

      if (showConv) {
        $('#md-count').textContent = `${conv.length} giocatori`;
        $('#conv-list').innerHTML = conv.map((p) => link(p, `<span class="n">${esc(num(p)) || '–'}</span><span>${esc(p.nome)}${find(p.nome)?.ruolo ? `<small>${esc(find(p.nome).dettaglio || find(p.nome).ruolo)}</small>` : ''}</span>`, 'cv reveal stagger')).join('');
        $('#coach-conv').textContent = mister ? `Allenatore: ${mister}` : '';
        $('#coach-conv').hidden = !mister;
      }
      if (showForm) {
        // righe dal modulo: 4-4-2 -> [1 portiere, 4, 4, 2]; se il modulo non torna, righe da 4
        let righe = String(m.modulo || '').split(/[^0-9]+/).map(Number).filter((n) => n > 0);
        if (1 + righe.reduce((a, b) => a + b, 0) !== tit.length) {
          righe = [];
          for (let k = tit.length - 1; k > 0; k -= 4) righe.push(Math.min(4, k));
        }
        $('#md-modulo').textContent = m.modulo ? `Modulo ${m.modulo}` : '';
        if (!tit.some((p) => p.capitano)) {
          // in campo la fascia va al capitano; se non gioca, al vice
          const cap = tit.find((p) => find(p.nome)?.capitano) || tit.find((p) => find(p.nome)?.vicecapitano);
          if (cap) cap.capitano = true;
        }
        const linee = [[tit[0]]];
        let k = 1;
        righe.forEach((n) => { linee.push(tit.slice(k, k + n)); k += n; });
        const L = linee.length;
        let html = '<div class="box top"></div><div class="box bot"></div>';
        linee.forEach((linea, li) => {
          const y = 90 - (li * 78) / Math.max(1, L - 1); // portiere in basso, attaccanti in alto
          linea.forEach((p, pi) => {
            const x = ((pi + 1) * 100) / (linea.length + 1);
            const inner = `<span class="j">${esc(num(p)) || ''}${p.capitano ? '<span class="c" title="Capitano">C</span>' : ''}</span><span class="nm">${esc(cognome(p.nome))}</span>`;
            const cls = `pl-dot${li === 0 ? ' gk' : ''}`;
            const sty = `left:${x}%;top:${y}%`;
            html += find(p.nome)
              ? `<a class="${cls}" style="${sty}" href="${scheda('calciatori', find(p.nome))}" title="${esc(p.nome)}">${inner}</a>`
              : `<div class="${cls}" style="${sty}" title="${esc(p.nome)}">${inner}</div>`;
          });
        });
        $('#pitch').innerHTML = html;
        $('#pitch').setAttribute('aria-label', `Formazione: ${tit.map((p) => p.nome).join(', ')}`);
        $('#bench-list').innerHTML = pan.length ? pan.map((p) => `<li><b>${esc(num(p)) || '–'}</b>${find(p.nome) ? `<a href="${scheda('calciatori', find(p.nome))}">${esc(p.nome)}</a>` : esc(p.nome)}</li>`).join('') : '<li>—</li>';
        $('#coach').textContent = mister ? `Allenatore: ${mister}` : '';
        $('#coach').hidden = !mister;
      }
      // schede: se ci sono entrambe, si sceglie quale vedere (parte la formazione)
      const tabs = $('#md-tabs');
      const vista = (v) => {
        $('#md-convocati').hidden = !(showConv && (v === 'c' || !showForm));
        $('#md-formazione').hidden = !(showForm && (v === 'f' || !showConv));
        tabs.querySelectorAll('button').forEach((b) => { b.classList.toggle('on', b.dataset.v === v); b.setAttribute('aria-selected', b.dataset.v === v); });
        watch();
      };
      if (showConv && showForm) {
        tabs.innerHTML = '<button role="tab" data-v="f">Formazione</button><button role="tab" data-v="c">Convocati</button>';
        tabs.hidden = false;
        tabs.addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) vista(b.dataset.v); });
      }
      vista(showForm ? 'f' : 'c');
      $('#md-empty').hidden = showConv || showForm;
    });
  }

  /* ---------- CONTATTI ---------- */
  const contactList = $('#contact-list');
  if (contactList) {
    const mapUrl = (a) => `https://maps.google.com/maps?q=${encodeURIComponent(a)}&z=16&output=embed`;
    const linkUrl = (a) => `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(a)}`;
    // Per Google: niente "snc"/"s.n.c." (lo confonde), aggiunge CAP e provincia se mancano
    const perMappa = (a) => {
      let q = String(a).replace(/\b(snc|s\.n\.c\.?|s\/n)\b/gi, '').replace(/\s*,\s*,/g, ',').replace(/\s+,/g, ',').replace(/\s{2,}/g, ' ').trim();
      if (/catanzaro/i.test(q) && !/\b88\d{3}\b/.test(q)) q = q.replace(/catanzaro/i, '88100 Catanzaro CZ');
      return q + ', Italia';
    };
    const fillMap = (id, titolo, indirizzo, posizione) => {
      const el = $(id);
      if (!el || !indirizzo) return;
      const q = String(posizione || '').trim() || perMappa(indirizzo);
      el.querySelector('.mapbox').innerHTML = `<iframe title="Mappa: ${esc(titolo)}" src="${mapUrl(q)}" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>`;
      el.querySelector('.addr').textContent = indirizzo;
      el.querySelector('.maplink').href = linkUrl(q);
      if (titolo) el.querySelector('h2').textContent = titolo;
      el.hidden = false;
    };
    load('contatti').then((c) => {
      c = c && typeof c === 'object' && !Array.isArray(c) ? c : {};
      fillMap('#map-stadio', c.stadio_nome || 'Stadio', c.stadio_indirizzo, c.stadio_posizione);
      fillMap('#map-sede', 'Sede legale', c.sede_indirizzo, c.sede_posizione);
      const tel = (t) => `<a href="tel:${esc(String(t).replace(/[^+\d]/g, ''))}">${esc(t)}</a>`;
      const rows = arr(c.contatti).filter((x) => x && (x.email || x.telefono));
      if (c.telefono) rows.unshift({ area: 'Telefono', telefono: c.telefono });
      contactList.innerHTML = rows.length ? rows.map((x) => `<div class="ci"><b>${esc(x.area || 'Contatto')}</b>
        ${x.email ? `<a href="mailto:${esc(x.email)}">${esc(x.email)}</a>` : ''}${x.telefono ? tel(x.telefono) : ''}</div>`).join('')
        : '<div class="empty">I contatti saranno pubblicati a breve.</div>';
      modulo(String(c.modulo_chiave || '').trim(), String(c.modulo_script || '').trim());
    });
  }

  /* Modulo "Scrivici": invio tramite Web3Forms all'email della società */
  function modulo(chiave, script) {
    const card = $('#cform-card'), f = $('#cform');
    if (!card || !f || !(chiave || script)) return;
    card.hidden = false;
    const msg = $('#cf-msg'), btn = f.querySelector('button');
    const dì = (t, ok) => { msg.textContent = t; msg.className = 'cf-msg ' + (ok ? 'ok' : 'ko'); };
    f.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (!f.checkValidity()) {
        const bad = f.querySelector(':invalid');
        dì(bad && bad.name === 'privacy' ? 'Per inviare devi accettare l\'informativa privacy.' : 'Controlla i campi obbligatori (*).', false);
        if (bad) bad.focus();
        return;
      }
      const d = Object.fromEntries(new FormData(f));
      if (d.botcheck) return;
      btn.disabled = true; dì('Invio in corso…', true);
      // 1) Google Apps Script (email + bot Telegram + foglio); 2) riserva: Web3Forms (solo email)
      if (script) {
        try {
          const r = await fetch(script, { method: 'POST', body: JSON.stringify({
            nome: d.name, email: d.email, telefono: d.telefono, motivo: d.motivo, messaggio: d.message, privacy: !!d.privacy,
          }) });
          const j = await r.json();
          if (j.success) { f.reset(); dì('✔ Messaggio inviato! Ti risponderemo al più presto. Forza Grifone! 💚💛', true); btn.disabled = false; return; }
        } catch (err) { /* passa alla riserva */ }
      }
      if (!chiave) { dì('Non siamo riusciti a inviare il messaggio. Riprova tra poco o scrivici via email.', false); btn.disabled = false; return; }
      try {
        const r = await fetch('https://api.web3forms.com/submit', {
          method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
          body: JSON.stringify({
            access_key: chiave, subject: `Sito Grifone – ${d.motivo}: ${d.name}`, from_name: 'Sito A.S.D. Grifone Catanzaro',
            replyto: d.email, Nome: d.name, Email: d.email, Telefono: d.telefono || '—', Motivo: d.motivo, Messaggio: d.message,
            botcheck: false,
          }),
        });
        const j = await r.json().catch(() => ({}));
        if (!r.ok || j.success === false) throw new Error(j.message || r.status);
        f.reset(); dì('✔ Messaggio inviato! Ti risponderemo al più presto. Forza Grifone! 💚💛', true);
      } catch (err) {
        dì('Non siamo riusciti a inviare il messaggio. Riprova tra poco o scrivici via email.', false);
      } finally { btn.disabled = false; }
    });
  }

  /* ---------- SPONSOR ---------- */
  const sponsorList = $('#sponsor-list');
  if (sponsorList) {
    load('sponsor').then((s) => {
      const list = arr(s).filter((x) => x && x.nome);
      sponsorList.innerHTML = list.length ? list.map((x) => {
        const inner = x.logo ? `<img src="${esc(img(x.logo))}" alt="${esc(x.nome)}" loading="lazy">` : esc(x.nome);
        return x.link
          ? `<a class="pl reveal stagger" href="${esc(x.link)}" target="_blank" rel="noopener" title="${esc(x.nome)}">${inner}</a>`
          : `<div class="pl reveal stagger" title="${esc(x.nome)}">${inner}</div>`;
      }).join('') : '<div class="empty" style="grid-column:1/-1">Spazio riservato ai partner del Grifone.</div>';
      watch(sponsorList);
    });
  }
}
