"""Pubblica in automatico su Facebook e Instagram la locandina e i convocati della partita,
quando nel pannello (⚽ Partita) sono attive le spunte "social_locandina" / "social_convocati".
Ogni grafica viene pubblicata una sola volta (registro in data/.social.json).
Serve il secret META_PAGE_TOKEN (token permanente della Pagina ASD Grifone Catanzaro)."""
import hashlib, json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grafiche  # noqa: E402
import telegram  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "data" / ".social.json"
PARTITA = ROOT / "data" / "partita.json"
SITO = "https://www.asdgrifonecz.it/"
API = "https://graph.facebook.com/v25.0/"
TOKEN = os.environ.get("META_PAGE_TOKEN", "").strip()
TAG = "#grifonecatanzaro #OmniaProTibiNihilSineTe #terzacategoria #calciodilettantistico #calabria #catanzaro"


def graph(metodo, percorso, **param):
    param["access_token"] = TOKEN
    dati = urllib.parse.urlencode(param).encode()
    url = API + percorso
    req = urllib.request.Request(url + ("?" + dati.decode() if metodo == "GET" else ""),
                                 data=None if metodo == "GET" else dati, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        err = json.loads(e.read() or b"{}").get("error", {})
        raise RuntimeError(f"Meta: {err.get('message', e)}")


def git(*a):
    subprocess.run(["git", *a], cwd=ROOT, check=True)


def pubblica_file(files):
    """Mette online le immagini sul sito e aspetta che siano raggiungibili (servono a Instagram)."""
    git("add", *files)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode:  # c'è qualcosa di nuovo
        git("commit", "-qm", "Grafiche per i social")
        git("pull", "-q", "--rebase", "origin", "main")
        git("push", "-q")
    if os.environ.get("GH_TOKEN"):
        subprocess.run(["gh", "api", "-X", "POST", f"repos/{os.environ.get('GITHUB_REPOSITORY')}/pages/builds"], cwd=ROOT)
    for f in files:
        for _ in range(60):  # fino a 10 minuti
            try:
                with urllib.request.urlopen(SITO + f, timeout=20) as r:
                    if r.status == 200:
                        break
            except Exception:
                pass
            time.sleep(10)
        else:
            raise RuntimeError(f"immagine non ancora online: {f}")


def ig_pubblica(ig, url, testo):
    c = graph("POST", f"{ig}/media", image_url=url, caption=testo)["id"]
    for _ in range(30):
        stato = graph("GET", c, fields="status_code").get("status_code")
        if stato == "FINISHED":
            break
        if stato == "ERROR":
            raise RuntimeError("Instagram non ha accettato l'immagine")
        time.sleep(5)
    return graph("POST", f"{ig}/media_publish", creation_id=c)["id"]


FRASI_RIS = {
    "VITTORIA": [
        "Tre punti meritati! Il Grifone vola! 🦅💚💛",
        "Vittoria! Grande prova di tutta la squadra! 💪",
        "Che bella giornata per il Grifone! 🔥",
        "Cuore, grinta e tre punti: avanti così! 🦅",
        "Vittoria di squadra, vittoria di tutti! 💚💛",
        "Il lavoro paga: arrivano tre punti pesanti! ⚽",
        "Si festeggia! Bravi ragazzi! 🎉",
        "Partita giocata con il cuore: vittoria! 🦅",
    ],
    "PAREGGIO": [
        "Un punto che muove la classifica. Avanti così! 💚💛",
        "Pareggio combattuto fino all'ultimo minuto. ⚽",
        "Un punto e tanta voglia di migliorare. 🦅",
        "Si divide la posta: testa già alla prossima! 💪",
        "Partita equilibrata, un punto da cui ripartire. 💚💛",
        "Muoviamo la classifica: il cammino continua! 🦅",
    ],
    "SCONFITTA": [
        "Testa alta ragazzi, si riparte da domenica prossima. 💚💛",
        "Non è andata come volevamo, ma il gruppo c'è. Avanti! 🦅",
        "Oggi è andata male: si lavora per rialzarsi subito. 💪",
        "Una sconfitta non cambia chi siamo. Forza Grifone! 💚💛",
        "Si cade per imparare a rialzarsi. Testa alla prossima! 🦅",
        "Giornata storta, ma la stagione è lunga. Uniti si riparte! ⚽",
    ],
}
FRASI_FOTO = [
    "Le immagini della nostra giornata in campo 📸",
    "Qualche scatto dal campo: che gruppo! 🦅",
    "Momenti di calcio, momenti di Grifone 📸💚💛",
    "Le emozioni della partita, in qualche foto 📸",
    "Ecco i nostri grifoni in azione! ⚽",
    "Cuore, sudore e passione: le foto della giornata 📸",
    "Dal campo con il cuore giallo e verde 💚💛",
    "Un po' di immagini per rivivere la giornata 📸🦅",
    "Grinta e sorrisi: questo è il Grifone! 📸",
    "Scatti dal campo: grazie a tutti per il sostegno! 💚💛",
]


def scegli(reg, chiave, lista):
    """Frase a caso, ma diversa dalle ultime usate."""
    import random
    usate = reg.setdefault("_frasi_usate", {}).setdefault(chiave, [])
    libere = [f for f in lista if f not in usate] or lista
    f = random.choice(libere)
    usate.append(f)
    del usate[:-max(1, len(lista) // 2)]
    return f


FRASI = {
    "locandina": [
        "Il Grifone è pronto a spiccare il volo! 🦅",
        "Novanta minuti col cuore giallo e verde. 💚💛",
        "Ogni partita è una finale: venite a sostenerci! 🔥",
        "Uniti si vince: il dodicesimo uomo siete voi! 📣",
        "Testa, cuore e gambe: si torna in campo! ⚽",
        "Fischio d'inizio in arrivo: non mancate! ⏱️",
        "Il campo ci aspetta, voi pure! 🏟️",
        "Omnia pro tibi, nihil sine te: tutto per te, niente senza di te. 🦅",
    ],
    "convocati": [
        "Le scelte del mister sono fatte: ora parla il campo! 🦅",
        "Ecco i grifoni pronti a lottare su ogni pallone. 💪",
        "Pronti a dare tutto per questa maglia. 💚💛",
        "Squadra fatta, testa alla gara! 🔥",
        "Questi i nostri guerrieri per la prossima battaglia. ⚔️",
        "Concentrazione massima: si gioca! ⚽",
        "Il gruppo è pronto, forza ragazzi! 🦅",
        "Uno per tutti, tutti per il Grifone! 💚💛",
    ],
}


def tag(x):
    (na, _), (nb, _) = x["a"], x["b"]
    via = {"citta", "di", "asd", "ssd", "calcio", "sportiva", "a", "s", "d"}

    def sigla(n):
        if n == grafiche.NOI:
            return "Grifone"
        parole = [w for w in grafiche.slug(n).split("-") if w and w not in via and not w.isdigit()]
        return "".join(w.capitalize() for w in parole)
    return " ".join([f"#{sigla(na)}{sigla(nb)}", "#ForzaGrifone", TAG, "#matchday #calcio"])


def testo(tipo, x):
    (na, _), (nb, _) = x["a"], x["b"]
    m = x["m"]
    d = x["d"]
    quando = f'📅 {grafiche.GIORNI[d.weekday()].capitalize()} {d.day} {grafiche.MESI[d.month - 1].lower()} · ore {m.get("ora", "")}'
    dove = f'📍 {m.get("campo", "")}' if m.get("campo") else None
    g = f'{x["giornata"]}ª giornata · ' if x["giornata"] else ""
    lista = FRASI[tipo]
    frase = lista[int(hashlib.md5(f'{tipo}{d}'.encode()).hexdigest(), 16) % len(lista)]  # cambia a ogni partita
    extra = str(m.get("testo_social") or "").strip() or None
    if tipo == "locandina":
        righe = [frase, "", f"⚽ {g}Terza Categoria – Girone D", f"🆚 {na} – {nb}", quando, dove,
                 "🎟️ Ingresso libero, vi aspettiamo! 💚💛" if x["casa"] else "💚💛 Forza Grifone!"]
    else:
        righe = [frase, "", f"📋 I convocati per {na} – {nb}", quando, dove,
                 f'🧢 Allenatore: {x["mister"]}' if x["mister"] else None]
    righe += [extra, "", "📲 Seguici anche sul canale WhatsApp del Grifone e su www.asdgrifonecz.it", "", tag(x)]
    return "\n".join(r for r in righe if r is not None)


def aggiungi_news(tipo, x, foto, caption):
    """Mette la grafica anche tra le news del sito; sparisce da sola il giorno dopo la partita."""
    from datetime import timedelta
    f = ROOT / "data" / "news.json"
    news = json.loads(f.read_text()) if f.exists() else []
    if any(isinstance(n, dict) and n.get("foto") == foto for n in news):
        return
    (na, _), (nb, _) = x["a"], x["b"]
    righe = [r for r in caption.split("\n") if not r.startswith("#") and "Seguici anche" not in r]
    corpo = "\n".join(righe).strip()
    news.insert(0, {
        "titolo": f"{'Convocati' if tipo == 'convocati' else 'Prossima partita'}: {na} – {nb}",
        "data": date.today().isoformat(),
        "categoria": "Prossima partita",
        "foto": foto,
        "sommario": righe[0] if righe else "",
        "testo": corpo,
        "temporanea": False,
        "scade_il": (x["d"] + timedelta(days=1)).isoformat(),
    })
    f.write_text(json.dumps(news, ensure_ascii=False, indent=1) + "\n")


def aggiungi_news_risultato(x, foto, caption):
    """Il risultato resta tra le news (è la cronaca della stagione)."""
    f = ROOT / "data" / "news.json"
    news = json.loads(f.read_text()) if f.exists() else []
    if any(isinstance(n, dict) and n.get("foto") == foto for n in news):
        return
    (na, _), (nb, _) = x["a"], x["b"]
    righe = [r for r in caption.split("\n") if not r.startswith("#") and "Seguici anche" not in r]
    news.insert(0, {"titolo": f'{na} {x["gc"]}-{x["go"]} {nb}', "data": x["d"].isoformat(), "categoria": "Prima squadra",
                    "foto": foto, "sommario": righe[0] if righe else "", "testo": "\n".join(righe).strip(),
                    "temporanea": False})
    f.write_text(json.dumps(news, ensure_ascii=False, indent=1) + "\n")


def prova():
    """Solo grafiche, senza pubblicare: per controllare che tutto funzioni."""
    files = []
    for tipo in ("locandina", "convocati"):
        try:
            f = grafiche.crea(tipo); files += f.values(); print(tipo, f)
        except Exception as e:
            print("errore", tipo, e, file=sys.stderr)
    if files:
        pubblica_file(files)
        for f in files: print(SITO + f)


def leggi(nome, vuoto):
    f = ROOT / "data" / nome
    try:
        return json.loads(f.read_text())
    except Exception:
        return vuoto


def nostra(tc, giorno):
    """La partita del Grifone in quel giorno (±1), da Tuttocampo."""
    for g in tc.get("giornate", []):
        for p in g.get("partite", []):
            if (p["casa"].get("noi") or p["ospite"].get("noi")) and p.get("data"):
                if abs((date.fromisoformat(p["data"][:10]) - giorno).days) <= 1:
                    return g["n"], p
    return None, None


def compiti(m, reg, tc, gallery):
    """Elenco di quello che c'è da pubblicare (senza toccare niente)."""
    out = []
    oggi = date.today()
    if m.get("avversario") and m.get("data") and date.fromisoformat(str(m["data"])[:10]) >= oggi:
        base = f'|{str(m["data"])[:10]}|{m["avversario"]}'
        if m.get("social_locandina") and "locandina" + base not in reg:
            out.append(("locandina", "locandina" + base, None))
        if m.get("social_convocati") and m.get("convocati") and "convocati" + base not in reg:
            out.append(("convocati", "convocati" + base, None))
    u = tc.get("ultima") or {}
    if m.get("social_risultato") and re.search(r"terminat", u.get("stato", ""), re.I) and u.get("data"):
        d = date.fromisoformat(u["data"][:10])
        avv = u["ospite"]["nome"] if u["casa"].get("noi") else u["casa"]["nome"]
        chiave = f"risultato|{d}|{avv}"
        dal = tc.get("ultima_terminata_dal")
        maturo = dal and (datetime.now() - datetime.fromisoformat(dal)).total_seconds() >= 30 * 60
        if (oggi - d).days <= 3 and chiave not in reg and maturo:
            out.append(("risultato", chiave, None))
    marcate = set(leggi(".watermark.json", []))
    for i, g in enumerate(gallery if isinstance(gallery, list) else []):
        if not isinstance(g, dict) or not g.get("social"):
            continue
        foto = [x.get("immagine") for x in g.get("foto_didascalia") or [] if isinstance(x, dict)] + list(g.get("foto") or [])
        foto = [f.lstrip("/") for f in foto if f][:10]
        if not foto:
            continue
        chiave = "galleria|" + hashlib.sha1("|".join(foto).encode()).hexdigest()[:12]
        if chiave in reg:
            continue
        pronte = all((ROOT / f).exists() and hashlib.sha256((ROOT / f).read_bytes()).hexdigest() in marcate for f in foto)
        if pronte:  # aspetto che il logo sia stato messo su tutte le foto
            out.append(("galleria", chiave, i))
    return out


def testo_risultato(reg, tc, x):
    (na, _), (nb, _) = x["a"], x["b"]
    noi_casa = x["a"][0] == grafiche.NOI
    mk = x["mk_a"] if noi_casa else x["mk_b"]
    righe = [scegli(reg, x["esito"], FRASI_RIS[x["esito"]]), "",
             "🏁 Risultato finale" + (f' · {x["giornata"]}ª giornata' if x["giornata"] else ""),
             f'{na} {x["gc"]} – {x["go"]} {nb}']
    if mk:
        righe.append("⚽ " + ", ".join(mk))
    p = tc.get("prossima") or {}
    if p.get("casa") and p.get("data"):
        d = date.fromisoformat(p["data"][:10])
        righe.append(f'🔜 Prossima: {p["casa"]["nome"]} – {p["ospite"]["nome"]}, '
                     f'{grafiche.GIORNI[d.weekday()].lower()} {d.day} {grafiche.MESI[d.month - 1].lower()}')
    righe += ["", "📲 Seguici anche sul canale WhatsApp del Grifone e su www.asdgrifonecz.it", "", tag(x)]
    return "\n".join(righe)


def foto_per_instagram(foto, chiave):
    """Instagram accetta solo proporzioni tra 4:5 e 1.91:1: ritaglio dal centro dove serve."""
    from PIL import Image, ImageOps
    out = []
    (ROOT / "images" / "social").mkdir(parents=True, exist_ok=True)
    for n, f in enumerate(foto):
        im = ImageOps.exif_transpose(Image.open(ROOT / f)).convert("RGB")
        w, h = im.size
        r = w / h
        if r < 0.8:
            nh = int(w / 0.8); y = (h - nh) // 2; im = im.crop((0, y, w, y + nh))
        elif r > 1.91:
            nw = int(h * 1.91); x0 = (w - nw) // 2; im = im.crop((x0, 0, x0 + nw, h))
        im.thumbnail((1440, 1440))
        dest = f"images/social/{chiave.split('|')[1]}-{n}.jpg"
        im.save(ROOT / dest, quality=88)
        out.append(dest)
    return out


def pubblica_galleria(reg, chiave, g, tc):
    foto = [x.get("immagine") for x in g.get("foto_didascalia") or [] if isinstance(x, dict)] + list(g.get("foto") or [])
    foto = [f.lstrip("/") for f in foto if f][:10]
    ig_foto = foto_per_instagram(foto, chiave)
    pubblica_file(ig_foto + foto)
    righe = [scegli(reg, "foto", FRASI_FOTO)]
    if g.get("titolo"):
        righe.append(f'📸 {g["titolo"]}')
    giorno = date.fromisoformat(str(g["data"])[:10]) if g.get("data") else date.today()
    n, p = nostra(tc, giorno)
    if p and p.get("gol_casa") != "":
        righe.append(f'⚽ {p["casa"]["nome"]} {p["gol_casa"]} – {p["gol_ospite"]} {p["ospite"]["nome"]}'
                     + (f" · {n}ª giornata" if n else ""))
    if str(g.get("testo_social") or "").strip():
        righe.append(g["testo_social"].strip())
    righe += ["", "📲 Tutte le foto su www.asdgrifonecz.it e sul canale WhatsApp del Grifone", "",
              "#ForzaGrifone " + TAG + " #matchday #calcio"]
    caption = "\n".join(righe)
    pag = graph("GET", "me", fields="id,instagram_business_account")
    # Facebook: un post con tutte le foto
    ids = [graph("POST", f'{pag["id"]}/photos', url=SITO + f, published="false")["id"] for f in foto]
    media = {f"attached_media[{i}]": json.dumps({"media_fbid": x}) for i, x in enumerate(ids)}
    fb = graph("POST", f'{pag["id"]}/feed', message=caption, **media)
    ig = None
    if pag.get("instagram_business_account"):
        igid = pag["instagram_business_account"]["id"]
        if len(ig_foto) == 1:
            ig = ig_pubblica(igid, SITO + ig_foto[0], caption)
        else:
            figli = [graph("POST", f"{igid}/media", image_url=SITO + f, is_carousel_item="true")["id"] for f in ig_foto]
            for c in figli:
                for _ in range(30):
                    st = graph("GET", c, fields="status_code").get("status_code")
                    if st == "FINISHED":
                        break
                    if st == "ERROR":
                        raise RuntimeError("Instagram non ha accettato una foto")
                    time.sleep(4)
            car = graph("POST", f"{igid}/media", media_type="CAROUSEL", children=",".join(figli), caption=caption)["id"]
            for _ in range(30):
                if graph("GET", car, fields="status_code").get("status_code") == "FINISHED":
                    break
                time.sleep(4)
            ig = graph("POST", f"{igid}/media_publish", creation_id=car)["id"]
    return fb.get("id"), ig, caption, foto


def manda_telegram(foto, caption, titolo):
    try:
        return telegram.invia(foto, caption, titolo)
    except Exception as e:  # Telegram non deve mai bloccare i social
        print("telegram:", e, file=sys.stderr)
        return False


def main():
    if os.environ.get("SOLO_PROVA"):
        return prova()
    m = leggi("partita.json", {})
    reg = leggi(".social.json", {})
    tc = leggi("tuttocampo.json", {})
    gallery = leggi("gallery.json", [])
    todo = compiti(m, reg, tc, gallery)
    if "--serve" in sys.argv:
        print("serve=" + ("si" if todo else "no")); return
    if not todo:
        print("niente da pubblicare"); return
    esiti_partita, esiti_gal = [], {}
    for tipo, chiave, idx in todo:
        if not TOKEN:
            esiti_partita.append(f"✖ {tipo}: manca il token Meta"); continue
        quando = datetime.now().strftime("%d/%m %H:%M")
        try:
            if tipo == "galleria":
                fb, ig, caption, foto = pubblica_galleria(reg, chiave, gallery[idx], tc)
                reg[chiave] = {"quando": quando, "facebook": fb, "instagram": ig, "titolo": gallery[idx].get("titolo")}
                reg[chiave]["telegram"] = manda_telegram(foto, caption, gallery[idx].get("titolo") or "foto")
                esiti_gal[idx] = f'✔ Pubblicate il {quando} su Facebook{" e Instagram" if ig else ""}'
                continue
            x = grafiche.dati_risultato() if tipo == "risultato" else grafiche.dati()
            files = grafiche.crea(tipo)
            pubblica_file(list(files.values()))
            caption = testo_risultato(reg, tc, x) if tipo == "risultato" else testo(tipo, x)
            pag = graph("GET", "me", fields="id,instagram_business_account")
            fb = graph("POST", f'{pag["id"]}/photos', url=SITO + files["a4"], caption=caption)
            ig = ig_pubblica(pag["instagram_business_account"]["id"], SITO + files["q"], caption) \
                if pag.get("instagram_business_account") else None
            if tipo == "risultato":
                aggiungi_news_risultato(x, files["a4"], caption)
            else:
                aggiungi_news(tipo, x, files["a4"], caption)
            reg[chiave] = {"quando": quando, "facebook": fb.get("post_id") or fb.get("id"),
                           "instagram": ig, "a4": files["a4"], "quadrata": files["q"]}
            reg[chiave]["telegram"] = manda_telegram([files["a4"]], caption, tipo)
            esiti_partita.append(f'✔ {tipo} pubblicato il {quando} su Facebook{" e Instagram" if ig else ""}')
        except Exception as e:
            msg = f"✖ {tipo}: {e}"
            if tipo == "galleria":
                esiti_gal[idx] = msg
            else:
                esiti_partita.append(msg)
            print("errore", tipo, e, file=sys.stderr)
    REG.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
    if esiti_partita:
        m = leggi("partita.json", {})  # riletto: nel frattempo potrebbe essere cambiato
        m["esito_social"] = " · ".join(esiti_partita)
        PARTITA.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n")
    if esiti_gal:
        gallery = leggi("gallery.json", [])
        for i, t in esiti_gal.items():
            if i < len(gallery) and isinstance(gallery[i], dict):
                gallery[i]["esito_social"] = t
        (ROOT / "data" / "gallery.json").write_text(json.dumps(gallery, ensure_ascii=False, indent=2) + "\n")
    print("\n".join(esiti_partita + list(esiti_gal.values())))


if __name__ == "__main__":
    main()
