#!/usr/bin/env python3
"""Genera sitemap.xml e robots.txt per Google Search Console."""
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
BASE = "https://www.asdgrifonecz.it/"
PAGINE = ["", "news.html", "classifica.html", "squadra.html", "societa.html", "galleria.html", "partner.html", "contatti.html", "partita.html", "privacy.html"]
oggi = date.today().isoformat()
urls = "\n".join(f"  <url><loc>{BASE}{p}</loc><lastmod>{oggi}</lastmod></url>" for p in PAGINE)
(ROOT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n')
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /tools/\n\nSitemap: {BASE}sitemap.xml\n")
print("ok")
