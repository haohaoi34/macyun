#!/usr/bin/env bash
# Restore an encrypted backup made by backup.sh. The private key (macyun-backup.key) is needed; copy it to the
# server only for the restore, and delete it afterwards.
#
#   Test a backup without touching the live data (do this once a month):
#     bash deploy/restore.sh --test backups/macyun-20261203T041500Z.dump.age /root/macyun-backup.key
#     → restores into a scratch database, counts users, orders and ledger lines, then drops it again
#
#   Replace the live database (the site stops for a moment; asks for confirmation):
#     bash deploy/restore.sh backups/macyun-20261203T041500Z.dump.age /root/macyun-backup.key
#
# A backup that is only in R2: give just its file name, e.g.  bash deploy/restore.sh --test macyun-20261203T041500Z.dump.age /root/macyun-backup.key
# (list them with: rclone lsf offsite:<bucket>/macyun/ after sourcing deploy/offsite.sh, or in the Cloudflare dashboard)
set -euo pipefail
cd "$(dirname "$0")"
COMPOSE=(docker compose -f docker-compose.yml --env-file .env)

TEST=0
if [ "${1:-}" = "--test" ]; then TEST=1; shift; fi
FILE=${1:-}
KEY=${2:-}
# A backup that is only in R2: give its name (macyun-….dump.age) and it is downloaded into deploy/backups first.
if [ -n "$FILE" ] && [ ! -f "$FILE" ] && [ -f .env ] && [ "${FILE#*/}" = "$FILE" ]; then
  val() { { grep -E "^$1=" .env || true; } | tail -1 | cut -d= -f2- | sed -e 's/^["'\'']//' -e 's/["'\'']$//'; }
  . ./offsite.sh
  offsite_setup
  if [ -n "$OFFSITE_BUCKET" ] && command -v rclone >/dev/null; then
    umask 077
    mkdir -p backups
    echo "从 R2 下载 $FILE …"
    rclone copyto "offsite:$OFFSITE_BUCKET/$OFFSITE_PREFIX$FILE" "backups/$FILE" --s3-no-check-bucket && FILE="backups/$FILE"
  fi
fi
if [ -z "$FILE" ] || [ -z "$KEY" ] || [ ! -f "$FILE" ] || [ ! -f "$KEY" ]; then
  sed -n '2,13p' "$0"
  exit 2
fi
command -v age >/dev/null || { echo "需要 age：apt-get install age"; exit 1; }

if [ "$TEST" = 1 ]; then
  DB=restore_check_$$
  "${COMPOSE[@]}" exec -T db createdb -U minibay "$DB"
  trap '"${COMPOSE[@]}" exec -T db dropdb -U minibay --if-exists "$DB" >/dev/null 2>&1 || true' EXIT
  age -d -i "$KEY" "$FILE" | "${COMPOSE[@]}" exec -T db pg_restore -U minibay -d "$DB" --no-owner --exit-on-error
  "${COMPOSE[@]}" exec -T db psql -U minibay -d "$DB" -At -c \
    "SELECT 'users ' || count(*) FROM users UNION ALL SELECT 'orders ' || count(*) FROM orders UNION ALL SELECT 'ledger lines ' || count(*) FROM balance_txns UNION ALL SELECT 'latest order ' || coalesce(max(created_at)::text, '-') FROM orders"
  echo "✓ 这个备份可以正常恢复（已在临时数据库里验证，正式数据没有变化）。"
  exit 0
fi

echo "这会用 $FILE 覆盖当前的正式数据库。备份之后产生的订单、充值和余额变动都会丢失。"
read -r -p "确认请输入 RESTORE：" ok
[ "$ok" = "RESTORE" ] || { echo "已取消。"; exit 1; }
bash ./backup.sh || { echo "恢复前的备份失败，为安全起见已停止。"; exit 1; }
"${COMPOSE[@]}" stop app
age -d -i "$KEY" "$FILE" | "${COMPOSE[@]}" exec -T db pg_restore -U minibay -d minibay --clean --if-exists --no-owner --exit-on-error
"${COMPOSE[@]}" start app
echo "✓ 已恢复。恢复前的数据库也先备份了一份（见 deploy/backups 里最新的文件）。请删除服务器上的私钥文件：rm $KEY"
