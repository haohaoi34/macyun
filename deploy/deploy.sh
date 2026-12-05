#!/bin/sh
# Publish a complete release, or switch to the previous release if its database schema is compatible.
set -eu
cd "$(dirname "$0")"
umask 077
exec 9>.ops.lock
flock -n 9 || { echo '已有发布或恢复正在运行。'; exit 1; }

compose() { docker compose -f docker-compose.yml --env-file .env "$@"; }
db() { compose exec -T db psql -X -At -v ON_ERROR_STOP=1 -U minibay -d minibay "$@"; }

release_env() {
  case "$1" in ''|*[!a-zA-Z0-9._-]*|.|..) echo '无效的发布版本'; return 1 ;; esac
  MACYUN_APP_IMAGE="macyun/app:$1"
  MACYUN_STATIC_DIR="./releases/$1/static"
  MACYUN_CADDY_FILE="./releases/$1/Caddyfile"
  export MACYUN_APP_IMAGE MACYUN_STATIC_DIR MACYUN_CADDY_FILE
}

revision() { db -c 'SELECT version_num FROM public.alembic_version ORDER BY version_num'; }

healthy() {
  host=$(sed -n 's/^SITE_HOST=//p' .env | tail -1 | tr -d '"'"'"' ')
  test -n "$host"
  curl --fail --silent --show-error --retry 8 --retry-connrefused --retry-max-time 90 --max-time 10 \
    --resolve "$host:443:127.0.0.1" "https://$host/api/health" -o /dev/null &&
  curl --fail --silent --show-error --max-time 10 --resolve "$host:443:127.0.0.1" \
    "https://$host/_release.txt" | grep -Fxq "$1"
}

promote() {
  release_env "$1"
  compose up -d --no-build --wait --wait-timeout 120 app caddy && healthy "$1"
}

previous=$(cat releases/current 2>/dev/null || true)
if [ "${1:-}" = rollback ]; then
  target=$(cat releases/previous 2>/dev/null || true)
  [ -n "$target" ] || { echo '没有保存的上一个完整发布。'; exit 1; }
  release_env "$target"
  [ "$(revision)" = "$(cat "releases/$target/schema")" ] || {
    echo '上一版本的数据库结构与当前不一致。请发布向前修复版，或按恢复预案处理。'; exit 1;
  }
  if promote "$target"; then
    printf '%s\n' "$previous" > releases/previous
    printf '%s\n' "$target" > releases/current
    echo "已回滚到 $target。"
  else
    [ -z "$previous" ] || promote "$previous"
    exit 1
  fi
  exit 0
fi

release="$(date -u +%Y%m%dT%H%M%SZ)-$(git -C .. rev-parse --short HEAD 2>/dev/null || echo local)-$$"
mkdir -p "releases/$release"
static="$PWD/releases/$release/static"
mkdir -p state
python3 ../tools/site_build.py --output "$static" --state state/site-build.json
python3 preflight.py --directory "$static"
python3 ../tools/site_check.py --directory "$static"
cp Caddyfile "releases/$release/Caddyfile"
printf '%s\n' "$release" > "releases/$release/static/_release.txt"
chmod a+rX "releases/$release/static"
chmod a+r "releases/$release/Caddyfile" "releases/$release/static/_release.txt"

release_env "$release"
compose build app
compose up -d --no-recreate --wait --wait-timeout 120 db
has_tables=$(db -c "SELECT EXISTS (SELECT 1 FROM pg_tables WHERE schemaname='public')")
if [ "$has_tables" = t ]; then
  echo '为现有数据库创建发布前备份。'
  bash backup.sh
fi
compose up -d --wait --wait-timeout 120 db
sh db-roles.sh
expected=$(compose run --rm --no-deps migrate heads | sed -n 's/ (head)$//p' | sort)
[ -n "$expected" ] || { echo '无法读取发布镜像的 Alembic 版本。'; exit 1; }
current=''
if [ "$has_tables" = t ]; then current=$(revision); fi
if [ "$current" != "$expected" ]; then
  compose stop app
  if ! compose run --rm --no-deps migrate upgrade head; then
    if [ "$has_tables" = t ] && [ "$(revision)" = "$current" ]; then
      compose start app || true
    fi
    echo '迁移失败，请检查日志及发布前备份。'
    exit 1
  fi
  sh db-roles.sh
fi
[ "$(revision)" = "$expected" ] || { echo '数据库版本与发布镜像不一致。'; exit 1; }
printf '%s\n' "$expected" > "releases/$release/schema"

if ! promote "$release"; then
  if [ -n "$previous" ] && [ "$(cat "releases/$previous/schema")" = "$expected" ]; then
    promote "$previous"
  fi
  echo '新版本未通过就绪检查。请检查发布日志。'
  exit 1
fi

if [ -n "$previous" ]; then printf '%s\n' "$previous" > releases/previous; fi
printf '%s\n' "$release" > releases/current.tmp
mv releases/current.tmp releases/current
echo "已发布 $release。"
# remember what this release published (sitemap dates), then tell the search engines which pages changed
cp "$static/_srv/build-state.json" state/site-build.json
python3 ../tools/push_urls.py --file "$static/_srv/changed-urls.txt" --env .env || true
if ! compose exec -T app python -m app.cli admins; then
  echo '请运行 docker compose exec app python -m app.cli create-admin 邮箱，然后在后台设置两步验证。'
fi
