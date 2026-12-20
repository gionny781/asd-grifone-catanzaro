#!/usr/bin/env python3
"""Legge la foto della distinta (caricata dal pannello) con l'IA di GitHub Models
e compila da solo convocati / formazione in data/partita.json.
La lancia GitHub (vedi .github/workflows/distinta.yml) quando salvi la voce "Partita" con una foto nuova."""
import base64, hashlib, io, json, os, re, sys, unicodedata, urllib.error, urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
PARTITA = ROOT / "data" / "partita.json"
ROSA = ROOT / "data" / "calciatori.json"
REG = ROOT / "data" / ".distinta.json"
# Google Gemini (chiave gratuita da aistudio.google.com, salvata nei Secrets come GEMINI_API_KEY)
MODELLI = [m for m in [os.environ.get("GEMINI_MODEL", ""), "gemini-3.5-flash-lite", "gemini-flash-lite-latest", "gemini-flash-latest", "gemini-3.5-flash"] if m]
URL = "https://generativelanguage.googleapis.com/v1beta/models"
ORDINE = {"Portiere": 0, "Difensore": 1, "Centrocampista": 2, "Attaccante": 3}

def slug(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"[^a-z0-9]+", "-", "".join(c for c in t if not unicodedata.combining(c))).strip("-")

def img_b64(rel):
    p = ROOT / str(rel).lstrip("/")
    im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
    im.thumbnail((2000, 2000))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=88)
    return base64.b64encode(buf.getvalue()).decode()

def chiedi_ia(foto, rosa, tipo):
    nomi = "\n".join(f"- {r['nome']} ({r.get('ruolo','?')}, n. {r.get('numero','-')})" for r in rosa)
    istr = f"""Sei l'addetto stampa di una squadra di calcio dilettantistica italiana, l'A.S.D. Grifone Catanzaro.
Ti mando la foto di una distinta di gara o di una lista convocati (può essere scritta a mano, una foto di un foglio, o uno screenshot di WhatsApp).
Estrai SOLO i giocatori del Grifone Catanzaro (non quelli avversari).
Questa è la rosa ufficiale: per ogni giocatore nella foto scrivi il nome ESATTAMENTE come compare in rosa (Nome Cognome), anche se nella foto è scritto "Cognome Nome", abbreviato o con errori. Se qualcuno proprio non è in rosa, scrivilo come lo leggi.
ROSA:
{nomi}

Tipo di documento indicato dall'utente: {tipo}.
- "Convocati": elenco dei convocati, senza distinguere titolari e panchina.
- "Formazione": distinta con titolari (di solito i primi 11) e riserve/panchina.
- "Automatico": decidi tu guardando il documento.

Rispondi SOLO con un oggetto JSON, senza testo prima o dopo, con questa forma:
{{"tipo": "convocati" | "formazione",
 "avversario": "", "competizione": "", "data": "AAAA-MM-GG o vuoto", "ora": "HH:MM o vuoto", "campo": "",
 "casa": true/false/null,
 "convocati": [{{"nome": "", "numero": ""}}],
 "titolari": [{{"nome": "", "numero": "", "capitano": false}}],
 "panchina": [{{"nome": "", "numero": ""}}],
 "modulo": "", "allenatore": ""}}
Lascia vuoto ("" o []) quello che non c'è nella foto. Non inventare nulla."""
    chiave = os.environ.get("GEMINI_API_KEY", "").strip()
    if not chiave:
        raise RuntimeError("manca la chiave GEMINI_API_KEY nei Secrets di GitHub")
    parti = [{"text": istr}] + [{"inline_data": {"mime_type": "image/jpeg", "data": img_b64(f)}} for f in foto]
    corpo = json.dumps({"contents": [{"role": "user", "parts": parti}],
                        "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}).encode()
    errori = []
    # più modelli: se uno non è disponibile o è al limite si passa al successivo
    # prima la Gemini API di AI Studio, poi Vertex AI (modalità express) come riserva
    basi = [URL, "https://aiplatform.googleapis.com/v1/publishers/google/models"]
    for base, modello in [(b, m) for b in basi for m in MODELLI]:
        req = urllib.request.Request(f"{base}/{modello}:generateContent", data=corpo, headers={
            "Content-Type": "application/json", "x-goog-api-key": chiave})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                out = json.loads(r.read())
            cand = (out.get("candidates") or [{}])[0]
            txt = "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts", [])).strip()
            if not txt:
                raise ValueError(f"risposta vuota (motivo: {cand.get('finishReason') or out.get('promptFeedback')})")
            txt = re.sub(r"^```(?:json)?|```$", "", txt).strip()
            mm = re.search(r"\{.*\}", txt, re.S)
            return json.loads(mm.group(0) if mm else txt)
        except urllib.error.HTTPError as e:
            err = f"{base.split('/')[2]} {modello}: HTTP {e.code} {e.read()[:300].decode(errors='replace')}"
        except Exception as e:
            err = f"{base.split('/')[2]} {modello}: {e}"
        print("tentativo fallito –", err, file=sys.stderr)
        errori.append(err)
    primo = next((e for e in errori if "aiplatform" not in e), errori[-1])
    raise RuntimeError("l'intelligenza artificiale non ha risposto (" + primo[:200] + ")")

