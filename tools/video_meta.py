"""Sistema i video della sezione "Video" del pannello. Lo lancia GitHub quando cambia data/video.json.
- TikTok: ricava l'ID (anche dai link brevi) e scarica la copertina.
- Video caricati dal telefono: li comprime per il web (720p, mp4) e ne estrae una copertina.
I dati ricavati finiscono in data/.video.json."""
import json, re, shutil, subprocess, sys, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VIDEO, META, DIR = ROOT / "data/video.json", ROOT / "data/.video.json", ROOT / "images/video"
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"


def get(url, bytes_=False):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return (r.read() if bytes_ else r.read().decode("utf-8", "replace")), r.geturl()


def tiktok(u):
    vid = re.search(r"/video/(\d+)", u)
    finale = u
    if not vid:  # link breve: seguo il reindirizzamento
        _, finale = get(u)
        vid = re.search(r"/video/(\d+)", finale)
    info = json.loads(get("https://www.tiktok.com/oembed?url=" + urllib.parse.quote(finale, safe=""))[0])
    vid = vid.group(1) if vid else str(info.get("embed_product_id") or "")
    voce = {"id": vid, "url": finale.split("?")[0]}
    if info.get("thumbnail_url") and vid:
        dati, _ = get(info["thumbnail_url"], True)
        DIR.mkdir(parents=True, exist_ok=True)
        (DIR / f"tt-{vid}.jpg").write_bytes(dati)
        voce["copertina"] = f"images/video/tt-{vid}.jpg"
    return voce


def caricato(rel):
    """Comprime il video caricato (se serve) e crea la copertina. Restituisce (nuovo percorso, voce)."""
    src = ROOT / rel.lstrip("/")
    if not src.exists():
        raise FileNotFoundError(rel)
    out = src.with_name(src.stem + "-web.mp4") if not src.stem.endswith("-web") else src
    if out != src:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vf",
                        "scale='if(gt(iw,ih),min(1280,iw),-2)':'if(gt(iw,ih),-2,min(1280,ih))'",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)], check=True)
        src.unlink()  # tengo solo la versione leggera
    DIR.mkdir(parents=True, exist_ok=True)
    cop = DIR / (out.stem + ".jpg")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1", "-i", str(out), "-frames:v", "1",
                    "-vf", "scale='min(960,iw)':-2", "-q:v", "3", str(cop)], check=True)
    if not cop.exists() or cop.stat().st_size == 0:  # video più corto di 1 secondo
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out), "-frames:v", "1", "-q:v", "3", str(cop)], check=True)
    nuovo = str(out.relative_to(ROOT))
    return nuovo, {"copertina": str(cop.relative_to(ROOT))}


def main():
    video = json.loads(VIDEO.read_text()) if VIDEO.exists() else []
    meta = json.loads(META.read_text()) if META.exists() else {}
    cambiato_video = cambiato_meta = False
    usati = set()
    for v in video:
        if not isinstance(v, dict):
            continue
        u = str(v.get("youtube") or "").strip()
        f = str(v.get("file") or "").strip()
        try:
            if f:
                if not f.lstrip("/").endswith("-web.mp4") or f.lstrip("/") not in meta:
                    if not shutil.which("ffmpeg"):
                        raise RuntimeError("ffmpeg mancante")
                    nuovo, voce = caricato(f)
                    if nuovo != f.lstrip("/"):
                        v["file"] = nuovo
                        cambiato_video = True
                    meta[nuovo] = voce
                    cambiato_meta = True
                    print("video sistemato", nuovo)
                usati.add(v["file"].lstrip("/"))
            if u:
                usati.add(u)
                if "tiktok.com" in u and not (u in meta and meta[u].get("id")):
                    meta[u] = tiktok(u)
                    cambiato_meta = True
                    print("tiktok", u, meta[u])
        except Exception as e:
            print("non riuscito", u or f, e, file=sys.stderr)
    for k in list(meta):  # tolgo quello che non è più usato
        if k not in usati:
            meta.pop(k)
            cambiato_meta = True
    if cambiato_video:
        VIDEO.write_text(json.dumps(video, ensure_ascii=False, indent=2) + "\n")
    if cambiato_meta:
        META.write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
