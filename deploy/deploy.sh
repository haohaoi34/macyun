#!/bin/sh
# Start the site, or update it after changes:   sh deploy/deploy.sh
# 1. checks everything (deploy/preflight.py) and stops if something must be fixed first
# 2. backs up the database before anything changes (when the site is already running); stops if the backup fails
# 3. builds the back end, upgrades the database (migrations), then starts PostgreSQL, the back end and Caddy
# 4. waits until https://SITE_HOST answers, then tells you what is still left to do
# Emergency only: SKIP_BACKUP=1 sh deploy/deploy.sh deploys without the backup in step 2.
# Back to the previous version of the program: sh deploy/deploy.sh rollback
set -eu
cd "$(dirname "$0")/.."

if [ "${1:-}" = rollback ]; then
  # Back to the version that ran before the last deploy. The database stays as it is: the deploy backed it up first
  # (deploy/backups, R2); a migration that must be undone needs deploy/restore.sh with that backup.
  COMPOSE="docker compose -f deploy/docker-compose.yml --env-file deploy/.env"
  docker image inspect macyun-app:previous >/dev/null 2>&1 || { echo "没有可以回滚的上一个版本"; exit 1; }
  CUR=$($COMPOSE images -q app | head -1)
  docker tag macyun-app:previous "$(docker image inspect --format '{{index .RepoTags 0}}' "$CUR")"
  $COMPOSE up -d --no-build --force-recreate app
  echo "✓ 已回滚到上一个版本的程序。数据库没有回滚；如果这次部署升级了数据库结构，请用 deploy/restore.sh 恢复部署前的备份。"
  exit 0
fi

python3 deploy/preflight.py

COMPOSE="docker compose -f deploy/docker-compose.yml --env-file deploy/.env"

if [ "${SKIP_BACKUP:-0}" != 1 ] && $COMPOSE ps --status running --services 2>/dev/null | grep -qx db; then
  echo "部署前先备份数据库…"
  if ! bash deploy/backup.sh; then
    echo "备份失败，部署已停止，网站没有任何改动。请先修好备份（原因见上面），再重新部署。"
    exit 1
  fi
fi

# Keep the image that is running now, so `sh deploy/deploy.sh rollback` can go back to it.
PREV=$($COMPOSE images -q app 2>/dev/null | head -1)
[ -n "$PREV" ] && docker tag "$PREV" macyun-app:previous

$COMPOSE build app
$COMPOSE up -d --wait db
echo "升级数据库结构…"
$COMPOSE run --rm app alembic upgrade head
$COMPOSE up -d --remove-orphans

HOST=$(grep -E '^SITE_HOST=' deploy/.env | head -1 | cut -d= -f2- | tr -d '"'"'"' ')
echo "等待 https://$HOST 可以访问（第一次启动要申请 HTTPS 证书，通常一分钟内）…"
i=0
until curl -fsS -o /dev/null --max-time 10 "https://$HOST/api/config"; do
  i=$((i + 1))
  if [ "$i" -ge 60 ]; then
    echo "3 分钟后仍无法访问 https://$HOST 。请检查：域名是否已解析到这台服务器、80 和 443 端口是否放行。"
    echo "查看 Caddy 日志：$COMPOSE logs --tail 80 caddy"
    exit 1
  fi
  sleep 3
done
echo "✓ https://$HOST 已经可以访问"

if ! $COMPOSE exec -T app python -m app.cli admins; then
  echo
  echo "还没有管理员账户，现在创建一个（密码至少 12 位）："
  printf '管理员邮箱：'
  read -r ADMIN
  $COMPOSE exec app python -m app.cli create-admin "$ADMIN"
  echo "然后打开 https://$HOST/admin/ 登录，按提示用手机验证器开启两步验证。"
fi
