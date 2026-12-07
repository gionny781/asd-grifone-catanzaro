#!/usr/bin/env python3
"""Aggiorna le tendine del pannello (.pages.yml): convocati / titolari / panchina
con i nomi della rosa (data/calciatori.json) e l'avversario con le squadre
(data/squadre.json). Lo lancia GitHub quando la rosa o le squadre cambiano."""
import json
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
ORD = {"Portiere": 0, "Difensore": 1, "Centrocampista": 2, "Attaccante": 3}
SIGLA = {"Portiere": "POR", "Difensore": "DIF", "Centrocampista": "CEN", "Attaccante": "ATT"}

rosa = [r for r in json.loads((ROOT / "data/calciatori.json").read_text()) if isinstance(r, dict) and str(r.get("nome", "")).strip()]
rosa.sort(key=lambda r: (ORD.get(r.get("ruolo"), 9), r["nome"].split()[-1].lower()))
values = [{"value": r["nome"].strip(),
           "label": f'{r["nome"].strip()} – {SIGLA.get(r.get("ruolo"), "?")}' + (f' {r["numero"]}' if r.get("numero") else "")} for r in rosa]
if not values:
    values = [{"value": "", "label": "(rosa vuota)"}]

sq_file = ROOT / "data/squadre.json"
squadre = json.loads(sq_file.read_text()) if sq_file.exists() else []
squadre = sorted({str(x.get("nome", "")).strip() for x in squadre if isinstance(x, dict)} - {""}, key=str.lower)
sq_values = [{"value": n, "label": n} for n in squadre] or [{"value": "", "label": "(nessuna squadra: aggiungila in Squadre avversarie)"}]

cfg_path = ROOT / ".pages.yml"
cfg = yaml.safe_load(cfg_path.read_text())
partita = next(c for c in cfg["content"] if c["name"] == "partita")
def campo(name, label, multiple):
    return {"name": name, "label": label, "type": "select",
            "options": {"values": values, "multiple": multiple, "placeholder": "Scegli dalla rosa…"}}

nuovi = []
for f in partita["fields"]:
    n = f.get("name")
    if n == "avversario":
        nuovi.append({"name": "avversario", "label": "Avversario (se manca, aggiungilo prima in 🛡️ Squadre avversarie)", "type": "select",
                      "options": {"values": sq_values, "placeholder": "Scegli la squadra…"}})
    elif n == "convocati":
        nuovi.append(campo("convocati", "Convocati (scegli dalla rosa, anche tanti insieme)", True))
    elif n == "panchina":
        nuovi.append(campo("panchina", "Panchina (scegli dalla rosa)", True))
    elif n == "titolari":
        nuovi.append({"name": "titolari",
                      "label": "Titolari (11) – l'ordine sul campo lo fa il sito in base al ruolo in rosa",
                      "type": "object", "list": True,
                      "fields": [campo("nome", "Giocatore", False),
                                 {"name": "capitano", "label": "Capitano", "type": "boolean"}]})
    else:
        nuovi.append(f)
partita["fields"] = nuovi
cfg_path.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False, width=200))
print(f"tendine aggiornate: {len(values)} giocatori, {len(squadre)} squadre")
