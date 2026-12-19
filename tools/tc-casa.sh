#!/bin/sh
# Gira nel container "grifone-tuttocampo" su ZimaOS: legge Tuttocampo da casa
# (Tuttocampo blocca i server di GitHub) e manda i dati al sito.
# Weekend 13-19: ogni 10 minuti. Altrimenti: ogni ora. Alle 3 di notte rilegge tutte le giornate.
cd /repo || exit 1
git config user.name "grifone-casa"
git config user.email "gionny781@users.noreply.github.com"
while true; do
  git fetch -q origin main && git reset -q --hard origin/main
  ora=$(date +%H); giorno=$(date +%u)
  if [ "$ora" = "03" ]; then export TC_TUTTE=1; else unset TC_TUTTE; fi
  echo "$(date '+%d/%m %H:%M') lettura Tuttocampo"
  python3 tools/tuttocampo.py
  if [ -n "$(git status --porcelain data/tuttocampo.json images/tc)" ]; then
    git add data/tuttocampo.json images/tc
    git commit -qm "Dati Tuttocampo aggiornati (da casa)"
    git push -q origin HEAD:main && echo "  inviato al sito" || echo "  invio non riuscito"
  fi
  # dopo una partita appena finita, "bussa" a GitHub ogni giro per 2 ore:
  # serve a pubblicare il risultato sui social 30 minuti dopo il fischio finale
  if python3 -c "import json,datetime as d,sys;t=json.load(open('data/tuttocampo.json')).get('ultima_terminata_dal');sys.exit(0 if t and (d.datetime.now()-d.datetime.fromisoformat(t)).total_seconds()<7200 else 1)" 2>/dev/null; then
    date > battito.txt && git add battito.txt && git commit -qm "battito $(date +%H:%M)"
    git push -q -f origin HEAD:refs/heads/battito && echo "  battito per il risultato"
    git reset -q --hard origin/main
  fi
  if [ "$giorno" -ge 6 ] && [ "$ora" -ge 13 ] && [ "$ora" -lt 20 ]; then sleep 600; else sleep 3600; fi
done
