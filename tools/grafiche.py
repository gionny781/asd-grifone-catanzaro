"""Crea le grafiche della partita (locandina e convocati) dai dati del pannello.
Per ciascuna fa due versioni: A4 (sito, Facebook, WhatsApp) e quadrata (Instagram).

Uso:  python3 tools/grafiche.py locandina|convocati      -> stampa i percorsi dei file creati
Serve Playwright con Chromium (lo installa il workflow di GitHub)."""
import hashlib, html, json, re, sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
G = ROOT / "tools" / "grafiche"
OUT = ROOT / "images" / "social"
NOI = "Grifone Catanzaro"
GIORNI = ["LUNEDÌ", "MARTEDÌ", "MERCOLEDÌ", "GIOVEDÌ", "VENERDÌ", "SABATO", "DOMENICA"]
GG = ["LUN", "MAR", "MER", "GIO", "VEN", "SAB", "DOM"]
MESI = ["GENNAIO", "FEBBRAIO", "MARZO", "APRILE", "MAGGIO", "GIUGNO", "LUGLIO", "AGOSTO",
        "SETTEMBRE", "OTTOBRE", "NOVEMBRE", "DICEMBRE"]
e = html.escape


def carica(nome, vuoto):
    f = ROOT / "data" / f"{nome}.json"
    try:
        return json.loads(f.read_text())
    except Exception:
        return vuoto