def trova(nome, rosa):
    """Trova il giocatore in rosa anche se nella foto è scritto 'Cognome Nome', 'Cognome N.' o solo il cognome."""
    tok = [t for t in slug(nome).split("-") if t]
    if not tok: return None
    for r in rosa:
        if sorted(slug(r["nome"]).split("-")) == sorted(tok): return r
    lunghi = [t for t in tok if len(t) >= 3]
    iniz = [t for t in tok if len(t) <= 2]
    cand = [r for r in rosa if lunghi and all(t in slug(r["nome"]).split("-") for t in lunghi)]
    if iniz and len(cand) > 1:
        cand = [r for r in cand if any(x.startswith(i) for i in iniz for x in slug(r["nome"]).split("-") if x not in lunghi)]
    return cand[0] if len(cand) == 1 else None

FUORI = []  # nomi letti nella foto ma non presenti in rosa

def pulisci(lista, rosa_by):
    res, visti = [], set()
    for p in lista or []:
        if isinstance(p, str): p = {"nome": p}
        if not isinstance(p, dict) or not str(p.get("nome", "")).strip(): continue
        letto = re.sub(r"\s+", " ", str(p["nome"]).strip())
        r = trova(letto, list(rosa_by.values()))
        if not r:
            if letto not in FUORI: FUORI.append(letto)
            continue
        nome = r["nome"].strip()
        if slug(nome) in visti: continue
        visti.add(slug(nome))
        e = {"nome": nome}
        if p.get("capitano") is True: e["capitano"] = True
        res.append(e)
    return res

def squadra(nome):
    """Riporta il nome letto ('A.S.D. Presilana') a quello del menu Squadre avversarie ('Presilana')."""
    via = {"a", "s", "d", "asd", "ssd", "us", "usd", "fc", "ac", "calcio", "polisportiva", "sportiva"}
    chiave = lambda t: {x for x in slug(t).split("-") if x and x not in via and not x.isdigit()}
    letto = chiave(nome)
    if not letto: return ""
    f = ROOT / "data" / "squadre.json"
    for s in (json.loads(f.read_text()) if f.exists() else []):
        n = str(s.get("nome", ""))
        if chiave(n) and (chiave(n) <= letto or letto <= chiave(n)): return n
    return ""

