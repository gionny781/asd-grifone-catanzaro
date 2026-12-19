"""Legge i widget di Tuttocampo del Grifone (prossima partita, ultima partita, classifica,
risultati di tutte le giornate, marcatori) e salva i dati in data/tuttocampo.json.
Il sito li mostra con la sua grafica. Lo lancia GitHub in automatico (.github/workflows/tuttocampo.yml).

Prova senza internet:  TC_LOCAL=cartella_con_gli_html python3 tools/tuttocampo.py
"""
import json, os, re, sys, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "tuttocampo.json"
LOGHI = ROOT / "images" / "tc"
TT = "fb7bef38-b96a-496d-a2a6-3963b61bf1c1"
BASE = "https://www.tuttocampo.it"
NOI = "1174994"  # id Tuttocampo del Grifone Catanzaro
UA = "Mozilla/5.0 (compatible; GrifoneSito/1.0; +https://www.asdgrifonecz.it)"
LOCALE = os.environ.get("TC_LOCAL")
TUTTE = bool(os.environ.get("TC_TUTTE"))
MESI = {m: i for i, m in enumerate(["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
                                    "agosto", "settembre", "ottobre", "novembre", "dicembre"], 1)}


def scarica(percorso):
    if LOCALE:
        f = Path(LOCALE) / (percorso.split("/")[2] + ".html")
        return f.read_text() if f.exists() else ""
    req = urllib.request.Request(BASE + percorso, headers={"User-Agent": UA, "Referer": "https://www.asdgrifonecz.it/"})
    for tentativo in range(4):  # nel weekend Tuttocampo è spesso lento: riprovo con calma
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                testo = r.read().decode("utf-8", "replace")
            time.sleep(1)  # con calma, per non pesare su Tuttocampo
            return testo
        except Exception as e:
            print(f"{percorso}: tentativo {tentativo + 1} fallito ({e})", file=sys.stderr)
            time.sleep(5 * (tentativo + 1))
    return ""  # pagina non letta: il resto dei dati resta quello precedente


def pulito(t):
    return re.sub(r"\s+", " ", t or "").strip()


def id_squadra(href):
    m = re.search(r"/Squadra/(\d+)", href or "")
    return m.group(1) if m else ""


