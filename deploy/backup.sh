#!/bin/sh
# Daily PostgreSQL backup, kept 30 days. On the server:  crontab -e  →  15 4 * * * /srv/minibay/deploy/backup.sh
# Copy the backups folder off the server regularly, and keep deploy/.env (FERNET_KEY!) somewhere safe as well:
# without FERNET_KEY the machine passwords in a backup cannot be read.
set -eu
cd "$(dirname "$0")"
mkdir -p backups
docker compose -f docker-compose.yml --env-file .env exec -T db pg_dump -U minibay -Fc minibay > "backups/minibay-$(date +%F).dump"
find backups -name 'minibay-*.dump' -mtime +30 -delete
