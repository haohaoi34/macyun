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
umask 077
exec 9>.ops.lock
flock -n 9 || { echo '已有发布或恢复正在运行。'; exit 1; }

db_sql() { "${COMPOSE[@]}" exec -T db psql -X -At -v ON_ERROR_STOP=1 -U minibay "$@"; }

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

suffix="$(date -u +%Y%m%d%H%M%S)_$$"
trial="macyun_restore_$suffix"
old="macyun_previous_$suffix"
"${COMPOSE[@]}" exec -T db createdb -U minibay -T template0 "$trial"
trap '"${COMPOSE[@]}" exec -T db dropdb -U minibay --if-exists "$trial" >/dev/null 2>&1 || true' EXIT
age -d -i "$KEY" "$FILE" | "${COMPOSE[@]}" exec -T db pg_restore -U minibay -d "$trial" \
  --no-owner --no-privileges --single-transaction --exit-on-error

db_sql -d "$trial" -c \
  "SELECT 'users ' || count(*) FROM users UNION ALL SELECT 'orders ' || count(*) FROM orders UNION ALL SELECT 'ledger lines ' || count(*) FROM balance_txns UNION ALL SELECT 'latest order ' || coalesce(max(created_at)::text, '-') FROM orders"
invariants=$(db_sql -d "$trial" <<'SQL'
WITH ledger AS (SELECT user_id, sum(amount) AS amount FROM balance_txns GROUP BY user_id)
SELECT NOT EXISTS (SELECT 1 FROM users LEFT JOIN ledger ON users.id=ledger.user_id
                   WHERE users.balance<>coalesce(ledger.amount,0))
       AND NOT EXISTS (SELECT 1 FROM orders WHERE refund_amount>total);
SQL
)
[ "$invariants" = t ] || { echo '备份中的余额或退款校验未通过。'; exit 1; }
if [ "$TEST" = 1 ]; then
  echo '临时数据库恢复和余额、退款校验通过。'
  exit 0
fi

schema=$(db_sql -d "$trial" -c 'SELECT version_num FROM public.alembic_version ORDER BY version_num')
current_schema=$(db_sql -d minibay -c 'SELECT version_num FROM public.alembic_version ORDER BY version_num')
[ "$schema" = "$current_schema" ] || { echo '备份数据库结构和当前发布不一致，请先在隔离环境升级并验证备份。'; exit 1; }
sh db-roles.sh "$trial"

echo "这会用 $FILE 覆盖当前的正式数据库。备份之后产生的订单、充值和余额变动都会丢失。"
echo '切换前请通过支付渠道清算单核对恢复点后的交易，并暂停外部履约和写入。'
read -r -p "确认请输入 RESTORE：" ok
[ "$ok" = "RESTORE" ] || { echo "已取消。"; exit 1; }
bash ./backup.sh || { echo "恢复前的备份失败，为安全起见已停止。"; exit 1; }
exec 8>.backup.lock
flock -w 120 8 || { echo '数据库备份仍在运行。'; exit 1; }
"${COMPOSE[@]}" stop app

switch_db() {
  db_sql -d postgres -v source="$1" -v retained="$2" <<'SQL'
ALTER DATABASE minibay ALLOW_CONNECTIONS false;
SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname='minibay';
BEGIN;
ALTER DATABASE minibay RENAME TO :"retained";
ALTER DATABASE :"source" RENAME TO minibay;
ALTER DATABASE minibay ALLOW_CONNECTIONS true;
COMMIT;
SQL
}

if ! switch_db "$trial" "$old"; then
  db_sql -d postgres -c 'ALTER DATABASE minibay ALLOW_CONNECTIONS true'
  "${COMPOSE[@]}" start app
  echo '数据库切换失败。已重新启用原库。'
  exit 1
fi

if ! "${COMPOSE[@]}" start --wait --wait-timeout 120 app; then
  "${COMPOSE[@]}" stop app
  switch_db "$old" "$trial"
  "${COMPOSE[@]}" start --wait --wait-timeout 120 app
  echo '恢复库未通过健康检查。服务已切回原库。'
  exit 1
fi
echo "已切换恢复库。原库保留为 $old。请核对支付与履约记录，并从服务器移除恢复密钥。"