def logo(tid):
    """Scarica lo stemma (200 px) una volta sola e restituisce il percorso nel sito."""
    if not tid:
        return ""
    f = LOGHI / f"{tid}.png"
    if not f.exists() and not LOCALE:
        try:
            req = urllib.request.Request(f"https://b2-content.tuttocampo.it/Teams/200/{tid}.png", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                dati = r.read()
            if dati[:4] == b"\x89PNG":
                LOGHI.mkdir(parents=True, exist_ok=True)
                f.write_bytes(dati)
        except Exception as e:
            print("stemma non scaricato", tid, e, file=sys.stderr)
    return f"images/tc/{tid}.png" if f.exists() else f"https://b2-content.tuttocampo.it/Teams/200/{tid}.png"


def stagione():
    oggi = datetime.now()
    a = oggi.year if oggi.month >= 8 else oggi.year - 1
    return a, f"{a}-{str(a + 1)[2:]}"


def data_iso(testo, ora=""):
    """'Sab. 12 dicembre 14:30' -> '2026-12-12T14:30' (anno ricavato dalla stagione)."""
    m = re.search(r"(\d{1,2})\s+([a-zà]+)", testo.lower())
    if not m or m.group(2) not in MESI:
        return ""
    g, mese = int(m.group(1)), MESI[m.group(2)]
    a = stagione()[0] + (0 if mese >= 8 else 1)
    o = re.search(r"(\d{1,2}):(\d{2})", ora or testo)
    return f"{a}-{mese:02d}-{g:02d}" + (f"T{int(o.group(1)):02d}:{o.group(2)}" if o else "")


def squadra_da(blocco):
    a = blocco.find("a", href=re.compile(r"/Squadra/"))
    nome = pulito(blocco.find("span").get_text()) if blocco.find("span") else pulito(a.get_text() if a else "")
    tid = id_squadra(a["href"] if a else "")
    return {"nome": nome, "id": tid, "logo": logo(tid), "noi": tid == NOI}


def partita(html):
    s = BeautifulSoup(html, "html.parser")
    det = s.select_one(".match-details")
    if not det:
        return None
    quando = pulito(det.select_one(".match-info .date").get_text()) if det.select_one(".match-info .date") else ""
    gol = lambda c: pulito(det.select_one(f".match-goal .{c}").get_text()) if det.select_one(f".match-goal .{c}") else ""
    marc = lambda c: [t for t in (pulito(li.get_text()) for li in det.select(f".match-scorers ul.{c} li")) if t]
    return {
        "quando": quando,
        "data": data_iso(quando),
        "stato": pulito(det.select_one(".match-state").get_text()) if det.select_one(".match-state") else "",
        "casa": squadra_da(det.select_one(".home-team")),
        "ospite": squadra_da(det.select_one(".away-team")),
        "gol_casa": gol("home"),
        "gol_ospite": gol("away"),
        "marcatori_casa": marc("home"),
        "marcatori_ospite": marc("away"),
    }


def classifica(html):
    s = BeautifulSoup(html, "html.parser")
    righe = []
    for i, tr in enumerate(s.select("table.table_ranking tbody tr"), 1):
        a = tr.select_one("td.team a")
        if not a:
            continue
        num = lambda c: int(re.sub(r"[^\d-]", "", tr.select_one(f"td.{c}").get_text()) or 0) if tr.select_one(f"td.{c}") else 0
        tid = id_squadra(a["href"])
        zona = next((c for c in (tr.get("class") or []) if c in ("promotion", "playoff", "playout", "relegation")), "")
        righe.append({"pos": i, "nome": pulito(a.get_text()), "id": tid, "logo": logo(tid), "noi": tid == NOI,
                      "pt": num("pt"), "g": num("pg"), "v": num("vt"), "n": num("pa"), "p": num("sc"),
                      "f": num("gf"), "s": num("gs"), "dr": num("dr"), "zona": zona})
    return righe


def giornata(html):
    s = BeautifulSoup(html, "html.parser")
    giorno, partite = "", []
    for tr in s.select("table.table-results tr"):
        cl = tr.get("class") or []
        if "date" in cl:
            giorno = pulito(tr.get_text())
        elif "match" in cl:
            casa, osp = tr.select_one("td.team.home"), tr.select_one("td.team.away")
            if not casa or not osp:
                continue
            nome = lambda td: pulito(td.select_one("a.team-name").get_text()) if td.select_one("a.team-name") else ""
            tid = lambda td: id_squadra(td.select_one("a.team-name")["href"]) if td.select_one("a.team-name") else ""
            gol = lambda td: pulito(td.select_one(".goal").get_text()).replace("-", "") if td.select_one(".goal") else ""
            ora = pulito(tr.select_one(".match-time").get_text()) if tr.select_one(".match-time") else ""
            stato = (casa.select_one(".goal") or {}).get("title", "") if casa.select_one(".goal") else ""
            partite.append({"giorno": giorno, "data": data_iso(giorno, ora), "ora": ora, "stato": stato,
                            "casa": {"nome": nome(casa), "id": tid(casa), "logo": logo(tid(casa)), "noi": tid(casa) == NOI},
                            "ospite": {"nome": nome(osp), "id": tid(osp), "logo": logo(tid(osp)), "noi": tid(osp) == NOI},
                            "gol_casa": gol(casa), "gol_ospite": gol(osp)})
    sel = s.select_one("#match_days_selection .swiper-slide.selected span")
    numeri = sorted({int(x.get_text()) for x in s.select("#match_days_selection .swiper-slide span") if x.get_text().strip().isdigit()})
    return (int(sel.get_text()) if sel else None), numeri, partite


def marcatori(html):
    s = BeautifulSoup(html, "html.parser")
    out = []
    for tr in s.select("table.table-scorers tbody tr"):
        a, sq, g = tr.select_one("td.player a"), tr.select_one("td.team a"), tr.select_one("td.gol")
        if not a or not g:
            continue
        tid = id_squadra(sq["href"] if sq else "")
        rig = g.select_one(".penalties")
        rigori = int(re.sub(r"\D", "", rig.get_text()) or 0) if rig else 0
        if rig: rig.extract()
        out.append({"nome": pulito(a.get_text()), "squadra": pulito(sq.get_text()) if sq else "", "id_squadra": tid,
                    "logo": logo(tid), "noi": tid == NOI, "gol": int(g.get("data-sort") or re.sub(r"\D", "", g.get_text()) or 0),
                    "rigori": rigori})
    return out


def main():
    vecchio = json.loads(OUT.read_text()) if OUT.exists() else {}
    nuovo = {"fonte": "Tuttocampo.it"}
    nuovo["prossima"] = partita(scarica(f"/WidgetV2/ProssimaPartita/{TT}"))
    nuovo["ultima"] = partita(scarica(f"/WidgetV2/Partita/{TT}"))
    nuovo["classifica"] = classifica(scarica(f"/WidgetV2/Classifica/{TT}"))
    nuovo["marcatori"] = marcatori(scarica(f"/WidgetV2/Marcatori/{TT}"))

    corrente, numeri, partite = giornata(scarica(f"/WidgetV2/Risultati/{TT}"))
    giornate = {str(g["n"]): g for g in vecchio.get("giornate", [])}
    if corrente:
        giornate[str(corrente)] = {"n": corrente, "partite": partite}
        for n in numeri:
            # le giornate lontane da quella in corso si rileggono solo se mancano (o con TC_TUTTE)
            if n == corrente or (str(n) in giornate and abs(n - corrente) > 1 and not TUTTE) or LOCALE:
                continue
            try:
                _, _, p = giornata(scarica(f"/WidgetV2/Risultati/{TT}/{n}?y={stagione()[1]}"))
                giornate[str(n)] = {"n": n, "partite": p}
            except Exception as e:
                print("giornata", n, "non letta:", e, file=sys.stderr)
    nuovo["giornata_corrente"] = corrente
    nuovo["giornate"] = [giornate[k] for k in sorted(giornate, key=int)]

    # controllo: se qualcosa è andato storto tengo i dati vecchi invece di svuotare il sito
    if len(nuovo["classifica"]) < 3 or not nuovo["giornate"]:
        print("lettura incompleta: tengo i dati precedenti", file=sys.stderr)
        sys.exit(0)
    for k in ("prossima", "ultima", "marcatori"):
        if not nuovo.get(k) and vecchio.get(k):
            nuovo[k] = vecchio[k]

    # da quando la partita risulta finita (serve per pubblicare il risultato dopo 30 minuti)
    u = nuovo.get("ultima") or {}
    if re.search(r"terminat", u.get("stato", ""), re.I):
        chi = f'{u.get("data")}|{u["casa"]["nome"]}|{u["ospite"]["nome"]}'
        if vecchio.get("ultima_terminata_chi") == chi and vecchio.get("ultima_terminata_dal"):
            nuovo["ultima_terminata_dal"] = vecchio["ultima_terminata_dal"]
        else:
            nuovo["ultima_terminata_dal"] = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
        nuovo["ultima_terminata_chi"] = chi

    confronto = lambda d: {k: v for k, v in d.items() if k != "aggiornato"}
    if confronto(nuovo) == confronto(vecchio):
        print("nessuna novità")
        return
    nuovo["aggiornato"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    OUT.write_text(json.dumps(nuovo, ensure_ascii=False, indent=1) + "\n")
    print(f"aggiornato: {len(nuovo['classifica'])} squadre, giornata {corrente}, {len(nuovo['marcatori'])} marcatori")


if __name__ == "__main__":
    main()
