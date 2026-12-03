#!/bin/sh
# Start the site, or update it after changes:   sh deploy/deploy.sh
# 1. checks everything (deploy/preflight.py) and stops if something must be fixed first
# 2. builds and starts PostgreSQL, the back end and Caddy (database migrations run on start)
# 3. waits until https://SITE_HOST answers, then tells you what is still left to do
set -eu
cd "$(dirname "$0")/.."

python3 deploy/preflight.py

COMPOSE="docker compose -f deploy/docker-compose.yml --env-file deploy/.env"
$COMPOSE up -d --build --remove-orphans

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
