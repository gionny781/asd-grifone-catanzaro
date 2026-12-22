#!/usr/bin/env python3
"""Genera le pagine HTML del sito con header e footer comuni.
Uso: python3 tools/build.py  (dalla cartella del repository)
I contenuti (news, foto, squadra...) NON sono qui: stanno in data/*.json e si gestiscono da Pages CMS."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TT = "fb7bef38-b96a-496d-a2a6-3963b61bf1c1"  # ID widget Tuttocampo

SOCIAL = [
    ("WhatsApp", "https://whatsapp.com/channel/0029VbEVJ0NFHWpy3qgSgl10"),
    ("Facebook", "https://www.facebook.com/profile.php?id=100087152842746"),
    ("Instagram", "https://instagram.com/asdgrifonecz"),
    ("TikTok", "https://www.tiktok.com/@a.s.d.grifone.cat"),
    ("YouTube", "https://www.youtube.com/@asdgrifonecatanzaro6020"),
]
MENU = [
    ("index.html", "Home"),
    ("news.html", "News"),
    ("partita.html", "Partita"),
    ("classifica.html", "Classifica"),
    ("squadra.html", "Squadra"),
    ("societa.html", "Società"),
    ("galleria.html", "Foto e video"),
    ("partner.html", "Partner"),
    ("contatti.html", "Contatti"),
]


def tc(chiave, html):
    """Riquadro dati Tuttocampo: il sito lo riempie con la sua grafica, il widget resta di riserva."""
    return f'<div class="tcbox" data-tc="{chiave}"><div class="tc-own" hidden></div>{html}</div>'


def widget(kind, title, h, pad=False, mini=False):
    if mini:  # versione rimpicciolita (Home): l'iframe resta 500px e viene scalato
        return (f'<div class="widget mini"><div class="wscale" style="--h:{h}px"><iframe title="{title}" '
                f'src="https://www.tuttocampo.it/WidgetV2/{kind}/{TT}" width="500" height="{h}" scrolling="no" loading="lazy"></iframe></div></div>')
    return (f'<div class="widget{" pad" if pad else ""}"><iframe title="{title}" '
            f'src="https://www.tuttocampo.it/WidgetV2/{kind}/{TT}" height="{h}" scrolling="no" loading="lazy"></iframe></div>')


def page_head(title, intro):
    return f'''<section class="phero"><div class="wrap">
  <h1 class="reveal">{title}</h1>
  <p class="reveal">{intro}</p>
</div></section>'''


def layout(file, title, desc, body):
    social = "\n    ".join(f'<a href="{u}" target="_blank" rel="noopener">{n}</a>' for n, u in SOCIAL)
    menu = "\n    ".join(
        f'<a href="{f}"{" class=\"on\" aria-current=\"page\"" if f == file else ""}>{n}</a>' for f, n in MENU)
    fmenu = "\n      ".join(f'<a href="{f}">{n}</a>' for f, n in MENU[1:])
    full_title = "A.S.D. Grifone Catanzaro – Sito ufficiale" if file == "index.html" else f"{title} – A.S.D. Grifone Catanzaro"
    return f'''<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{full_title}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{full_title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="images/logo.png">
<meta name="theme-color" content="#0B5A2C">
<link rel="icon" href="images/favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Oswald:wght@500;600;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="css/style.css">
<script>document.documentElement.classList.add('chk');setTimeout(function(){{document.documentElement.classList.remove('chk')}},2500)</script>
</head>
<body data-page="{file.replace(".html", "")}">

<div class="topbar"><div class="wrap">
  <span class="f-sede">Via Ventotto Ottobre snc – Catanzaro</span>
  <nav class="social" aria-label="Social">
    {social}
  </nav>
</div></div>

<header id="top"><div class="wrap">
  <a class="brand" href="index.html">
    <img src="images/logo.png" alt="Stemma A.S.D. Grifone Catanzaro">
    <span><b>Grifone</b><small>A.S.D. Catanzaro</small></span>
  </a>
  <button class="burger" aria-label="Apri il menu" aria-expanded="false" aria-controls="menu"><span></span><span></span><span></span></button>
  <nav class="menu" id="menu" aria-label="Menu principale">
    {menu}
  </nav>
</div></header>

<main>
{body}
</main>

<footer>
  <div class="wrap top">
    <div class="fbrand">
      <img src="images/logo.png" alt="Stemma A.S.D. Grifone Catanzaro">
      <div><div class="ftitle">A.S.D. Grifone Catanzaro</div><div class="fsub">Omnia pro tibi, nihil sine te</div></div>
    </div>
    <div class="fcol"><span class="h">Dove siamo</span><span class="f-sede">Via Ventotto Ottobre snc – Catanzaro</span><span class="f-email"></span></div>
    <div class="fcol"><span class="h">Il sito</span>
      {fmenu}
    </div>
    <div class="fcol"><span class="h">Seguici</span>
      {social.replace(chr(10) + "    ", chr(10) + "      ")}
    </div>
  </div>
  <div class="wrap copy">© <span id="anno">2026</span> A.S.D. Grifone Catanzaro · Dati partite: Tuttocampo.it · <a href="privacy.html">Privacy e cookie</a> · <button type="button" class="cookie-pref">Preferenze cookie</button></div>
</footer>

<a class="totop" href="#top" aria-label="Torna su"><svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 15l6-6 6 6" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg></a>

<div class="modal" id="modal" hidden>
  <div class="modal-bg" data-close></div>
  <div class="modal-box" role="dialog" aria-modal="true" aria-labelledby="modal-title">
    <button class="modal-x" data-close aria-label="Chiudi">×</button>
    <div id="modal-body"></div>
  </div>
</div>

<div class="cookie" id="cookie" role="dialog" aria-label="Consenso ai cookie" hidden>
  <p><b>Cookie statistici</b> Usiamo Google Analytics per contare le visite in forma aggregata e migliorare il sito. Lo attiviamo solo se accetti. <a href="privacy.html">Privacy e cookie</a></p>
  <div class="cookie-b"><button type="button" data-c="no">Rifiuta</button><button type="button" data-c="si">Accetta</button></div>
</div>
<script src="js/main.js"></script>
<script src="js/natale.js" defer></script>
<script data-goatcounter="https://grifonecz.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>
</body>
</html>
'''


CAR = """<section class="blk carousel-sec" data-carousel="{where}" hidden><div class="wrap">
  <div class="sec-h reveal"><h2 class="car-title">Le immagini del Grifone</h2></div>
  <div class="car-slot"></div>
