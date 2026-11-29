#!/usr/bin/env bash
# Instala o capa-bot no VPS (Ubuntu/Debian). Rode como root, de dentro da pasta capa-bot:  bash instalar.sh
set -euo pipefail
DEST=/opt/capa-bot
apt-get update -y && apt-get install -y ffmpeg python3-venv
mkdir -p "$DEST"
cp -r ./* "$DEST"/
cp -n .env.example "$DEST/.env" || true     # não sobrescreve um .env já preenchido
cd "$DEST"
python3 -m venv venv
venv/bin/pip install -q -r requirements.txt
cp capa-bot.service /etc/systemd/system/capa-bot.service
systemctl daemon-reload
systemctl enable capa-bot
echo
echo "Instalado em $DEST."
echo "Agora edite o .env:   nano $DEST/.env"
echo "Depois inicie:        systemctl restart capa-bot && journalctl -u capa-bot -f"
