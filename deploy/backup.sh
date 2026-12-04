#!/usr/bin/env bash
# Encrypted, off-site database backup. server-setup.sh runs it every hour from cron; by hand:  bash deploy/backup.sh
#
#   1. pg_dump inside the database container
#   2. encrypted on the fly with age to BACKUP_AGE_RECIPIENT (a public key: the matching private key is kept OFF this
#      server, so someone who breaks into the server cannot read old backups)
#   3. copied to a Cloudflare R2 bucket (BACKUP_R2_ACCOUNT_ID, BACKUP_S3_*; any S3-compatible storage also works), so a
#      dead disk, ransomware or a deleted server does not take the backups with it
#   4. local copies are kept 3 days; off-site copies are kept by the bucket's lock and lifecycle rules (see README)
#
# Nothing unencrypted is written to disk. On any failure it sends a Telegram security message (through the app) and
# exits with an error; after a success the back-office dashboard shows the time of the last backup.
set -euo pipefail
cd "$(dirname "$0")"
ENV_FILE=.env
COMPOSE=(docker compose -f docker-compose.yml --env-file "$ENV_FILE")

val() { { grep -E "^$1=" "$ENV_FILE" || true; } | tail -1 | cut -d= -f2- | sed -e 's/^["'\'']//' -e 's/["'\'']$//'; }

alert() {
  "${COMPOSE[@]}" exec -T app python -m app.cli alert "数据库备份失败：$1" >/dev/null 2>&1 || true
}
fail() {
  echo "$(date -u +%FT%TZ) backup FAILED: $1" >&2
  alert "$1"
  rm -f "${PART:-}"
  exit 1
}
trap 'fail "第 $LINENO 行出错"' ERR

[ -f "$ENV_FILE" ] || fail "没有 deploy/.env"
RECIPIENT=$(val BACKUP_AGE_RECIPIENT)
[ -n "$RECIPIENT" ] || fail "deploy/.env 里没有填 BACKUP_AGE_RECIPIENT（备份加密公钥）"
command -v age >/dev/null || fail "服务器上没有 age（运行 deploy/server-setup.sh 会安装）"

umask 077
exec 8>.backup.lock
flock -w 120 8 || fail "另一项备份或数据库切换仍在运行"
mkdir -p backups
chmod 700 backups
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
NAME="macyun-$STAMP.dump.age"
OUT="backups/$NAME"
PART="$OUT.part"

role=$("${COMPOSE[@]}" exec -T db psql -X -At -v ON_ERROR_STOP=1 -U minibay -d minibay \
  -c "SELECT rolname FROM pg_roles WHERE rolname='macyun_backup'")
dump_args=(-U minibay --no-privileges -Fc minibay)
if [ "$role" = macyun_backup ]; then dump_args+=(--role=macyun_backup); fi
"${COMPOSE[@]}" exec -T db pg_dump "${dump_args[@]}" | age -r "$RECIPIENT" -o "$PART" || fail "导出或加密数据库时出错"
SIZE=$(stat -c %s "$PART")
[ "$SIZE" -gt 1024 ] || fail "备份文件只有 $SIZE 字节，数据库可能没有导出成功"
mv "$PART" "$OUT"
PART=""

OFFSITE=no
. ./offsite.sh
offsite_setup
if [ -n "$OFFSITE_BUCKET" ]; then
  command -v rclone >/dev/null || fail "服务器上没有 rclone（运行 deploy/server-setup.sh 会安装）"
  # An "Object Read & Write" token limited to this one bucket is enough; R2 bucket lock rules keep the copies from
  # being deleted or overwritten, even by someone who takes over this server (see README).
  rclone copyto "$OUT" "offsite:$OFFSITE_BUCKET/$OFFSITE_PREFIX$NAME" --immutable --s3-no-check-bucket --retries 5 --low-level-retries 10 \
    || fail "上传到异地存储（R2）失败"
  OFFSITE=yes
fi

find backups -maxdepth 1 -name 'macyun-*.dump.age' -mmin +4320 -delete
find backups -maxdepth 1 -name '*.part' -mmin +120 -delete
# Backups from before this version were not encrypted: remove them once they are 3 days old.
find backups -maxdepth 1 -name 'minibay-*.dump' -mmin +4320 -delete

"${COMPOSE[@]}" exec -T app python -m app.cli backup-ok "$NAME" "$SIZE" "$OFFSITE" >/dev/null 2>&1 || true
echo "$(date -u +%FT%TZ) backup ok: $NAME ($SIZE bytes, off-site: $OFFSITE)"