def applica(m, d, rosa):
    rosa_by = {slug(r["nome"]): r for r in rosa}
    FUORI.clear()
    tipo = str(d.get("tipo", "")).lower()
    conv, tit, pan = pulisci(d.get("convocati"), rosa_by), pulisci(d.get("titolari"), rosa_by), pulisci(d.get("panchina"), rosa_by)
    # i dati della partita li prendo dalla foto solo se nel pannello sono ancora vuoti
    vuoto = lambda k: not str(m.get(k) or "").strip()
    for k in ("competizione", "ora", "campo"):
        if vuoto(k) and str(d.get(k) or "").strip(): m[k] = str(d[k]).strip()
    if vuoto("avversario"):
        sq = squadra(d.get("avversario"))
        if sq: m["avversario"] = sq
    if vuoto("data") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(d.get("data") or "")): m["data"] = d["data"]
    if m.get("casa") is None and isinstance(d.get("casa"), bool): m["casa"] = d["casa"]
    if tipo == "formazione" and tit:
        # ordine sul campo: portiere, difensori, centrocampisti, attaccanti (ruoli presi dalla rosa)
        ruolo = lambda p: ORDINE.get((rosa_by.get(slug(p["nome"])) or {}).get("ruolo"), 2)
        gk = [p for p in tit if ruolo(p) == 0][:1] or [next((p for p in tit if p["numero"] == "1"), tit[0])]
        resto = sorted([p for p in tit if p is not gk[0]], key=ruolo)
        m["titolari"] = [{"nome": p["nome"], "capitano": bool(p.get("capitano"))} for p in gk + resto]
        m["panchina"] = [p["nome"] for p in pan]
        mod = str(d.get("modulo") or "").strip()
        if not re.fullmatch(r"\d(-\d){1,3}", mod) or sum(map(int, mod.split("-"))) != len(resto):
            conta = [sum(1 for p in resto if ruolo(p) == k) for k in (1, 2, 3)]
            mod = "-".join(str(c) for c in conta if c)
        m["modulo"] = mod
        if not m.get("convocati"): m["convocati"] = [p["nome"] for p in gk + resto + pan]
        if m.get("auto_pubblica", True): m["pubblica_formazione"] = True
        return f"formazione: {len(tit)} titolari, {len(pan)} in panchina, modulo {mod}" + fuori()
    lista = conv or (tit + pan)
    if not lista: raise ValueError("nessun giocatore della rosa riconosciuto nella foto" + fuori())
    m["convocati"] = [p["nome"] for p in lista]
    if m.get("auto_pubblica", True): m["pubblica_convocati"] = True
    return f"convocati: {len(lista)} giocatori" + fuori()

def fuori():
    return f" · NON in rosa: {', '.join(FUORI)}. Aggiungili in Calciatori e la foto verrà riletta da sola" if FUORI else ""

def main():
    m = json.loads(PARTITA.read_text())
    foto = [f for f in (m.get("distinta") or []) if f]
    if isinstance(m.get("distinta"), str): foto = [m["distinta"]]
    if not foto: print("nessuna distinta"); return
    reg = json.loads(REG.read_text()) if REG.exists() else {}
    base = "|".join(sorted(foto)) + str(m.get("tipo_distinta"))
    # se all'ultima lettura c'erano giocatori fuori rosa, un cambio della rosa fa rileggere la foto
    if reg.get("fuori"): base += hashlib.sha256(ROSA.read_bytes()).hexdigest()
    impronta = hashlib.sha256(base.encode()).hexdigest()
    if reg.get("ultima") == impronta and not os.environ.get("FORZA"): print("distinta già letta"); return
    rosa = [r for r in json.loads(ROSA.read_text()) if isinstance(r, dict) and r.get("nome")]
    ora = datetime.now(timezone(timedelta(hours=1))).strftime("%d/%m alle %H:%M")
    try:
        d = chiedi_ia(foto, rosa, m.get("tipo_distinta") or "Automatico")
        esito = applica(m, d, rosa)
        m["esito_lettura"] = f"✔ Letta il {ora} – {esito}"
        reg["ultima"] = impronta
    except Exception as e:
        # non segno la foto come letta: al prossimo salvataggio ci riprova
        m["esito_lettura"] = f"✖ Lettura non riuscita il {ora}: {e}. Risalva per riprovare, oppure compila a mano."
        print("errore:", e, file=sys.stderr)
    reg["fuori"] = list(FUORI)
    PARTITA.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n")
    REG.write_text(json.dumps(reg) + "\n")
    print(m["esito_lettura"])

if __name__ == "__main__":
    main()