def slug(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def dati():
    m = carica("partita", {})
    rosa = {r["nome"]: r for r in carica("calciatori", []) if isinstance(r, dict) and r.get("nome")}
    squadre = {slug(s["nome"]): s for s in carica("squadre", []) if isinstance(s, dict) and s.get("nome")}
    staff = carica("staff", [])
    tc = carica("tuttocampo", {})
    d = date.fromisoformat(str(m["data"])[:10])
    giornata = None
    for g in tc.get("giornate", []):
        for p in g.get("partite", []):
            if (p["casa"].get("noi") or p["ospite"].get("noi")) and p.get("data", "")[:10] == d.isoformat():
                giornata = g["n"]
    mister = str(m.get("allenatore") or "").strip() or next(
        (s["nome"] for s in staff if str(s.get("ruolo", "")).strip().lower() == "allenatore"), "")
    avv = m["avversario"]
    sq = squadre.get(slug(avv), {})
    logo_avv = "../../" + sq["logo"].lstrip("/") if sq.get("logo") else ""
    casa = m.get("casa") is not False
    campo = str(m.get("campo") or "").strip()
    return {
        "m": m, "rosa": rosa, "d": d, "giornata": giornata, "mister": mister, "casa": casa,
        "a": (NOI, "grifone.png") if casa else (avv, logo_avv),
        "b": (avv, logo_avv) if casa else (NOI, "grifone.png"),
        "DATA_LUNGA": f"{GIORNI[d.weekday()]} {d.day} {MESI[d.month - 1]} {d.year}",
        "DATA_BREVE": f"{GIORNI[d.weekday()]} {d.day} {MESI[d.month - 1]}",
        "DATA_CORTA": f"{GG[d.weekday()]} {d.day} {MESI[d.month - 1]}",
        "ORA": e(str(m.get("ora") or "").replace(".", ":")),
        "LUOGO_A4": e(" · ".join(x for x in [campo.upper(), f"{giornata}ª GIORNATA" if giornata else ""] if x)),
        "LUOGO_BREVE": e(campo.upper().replace("CENTRO SPORTIVO", "C.S.").replace("STADIO COMUNALE", "COMUNALE")),
    }


def sponsor():
    out = []
    for s in carica("sponsor", []):
        if isinstance(s, dict) and s.get("logo"):
            out.append(f'<div class="t"><img src="../../{e(s["logo"].lstrip("/"))}"></div>')
    return "".join(out)


FOOT = ('<div class="foot2"><img src="qr_wa.png"><div><b>SEGUI IL GRIFONE SU WHATSAPP</b>'
        '<span>Inquadra il codice · convocati, risultati e news</span><i>WWW.ASDGRIFONECZ.IT</i></div></div>')
QR = '<div class="qr"><img src="qr_wa.png"><span>SEGUICI SU<br><b>WHATSAPP</b></span></div>'


def stemma(nome, src, cls=""):
    return (f'<img src="{e(src)}">' if src else
            f'<span class="sigla">{e("".join(w[0] for w in nome.split()[:2]).upper())}</span>')


def pagina(css, corpo, w, h):
    return (f'<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="{css}">'
            f'<style>html,body{{margin:0;width:{w}px;height:{h}px;overflow:hidden}}'
            f'.sigla{{display:inline-grid;place-items:center;width:200px;height:200px;border-radius:50%;background:#fff;color:#0B5A2C;font:700 80px Osw}}</style>'
            f'</head><body>{corpo}</body></html>')


def locandina(x):
    (na, la), (nb, lb) = x["a"], x["b"]
    team = lambda n, l: (f'<div class="team">{stemma(n, l)}<span class="n{" g" if n == NOI else ""}">{e(n)}</span></div>')
    match = team(na, la) + '<div class="vs">VS</div>' + team(nb, lb)
    top = ('<div class="top"><div class="str"></div><div class="band"></div><div class="shade"></div>{qr}'
           '<div class="head"><div class="k">CAMPIONATO DI TERZA CATEGORIA</div><div class="t1">CATANZARO · GIRONE D</div>'
           '<div class="date"><span class="d">{data}</span><span class="o">ORE {ora}</span></div>'
           '<div class="loc">{luogo}</div></div><div class="match">{match}</div>{motto}</div>')
    a4 = ('<div class="p">' + top.format(qr="", data=x["DATA_LUNGA"], ora=x["ORA"], luogo=x["LUOGO_A4"], match=match,
           motto='<div class="motto" style="font-size:32px;letter-spacing:6px">INGRESSO LIBERO · <span>OMNIA PRO TIBI, NIHIL SINE TE</span></div>')
          + f'<div class="sp"><h2>I NOSTRI PARTNER</h2><div class="g">{sponsor()}</div>{FOOT}</div></div>')
    q = ('<div class="p">' + top.format(qr=QR, data=x["DATA_BREVE"], ora=x["ORA"], luogo=x["LUOGO_BREVE"], match=match, motto="")
         + f'<div class="sp"><h2>I NOSTRI PARTNER</h2><div class="g">{sponsor()}</div></div></div>')
    return [("a4", pagina("locandina_a4.css", a4, 1240, 1754), 1240, 1754),
            ("q", pagina("locandina_q.css", q, 1080, 1080), 1080, 1080)]


def convocati(x):
    rosa, m = x["rosa"], x["m"]
    nomi = [n for n in (m.get("convocati") or []) if isinstance(n, str)]
    nomi.sort(key=lambda n: n.split()[-1].lower())

    def riga(n):
        p = n.split()
        r = rosa.get(n, {})
        c = ' <b class="c">C</b>' if r.get("capitano") else (' <b class="c vc">VC</b>' if r.get("vicecapitano") else "")
        return f'<li><span class="cg">{e(p[-1].upper())}</span> <span class="nm">{e(" ".join(p[:-1]))}</span>{c}</li>'

    (na, la), (nb, lb) = x["a"], x["b"]
    cl = lambda n: "n g" if n == NOI else "n"
    vsl = (f'<span class="{cl(na)}">{e(na)}</span>{stemma(na, la)}<span class="v">VS</span>'
           f'{stemma(nb, lb)}<span class="{cl(nb)}">{e(nb)}</span>')
    elenco = "".join(riga(n) for n in nomi)

    def corpo(qr, data_html, loc_html, foot):
        return ('<div class="p"><div class="top"><div class="str"></div><div class="band"></div><div class="shade"></div>' + qr +
                f'<div class="head"><div class="title">CONVOCATI</div><div class="vsl">{vsl}</div>{data_html}{loc_html}</div>'
                f'<div class="list"><img class="wm" src="grifone.png"><ul class="all">{elenco}</ul></div>'
                f'<div class="coach">ALLENATORE · <span>{e(x["mister"].upper())}</span></div></div>'
                f'<div class="sp"><h2>I NOSTRI PARTNER</h2><div class="g">{sponsor()}</div>{foot}</div></div>')
    a4 = corpo("", f'<div class="date"><span class="d">{x["DATA_LUNGA"]}</span><span class="o">ORE {x["ORA"]}</span></div>',
               f'<div class="loc">{x["LUOGO_A4"]}</div>', FOOT)
    q = corpo(QR, f'<div class="date"><span class="d">{x["DATA_CORTA"]} · {x["LUOGO_BREVE"]}</span><span class="o">ORE {x["ORA"]}</span></div>',
              "", "")
    return [("a4", pagina("convocati_a4.css", a4, 1240, 1754), 1240, 1754),
            ("q", pagina("convocati_q.css", q, 1080, 1080), 1080, 1080)]


RIS_CSS = {
    "a4": ".mid{display:flex;flex-direction:column;align-items:center;margin-top:-70px}.score{display:flex;align-items:center;gap:14px;background:#0B1F14;border:6px solid #fff;padding:6px 26px;box-shadow:0 14px 30px rgba(0,0,0,.45)}"
          ".score b{font-family:Osw;font-weight:700;font-size:150px;line-height:1;color:#fff}.score i{font-style:normal;font-family:Osw;font-size:90px;color:#F4C20D}"
          ".mk{list-style:none;margin:6px 0 0;padding:0;text-align:center;font-family:Int;font-weight:700;font-size:24px;color:#fff;text-shadow:0 2px 6px rgba(0,0,0,.6)}"
          ".esito{display:inline-block;margin-top:14px;font-family:Osw;font-weight:700;font-size:44px;letter-spacing:10px;padding:4px 30px;box-shadow:0 8px 24px rgba(0,0,0,.35)}"
          ".team img{height:290px}",
    "q": ".mid{display:flex;flex-direction:column;align-items:center;margin-top:-40px}.score{display:flex;align-items:center;gap:10px;background:#0B1F14;border:5px solid #fff;padding:4px 18px}"
         ".score b{font-family:Osw;font-weight:700;font-size:110px;line-height:1;color:#fff}.score i{font-style:normal;font-family:Osw;font-size:66px;color:#F4C20D}"
         ".mk{list-style:none;margin:4px 0 0;padding:0;text-align:center;font-family:Int;font-weight:700;font-size:19px;color:#fff;text-shadow:0 2px 6px rgba(0,0,0,.6)}"
         ".esito{display:inline-block;margin-top:8px;font-family:Osw;font-weight:700;font-size:30px;letter-spacing:7px;padding:2px 22px}"
         ".team img{height:210px}",
}
ESITO_COL = {"VITTORIA": "background:#F4C20D;color:#0B1F14", "PAREGGIO": "background:#fff;color:#0B1F14",
             "SCONFITTA": "background:#0B1F14;color:#fff;border:3px solid #F4C20D"}


def dati_risultato():
    tc = carica("tuttocampo", {})
    u = tc["ultima"]
    squadre = {slug(s["nome"]): s for s in carica("squadre", []) if isinstance(s, dict) and s.get("nome")}

    def logo(sq):
        if sq.get("noi"):
            return "grifone.png"
        s = squadre.get(slug(sq["nome"]), {})
        l = s.get("logo") or sq.get("logo") or ""
        return ("../../" + l.lstrip("/")) if l and not l.startswith("http") else l
    d = date.fromisoformat(u["data"][:10])
    gc, go = int(u["gol_casa"]), int(u["gol_ospite"])
    noi = (gc - go) if u["casa"].get("noi") else (go - gc)
    esito = "VITTORIA" if noi > 0 else "SCONFITTA" if noi < 0 else "PAREGGIO"
    giornata = next((g["n"] for g in tc.get("giornate", []) for p in g["partite"]
                     if (p["casa"].get("noi") or p["ospite"].get("noi")) and p.get("data", "")[:10] == d.isoformat()), None)
    return {"u": u, "d": d, "gc": gc, "go": go, "esito": esito, "giornata": giornata,
            "a": (u["casa"]["nome"], logo(u["casa"])), "b": (u["ospite"]["nome"], logo(u["ospite"])),
            "mk_a": u.get("marcatori_casa") or [], "mk_b": u.get("marcatori_ospite") or []}


def risultato(x):
    (na, la), (nb, lb) = x["a"], x["b"]
    mk = lambda l: f'<ul class="mk">{"".join(f"<li>⚽ {e(m)}</li>" for m in l)}</ul>' if l else ""
    team = lambda n, l, m: f'<div class="team">{stemma(n, l)}<span class="n{" g" if n == NOI else ""}">{e(n)}</span>{mk(m)}</div>'
    esito = f'<div class="esito" style="{ESITO_COL[x["esito"]]}">{x["esito"]}</div>'
    match = (team(na, la, x["mk_a"]) + f'<div class="mid"><div class="score"><b>{x["gc"]}</b><i>–</i><b>{x["go"]}</b></div>{esito}</div>'
             + team(nb, lb, x["mk_b"]))
    d = x["d"]
    giorno = f"{GIORNI[d.weekday()]} {d.day} {MESI[d.month - 1]}"
    g = f'{x["giornata"]}ª GIORNATA' if x["giornata"] else "TERZA CATEGORIA"
    top = ('<div class="top"><div class="str"></div><div class="band"></div><div class="shade"></div>{qr}'
           '<div class="head"><div class="k">RISULTATO FINALE</div><div class="t1">TERZA CATEGORIA · GIRONE D</div>'
           f'<div class="date"><span class="d">{giorno}</span><span class="o">{g}</span></div></div>'
           '<div class="match">' + match + '</div>{motto}</div>')
    a4 = ('<div class="p">' + top.format(qr="", motto='<div class="motto">OMNIA PRO TIBI · <span>NIHIL SINE TE</span></div>')
          + f'<div class="sp"><h2>I NOSTRI PARTNER</h2><div class="g">{sponsor()}</div>{FOOT}</div></div>')
    q = ('<div class="p">' + top.format(qr=QR, motto="") + f'<div class="sp"><h2>I NOSTRI PARTNER</h2><div class="g">{sponsor()}</div></div></div>')
    stile = lambda f: f'<style>{RIS_CSS[f]}</style>'
    return [("a4", pagina("locandina_a4.css", stile("a4") + a4, 1240, 1754), 1240, 1754),
            ("q", pagina("locandina_q.css", stile("q") + q, 1080, 1080), 1080, 1080)]


def crea(tipo):
    from playwright.sync_api import sync_playwright
    if tipo == "risultato":
        x = dati_risultato()
        pagine = risultato(x)
        avv = x["b"][0] if x["a"][0] == NOI else x["a"][0]
    else:
        x = dati()
        pagine = locandina(x) if tipo == "locandina" else convocati(x)
        avv = x["m"]["avversario"]
    base = f'{x["d"].isoformat()}-{slug(avv)}-{tipo}'
    OUT.mkdir(parents=True, exist_ok=True)
    fatti = {}
    with sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception:
            b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
        for formato, codice, w, h in pagine:
            tmp = G / f"_render_{formato}.html"
            tmp.write_text(codice)
            pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2 if formato == "a4" else 1.25)
            pg.goto(tmp.as_uri())
            pg.wait_for_timeout(1500)
            # numero breve nel nome, così ogni versione nuova ha un indirizzo diverso
            impronta = hashlib.sha1(codice.encode()).hexdigest()[:6]
            f = OUT / f"{base}-{formato}-{impronta}.jpg"
            pg.screenshot(path=str(f), type="jpeg", quality=90)
            tmp.unlink()
            fatti[formato] = str(f.relative_to(ROOT))
        b.close()
    return fatti


if __name__ == "__main__":
    print(json.dumps(crea(sys.argv[1] if len(sys.argv) > 1 else "locandina")))