</div></section>"""

PAGES = {}

PAGES["index.html"] = ("Home", "Sito ufficiale dell'A.S.D. Grifone Catanzaro: prossima partita, risultati, classifica, news e foto della squadra giallo-verde.", f'''<section class="hero">
  <div class="wrap">
    <div class="hero-txt">
      <span class="tag reveal">Calcio dilettantistico · Catanzaro</span>
      <h1 class="reveal">Omnia pro tibi,<br><span>nihil sine te</span></h1>
      <p class="reveal">Tutto per te, niente senza di te. Il sito ufficiale del Grifone: partite, classifica, news e la vita della società in giallo e verde.</p>
      <div class="btns reveal">
        <a class="btn g" href="classifica.html">Classifica</a>
        <a class="btn o" href="squadra.html">La squadra</a>
      </div>
    </div>
    <div class="hero-logo"><img src="images/logo.png" alt="" aria-hidden="true"></div>
  </div>
</section>

<section class="team-top" id="team-block" hidden><div class="wrap">
  <figure class="teamphoto reveal">
    <img class="blurbg" id="team-bg" src="" alt="" aria-hidden="true"><img class="main" id="team-img" src="" alt="Foto di squadra dell'A.S.D. Grifone Catanzaro">
    <figcaption><span class="oswald" id="team-cap">La nostra squadra</span><a class="btn g" href="squadra.html">Scopri la rosa</a></figcaption>
  </figure>
</div></section>

<div class="wrap match-mini" id="partite">
  <div class="grid2">
    <div class="card gy reveal">
      <div class="card-h"><h2>Prossima partita</h2></div>
      <a class="nm-card" id="next-card" href="partita.html" hidden></a>
      <div id="next-w">{widget("ProssimaPartita", "Prossima partita del Grifone", 350, mini=True)}</div>
    </div>
    <div class="card gr reveal">
      <div class="card-h"><h2>Ultimo risultato</h2></div>
      {tc("ultima", widget("Partita", "Ultimo risultato del Grifone", 350, mini=True))}
    </div>
  </div>
</div>


<section class="wa-cta"><div class="wrap"><a class="wa-box reveal" href="https://whatsapp.com/channel/0029VbEVJ0NFHWpy3qgSgl10" target="_blank" rel="noopener">
  <span class="wa-ic" aria-hidden="true"><svg viewBox="0 0 24 24" width="34" height="34"><path fill="currentColor" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm0 18.2a8.2 8.2 0 0 1-4.2-1.1l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.2-.4.2-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.7 11.8 11.8 0 0 0 4.5 4c1.7.7 2.3.8 3.2.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.2-1.2-.1-.1-.3-.2-.5-.3z"/></svg></span>
  <span class="wa-t"><b>Segui il Grifone su WhatsApp</b><span>Convocati, risultati e news direttamente sul telefono. Attiva la campanella 🔔</span></span>
  <span class="wa-btn">Iscriviti</span>
</a></div></section>

<section class="md-home" id="md-home" hidden><div class="wrap"><a class="md-banner reveal" href="partita.html"></a></div></section>

{CAR.format(where="home")}

<section class="blk"><div class="wrap">
  <div class="sec-h reveal"><h2>Ultime news</h2><a href="news.html">Tutte le news →</a></div>
  <div class="news" id="news-list" data-limit="3"></div>
</div></section>

<section class="blk" id="about-block" hidden><div class="wrap">
  <div class="about reveal">
    <img src="images/logo.png" alt="" aria-hidden="true">
    <div>
      <h2>Chi siamo</h2>
      <p id="about-teaser"></p>
      <a class="btn g" href="societa.html">La società</a>
    </div>
  </div>
</div></section>

<section class="dark-sec" id="home-gallery" hidden><div class="wrap">
  <div class="sec-h reveal"><h2>Ultime <span>foto</span></h2><a href="galleria.html">Tutta la gallery →</a></div>
  <div class="photos" id="photo-list" data-limit="4"></div>
</div></section>

<section class="partners"><div class="wrap">
  <h2 class="reveal">I nostri partner</h2>
  <div class="plogos" id="sponsor-list"></div>
</div></section>''')

PAGES["news.html"] = ("News", "Tutte le news dell'A.S.D. Grifone Catanzaro.", page_head("News", "Notizie, comunicati e aggiornamenti dal mondo Grifone.") + '''
<section class="blk"><div class="wrap">
  <div class="filters" id="news-filters"></div>
  <div class="news" id="news-list" data-limit="9"></div>
  <button class="more" id="news-more" hidden>Mostra altre news</button>
</div></section>''')

PAGES["classifica.html"] = ("Classifica", "Classifica, risultati e marcatori del campionato dell'A.S.D. Grifone Catanzaro.", page_head("Classifica e risultati", "Dati aggiornati automaticamente da Tuttocampo.") + f'''
<section class="blk"><div class="wrap">
  <div class="grid2">
    <div class="card gy reveal">
      <div class="card-h"><h2>Prossima partita</h2></div>
      {tc("prossima", widget("ProssimaPartita", "Prossima partita del Grifone", 350))}
    </div>
    <div class="card gr reveal">
      <div class="card-h"><h2>Ultimo risultato</h2></div>
      {tc("ultima", widget("Partita", "Ultimo risultato del Grifone", 350))}
    </div>
  </div>
</div></section>
<section class="blk"><div class="wrap">
  <div class="grid2">
    <div class="card reveal">
      <div class="card-h dark"><h2>Classifica</h2></div>
      {tc("classifica", widget("Classifica", "Classifica del campionato", 800, True))}
    </div>
    <div class="stack2">
      <div class="card gr reveal">
        <div class="card-h"><h2>Risultati</h2></div>
        {tc("risultati", widget("Risultati", "Risultati del campionato", 600))}
      </div>
    </div>
  </div>
</div></section>
<section class="blk pb"><div class="wrap">
  <div class="card gy reveal narrow">
    <div class="card-h"><h2>Classifica marcatori</h2></div>
    {tc("marcatori", widget("Marcatori", "Classifica marcatori", 700))}
  </div>
</div></section>''')

PAGES["squadra.html"] = ("Squadra", "La rosa e lo staff tecnico dell'A.S.D. Grifone Catanzaro.", page_head("La squadra", "I calciatori e lo staff tecnico del Grifone.") + '''
<section class="blk" id="team-block" hidden><div class="wrap">
  <figure class="teamphoto reveal"><img class="blurbg" id="team-bg" src="" alt="" aria-hidden="true"><img class="main" id="team-img" src="" alt="Foto di squadra dell'A.S.D. Grifone Catanzaro"><figcaption><span class="oswald" id="team-cap">La nostra squadra</span></figcaption></figure>
</div></section>
<section class="blk"><div class="wrap" id="rosa"></div></section>
<section class="blk pb"><div class="wrap">
  <div class="sec-h reveal"><h2>Staff tecnico</h2></div>
  <div class="people" id="staff-tecnico"></div>
</div></section>''')

PAGES["societa.html"] = ("Società", "Chi siamo: storia, dirigenza e contatti dell'A.S.D. Grifone Catanzaro.", page_head("La società", "Chi siamo, chi guida il Grifone e dove trovarci.") + '''
<section class="blk"><div class="wrap cols">
  <div class="main">
    <div class="sec-h reveal"><h2>Chi siamo</h2></div>
    <div class="prose reveal" id="chi-siamo"></div>
  </div>
  <aside class="side">
    <div class="card gy reveal">
      <div class="card-h"><h2>Scheda</h2></div>
      <dl class="facts" id="facts"></dl>
    </div>
  </aside>
</div></section>
<section class="blk pb"><div class="wrap">
  <div class="sec-h center reveal"><h2>Organigramma</h2></div>
  <div class="org" id="staff-dirigenza"></div>
</div></section>''')

PAGES["galleria.html"] = ("Foto e video", "Foto e video delle partite dell'A.S.D. Grifone Catanzaro.", page_head("Foto e video", "Le immagini e i video delle nostre partite.") + '''
<section class="dark-sec flat"><div class="wrap">
  <div class="album-bar" id="album-bar" hidden>
    <span class="oswald">Stagione / album</span>
    <div class="filters dark" id="album-filters" role="tablist" aria-label="Scegli l'album"></div>
  </div>
  <h2 class="album-title oswald" id="album-title" hidden></h2>
  <div class="sec-h reveal" id="video-h"><h2>Video</h2></div>
  <div class="videos" id="video-list"></div>
  <div class="sec-h reveal" style="margin-top:40px" id="gal-h"><h2>Fotogallery</h2></div>
  <div class="gal-list" id="gal-list"></div>
</div></section>''')

PAGES["partner.html"] = ("Partner", "I partner e gli sponsor che sostengono l'A.S.D. Grifone Catanzaro.", page_head("I nostri partner", "Le aziende che sostengono il Grifone, dentro e fuori dal campo.") + '''
<section class="partners"><div class="wrap">
  <div class="plogos big" id="sponsor-list"></div>
  <div class="cta reveal">
    <h2>Diventa partner del Grifone</h2>
    <p>Vuoi legare il nome della tua attività alla squadra? Scrivici sui nostri canali social.</p>
    <a class="btn g" href="https://www.facebook.com/profile.php?id=100087152842746" target="_blank" rel="noopener">Contattaci su Facebook</a>
  </div>
</div></section>''')

PAGES["contatti.html"] = ("Contatti", "Contatti, sede legale e campo di gioco dell'A.S.D. Grifone Catanzaro.", page_head("Contatti", "Dove trovarci e come scriverci.") + '''
<section class="blk pb"><div class="wrap">
  <div class="contacts">
    <div class="card gr reveal map-card" id="map-stadio" hidden>
      <div class="mapbox"></div>
      <div class="map-info"><h2>Stadio</h2><p class="addr"></p><a class="maplink" target="_blank" rel="noopener">Apri in Google Maps →</a></div>
    </div>
    <div class="card gy reveal map-card" id="map-sede" hidden>
      <div class="mapbox"></div>
      <div class="map-info"><h2>Sede legale</h2><p class="addr"></p><a class="maplink" target="_blank" rel="noopener">Apri in Google Maps →</a></div>
    </div>
    <div class="card reveal">
      <div class="card-h dark"><h2>Contatti utili</h2></div>
      <div class="clist" id="contact-list"></div>
    </div>
  </div>
  <div class="card reveal cform-card" id="cform-card" hidden>
    <div class="card-h dark"><h2>Scrivici</h2></div>
    <form class="cform" id="cform" novalidate>
      <p class="cf-intro">Compila il modulo: ti rispondiamo il prima possibile.</p>
      <div class="cf-row">
        <label>Nome e cognome *<input name="name" required autocomplete="name" maxlength="80"></label>
        <label>Email *<input name="email" type="email" required autocomplete="email" maxlength="120"></label>
      </div>
      <div class="cf-row">
        <label>Telefono<input name="telefono" type="tel" autocomplete="tel" maxlength="30"></label>
        <label>Motivo *<select name="motivo" required>
          <option value="">Scegli…</option><option>Informazioni</option><option>Voglio giocare nel Grifone</option>
          <option>Sponsor e collaborazioni</option><option>Stampa e media</option><option>Altro</option></select></label>
      </div>
      <label>Messaggio *<textarea name="message" rows="5" required maxlength="3000"></textarea></label>
      <input type="checkbox" name="botcheck" class="cf-hp" tabindex="-1" autocomplete="off">
      <label class="cf-ok"><input type="checkbox" name="privacy" required> <span>Ho letto l\'<a href="privacy.html" target="_blank">informativa privacy</a> e acconsento all\'uso dei miei dati per ricevere una risposta. *</span></label>
      <div class="cf-foot"><button class="btn g" type="submit">Invia messaggio</button><p class="cf-msg" id="cf-msg" role="status"></p></div>
    </form>
  </div>
</div></section>''')

PAGES["persona.html"] = ("Scheda", "Scheda di un tesserato dell'A.S.D. Grifone Catanzaro.", '''<section class="phero"><div class="wrap">
  <h1 id="p-ruolo">Scheda</h1>
  <p id="p-nome-h"></p>
</div></section>
<section class="blk pb"><div class="wrap">
  <a class="back" id="p-back" href="societa.html">← Torna indietro</a>
  <div class="scheda" id="scheda">
    <div class="empty">Caricamento…</div>
  </div>
  <nav class="pnav" id="p-nav" aria-label="Altri tesserati"></nav>
</div></section>''')

PAGES["partita.html"] = ("Partita", "Convocati e formazione della prossima partita dell'A.S.D. Grifone Catanzaro.", '''<section class="phero"><div class="wrap">
  <h1 class="reveal">Matchday</h1>
  <p class="reveal" id="md-sub">Convocati e formazione della prossima partita.</p>
</div></section>
<section class="blk pb"><div class="wrap">
  <div class="md-head reveal" id="md-head" hidden></div>
  <div class="md-tabs" id="md-tabs" role="tablist" hidden></div>
  <div id="md-convocati" hidden>
    <div class="sec-h reveal"><h2>Convocati</h2><span class="md-count" id="md-count"></span></div>
    <div class="conv" id="conv-list"></div>
    <p class="coach" id="coach-conv" hidden></p>
  </div>
  <div id="md-formazione" hidden>
    <div class="sec-h reveal"><h2>Formazione</h2><span class="md-count" id="md-modulo"></span></div>
    <div class="form-wrap">
      <div class="pitch reveal" id="pitch" role="img" aria-label="Formazione in campo"></div>
      <div class="bench reveal"><h3>Panchina</h3><ol id="bench-list"></ol><p class="coach" id="coach"></p></div>
    </div>
  </div>
  <p class="md-note" id="md-note" hidden></p>
  <div class="empty" id="md-empty" hidden>Convocati e formazione saranno pubblicati prima della partita.</div>
</div></section>''')

PAGES["privacy.html"] = ("Privacy e cookie", "Informativa privacy e cookie del sito dell'A.S.D. Grifone Catanzaro.", page_head("Privacy e cookie", "Come trattiamo i dati di chi visita questo sito.") + '''
<section class="blk pb"><div class="wrap prose legal reveal">
<h2>Titolare del trattamento</h2>
<p>A.S.D. Grifone Catanzaro – email: <span class="f-email">comunicazioni@asdgrifonecz.it</span>.</p>

<h2>Quali dati raccogliamo</h2>
<p>Il sito non ha aree riservate. Raccogliamo dati personali solo se ci scrivi: via email oppure con il <b>modulo della pagina Contatti</b> (nome, email, telefono se lo indichi, motivo e messaggio). Questi dati servono solo a risponderti, non vengono usati per pubblicità né ceduti a terzi e li cancelliamo quando non servono più.</p>
<p>Il modulo viene inviato tramite <b>Web3Forms</b>, un servizio che si limita a recapitare il messaggio alla nostra casella email della società.</p>

<h2>Cookie tecnici</h2>
<p>Il sito salva nel tuo browser solo la scelta che fai sul banner dei cookie. Non serve il consenso ed è indispensabile per ricordare la tua scelta.</p>

<h2>Cookie statistici (Google Analytics 4)</h2>
<p>Solo se premi <b>Accetta</b> attiviamo Google Analytics 4, fornito da Google Ireland Ltd, per sapere in forma aggregata quante persone visitano il sito, quali pagine leggono e da quale dispositivo. Google Analytics 4 non registra né conserva gli indirizzi IP. I cookie usati (<code>_ga</code>, <code>_ga_*</code>) durano al massimo 2 anni. I dati possono essere trattati da Google anche negli Stati Uniti, nell'ambito dell'EU-U.S. Data Privacy Framework. Non usiamo i dati per pubblicità o profilazione e non li incrociamo con altri dati.</p>
<p>Se premi <b>Rifiuta</b>, Google Analytics non viene caricato. Puoi cambiare idea in qualsiasi momento con il pulsante qui sotto o con "Preferenze cookie" in fondo a ogni pagina.</p>
<p><button type="button" class="btn g cookie-pref">Modifica le preferenze cookie</button></p>

<h2>Statistiche anonime (GoatCounter)</h2>
<p>Per contare le visite usiamo anche <b>GoatCounter</b>, un servizio di statistiche che non usa cookie, non salva l'indirizzo IP e non crea profili: registra solo in forma anonima e aggregata la pagina visitata, il sito di provenienza, il tipo di dispositivo e la nazione. Non permettendo di identificare i visitatori, è attivo per tutti e non richiede il consenso.</p>

<h2>Contenuti di altri siti</h2>
<p>Alcune pagine mostrano contenuti di terze parti: risultati e classifiche di <b>Tuttocampo</b>, mappe di <b>Google Maps</b> e collegamenti a <b>WhatsApp</b>, <b>YouTube</b>, <b>Facebook</b>, <b>Instagram</b> e <b>TikTok</b>. Questi servizi possono usare propri cookie secondo le loro informative, che ti invitiamo a consultare.</p>

<h2>I tuoi diritti</h2>
<p>Puoi chiederci accesso, rettifica, cancellazione o limitazione dei tuoi dati e opporti al trattamento (artt. 15-22 GDPR) scrivendo all'email indicata sopra. Hai anche il diritto di presentare reclamo al Garante per la protezione dei dati personali (<a href="https://www.garanteprivacy.it" target="_blank" rel="noopener">garanteprivacy.it</a>).</p>
<p><small>Ultimo aggiornamento: dicembre 2026.</small></p>
</div></section>''')

for f, (title, desc, body) in PAGES.items():
    (ROOT / f).write_text(layout(f, title, desc, body), encoding="utf-8")
    print("scritto", f)
