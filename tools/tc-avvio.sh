#!/bin/sh
# Avvio del container "grifone-tuttocampo" su ZimaOS (scaricato e lanciato dal docker-compose).
# Serve la variabile GH_TOKEN con il token GitHub.
apk add --no-cache git tzdata >/dev/null
pip install -q --root-user-action=ignore --disable-pip-version-check beautifulsoup4
if [ -z "$GH_TOKEN" ]; then echo "ERRORE: manca GH_TOKEN"; sleep 3600; exit 1; fi
URL="https://x-access-token:${GH_TOKEN}@github.com/gionny781/asd-grifone-catanzaro.git"
if [ ! -d /repo/.git ]; then
  find /repo -mindepth 1 -delete 2>/dev/null
  git clone -q --depth 50 "$URL" /repo || { echo "ERRORE: clone non riuscito (token giusto?)"; sleep 600; exit 1; }
fi
git -C /repo remote set-url origin "$URL"
echo "pronto"
exec sh /repo/tools/tc-casa.sh
