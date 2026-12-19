"""Manda a Giovanni, sul bot Telegram privato del Grifone, le grafiche e il testo pronti per TikTok
ogni volta che il sito pubblica qualcosa su Facebook e Instagram.
Serve il secret TELEGRAM_BOT_TOKEN. L'ID della chat viene preso la prima volta che si preme "Avvia"
sul bot e salvato in data/.telegram.json (da lì in poi il bot scrive solo a quella chat)."""
import json, os, sys, urllib.request, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONF = ROOT / "data" / ".telegram.json"
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TT_TAG = ["#ForzaGrifone", "#calcio", "#terzacategoria", "#catanzaro", "#GrifoneCatanzaro"]  # TikTok: massimo 5 hashtag


def _api(metodo, campi=None, files=None):
    url = f"https://api.telegram.org/bot{TOKEN}/{metodo}"
    if files:
        b = uuid.uuid4().hex
        corpo = b""
        for k, v in (campi or {}).items():
            corpo += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        for k, (nome, dati) in files.items():
            corpo += (f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{nome}"\r\n'
                      f'Content-Type: image/jpeg\r\n\r\n').encode() + dati + b"\r\n"
        corpo += f"--{b}--\r\n".encode()
        req = urllib.request.Request(url, data=corpo, headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    else:
        req = urllib.request.Request(url, data=json.dumps(campi or {}).encode(),
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())["result"]
    except urllib.error.HTTPError as e:
        raise RuntimeError("Telegram: " + json.loads(e.read() or b"{}").get("description", str(e)))


def chat_id():
    if CONF.exists():
        return json.loads(CONF.read_text())["chat_id"]
    for u in _api("getUpdates"):
        c = (u.get("message") or {}).get("chat") or {}
        if c.get("type") == "private":
            CONF.write_text(json.dumps({"chat_id": c["id"]}) + "\n")
            return c["id"]
    raise RuntimeError("apri il bot su Telegram e premi Avvia, poi riprova")


def verticale(f):
    """Versione 9:16 (1080x1920) per TikTok: immagine intera al centro, sfondo sfocato."""
    from PIL import Image, ImageFilter, ImageOps
    im = ImageOps.exif_transpose(Image.open(ROOT / f)).convert("RGB")
    W, H = 1080, 1920
    sf = ImageOps.fit(im, (W // 4, H // 4)).filter(ImageFilter.GaussianBlur(12)).resize((W, H))
    sf = Image.blend(sf, Image.new("RGB", (W, H), (0, 0, 0)), 0.35)
    im.thumbnail((W, H))
    sf.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    out = Path("/tmp") / ("tt-" + Path(f).stem + ".jpg")
    sf.save(out, quality=90)
    return out


def testo_tiktok(caption):
    """Dal testo dei social: tiene frase e informazioni, toglie link e hashtag lunghi, mette quelli da TikTok."""
    righe, partita = [], ""
    for r in caption.splitlines():
        if r.startswith("#"):
            partita = next((t for t in r.split() if t.startswith("#") and "Grifone" in t and t != "#ForzaGrifone"), "")
            continue
        if "Seguici" in r or "www." in r:
            continue
        righe.append(r)
    while righe and not righe[-1].strip():
        righe.pop()
    return "\n".join(righe) + "\n\n" + " ".join((([partita] if partita else []) + TT_TAG)[:5])


def invia(foto, caption, titolo):
    """foto: percorsi relativi al repo. Manda le immagini (album) e poi il testo da copiare."""
    if not TOKEN:
        return False
    cid = chat_id()
    _api("sendMessage", {"chat_id": cid, "text": f"🎬 Per TikTok — {titolo}\nSalva le foto e copia il testo qui sotto 👇"})
    imm = [verticale(f) for f in foto[:10]]
    if len(imm) == 1:
        _api("sendPhoto", {"chat_id": cid}, {"photo": (imm[0].name, imm[0].read_bytes())})
    else:
        media = [{"type": "photo", "media": f"attach://f{i}"} for i in range(len(imm))]
        _api("sendMediaGroup", {"chat_id": cid, "media": json.dumps(media)},
             {f"f{i}": (p.name, p.read_bytes()) for i, p in enumerate(imm)})
    _api("sendMessage", {"chat_id": cid, "text": testo_tiktok(caption)})
    return True


def prova():
    """Messaggio di prova con l'ultima grafica pubblicata."""
    reg = json.loads((ROOT / "data" / ".social.json").read_text()) if (ROOT / "data" / ".social.json").exists() else {}
    ultima = next((v for v in reversed(list(reg.values())) if isinstance(v, dict) and v.get("a4")), None)
    cid = chat_id()
    _api("sendMessage", {"chat_id": cid, "text": "✅ Bot del Grifone collegato! Da ora ti mando qui le grafiche per TikTok."})
    if ultima and (ROOT / ultima["a4"]).exists():
        import social, grafiche
        invia([ultima["a4"]], social.testo("locandina", grafiche.dati()), "locandina (prova)")
    print("messaggio di prova inviato")


if __name__ == "__main__":
    if not TOKEN:
        sys.exit("manca il secret TELEGRAM_BOT_TOKEN")
    prova()
