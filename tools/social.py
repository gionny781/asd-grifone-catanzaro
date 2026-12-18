"""Pubblica in automatico su Facebook e Instagram la locandina e i convocati della partita,
quando nel pannello (⚽ Partita) sono attive le spunte "social_locandina" / "social_convocati".
Ogni grafica viene pubblicata una sola volta (registro in data/.social.json).
Serve il secret META_PAGE_TOKEN (token permanente della Pagina ASD Grifone Catanzaro)."""
import hashlib, json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grafiche  # noqa: E402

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


def main():
    if os.environ.get("SOLO_PROVA"):
        return prova()
    m = json.loads(PARTITA.read_text()) if PARTITA.exists() else {}
    reg = json.loads(REG.read_text()) if REG.exists() else {}
    if not m.get("avversario") or not m.get("data"):
        print("nessuna partita impostata"); return
    if date.fromisoformat(str(m["data"])[:10]) < date.today():
        print("partita già giocata: non pubblico"); return
    da_fare = []
    if m.get("social_locandina"):
        da_fare.append("locandina")
    if m.get("social_convocati") and m.get("convocati"):
        da_fare.append("convocati")
    esiti = []
    for tipo in da_fare:
        chiave = f'{tipo}|{str(m["data"])[:10]}|{m["avversario"]}'
        if chiave in reg:
            print("già pubblicato:", chiave); continue
        if not TOKEN:
            esiti.append(f"✖ {tipo}: manca il token Meta"); continue
        try:
            x = grafiche.dati()
            files = grafiche.crea(tipo)
            pubblica_file(list(files.values()))
            pag = graph("GET", "me", fields="id,instagram_business_account")
            caption = testo(tipo, x)
            fb = graph("POST", f'{pag["id"]}/photos', url=SITO + files["a4"], caption=caption)
            ig = ig_pubblica(pag["instagram_business_account"]["id"], SITO + files["q"], caption) \
                if pag.get("instagram_business_account") else None
            aggiungi_news(tipo, x, files["a4"], caption)
            reg[chiave] = {"quando": datetime.now().strftime("%d/%m %H:%M"), "facebook": fb.get("post_id") or fb.get("id"),
                           "instagram": ig, "a4": files["a4"], "quadrata": files["q"]}
            esiti.append(f'✔ {tipo} pubblicata il {reg[chiave]["quando"]} su Facebook{" e Instagram" if ig else ""}')
        except Exception as e:
            esiti.append(f"✖ {tipo}: {e}")
            print("errore", tipo, e, file=sys.stderr)
    if esiti:
        REG.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
        m = json.loads(PARTITA.read_text())  # riletto: nel frattempo potrebbe essere cambiato
        m["esito_social"] = " · ".join(esiti)
        PARTITA.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n")
        print("\n".join(esiti))


if __name__ == "__main__":
    main()
