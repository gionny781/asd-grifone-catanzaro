"""Per i video TikTok inseriti in "Video" del pannello: ricava l'ID (anche dai link brevi
vm.tiktok.com) e scarica la copertina, così il sito la mostra. Lo lancia GitHub quando cambia data/video.json."""
import json, re, sys, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VIDEO, META, DIR = ROOT / "data/video.json", ROOT / "data/.video.json", ROOT / "images/video"
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"


def get(url, bytes_=False):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return (r.read() if bytes_ else r.read().decode("utf-8", "replace")), r.geturl()


def main():
    video = json.loads(VIDEO.read_text()) if VIDEO.exists() else []
    meta = json.loads(META.read_text()) if META.exists() else {}
    link = [str(v.get("youtube", "")).strip() for v in video if isinstance(v, dict)]
    nuovi = False
    for u in link:
        if "tiktok.com" not in u or (u in meta and meta[u].get("id")):
            continue
        try:
            vid = re.search(r"/video/(\d+)", u)
            finale = u
            if not vid:  # link breve: seguo il reindirizzamento
                _, finale = get(u)
                vid = re.search(r"/video/(\d+)", finale)
            info = json.loads(get("https://www.tiktok.com/oembed?url=" + urllib.parse.quote(finale, safe=""))[0])
            vid = vid.group(1) if vid else str(info.get("embed_product_id") or "")
            voce = {"id": vid, "url": finale.split("?")[0], "autore": info.get("author_name", "")}
            if info.get("thumbnail_url") and vid:
                dati, _ = get(info["thumbnail_url"], True)
                DIR.mkdir(parents=True, exist_ok=True)
                (DIR / f"tt-{vid}.jpg").write_bytes(dati)
                voce["copertina"] = f"images/video/tt-{vid}.jpg"
            meta[u] = voce
            nuovi = True
            print("ok", u, voce)
        except Exception as e:
            print("non riuscito", u, e, file=sys.stderr)
    for u in list(meta):  # tolgo i link non più usati
        if u not in link:
            meta.pop(u); nuovi = True
    if nuovi:
        META.write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
