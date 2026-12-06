#!/bin/bash
# macyun 代理：装在每台出租的 Mac 上，以 root 身份由 launchd 常驻运行。
#
# 它主动连接服务器（Mac 在家宽里没有公网地址也没关系）：每 30 秒上报一次资源和远程软件的状态，
# 并领取后台下发的任务。任务只有固定的几种（见 run_job），代理从不执行服务器发来的任意命令。
# 新的密码和连接码都在这台 Mac 上生成，经 HTTPS 回报给服务器。
#
# 用法（都需要 sudo）：
#   agent.sh status     查看配置和状态
#   agent.sh once       立即上报一次并执行收到的任务（排查问题用）
#   agent.sh probe      打印诊断信息
#   agent.sh run        常驻运行（launchd 用）
#   agent.sh register <服务器> <登记密钥> [运维账户]   安装脚本调用
#   agent.sh pair-run <服务器>   安装包通过后台审核登记，成功后常驻运行
#
# 兼容 macOS 自带的 bash 3.2，只用系统自带的命令。

AGENT_VERSION="1.4.0"

ROOT="${MACYUN_ROOT:-}"                        # 仅供测试：把所有文件放到另一个根目录下
APPS="${MACYUN_APPS:-/Applications}"
HOME_DIR="$ROOT/Library/Application Support/Macyun"
CONF="$HOME_DIR/agent.conf"
STATE="$HOME_DIR/state"
LOG="$ROOT/Library/Logs/macyun-agent.log"
PAIR_STATUS="$ROOT/Library/Logs/macyun-enrollment-status.txt"
export PATH="${MACYUN_PATH:+$MACYUN_PATH:}/usr/bin:/bin:/usr/sbin:/sbin:/usr/libexec:/usr/local/bin:/opt/homebrew/bin"
export LC_ALL=C
umask 077

SERVER="" TOKEN="" MACHINE_ID="" OPS_USER=""
INTERVAL=30
SELF_SHA=""
JOB_ID="" JOB_KIND="" JOB_ARGS=""
ONCE=0

# ---------------------------------------------------------------- 基础

log() {
  mkdir -p "$(dirname "$LOG")" 2>/dev/null
  if [ -f "$LOG" ] && [ "$(wc -c < "$LOG" 2>/dev/null || echo 0)" -gt 5000000 ]; then mv -f "$LOG" "$LOG.1"; fi
  printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" >> "$LOG"
  [ "$ONCE" = 1 ] && printf '%s\n' "$*" >&2
  return 0
}

conf_get() { [ -f "$CONF" ] && sed -n "s/^$1=//p" "$CONF" | head -1; }

load_conf() {
  SERVER=$(conf_get SERVER); TOKEN=$(conf_get TOKEN); MACHINE_ID=$(conf_get MACHINE_ID); OPS_USER=$(conf_get OPS_USER)
  if [ -z "$SERVER" ] || [ -z "$TOKEN" ]; then
    echo "这台 Mac 还没有登记（$CONF 不存在或不完整），请重新运行安装命令" >&2
    return 1
  fi
  printf 'Authorization: Bearer %s\n' "$TOKEN" > "$STATE/auth.hdr"
  chmod 600 "$STATE/auth.hdr"
}

state_get() { [ -f "$STATE/$1" ] && head -1 "$STATE/$1"; }
state_put() { printf '%s\n' "$2" > "$STATE/$1"; }

b64dec() {
  [ "$1" = "-" ] && return 0
  printf '%s' "$1" | base64 -D 2>/dev/null || printf '%s' "$1" | base64 -d 2>/dev/null
}

# 把秘密写进只有 root 能读的临时文件，用 curl 的 @文件 方式发送，避免出现在进程列表里
secret_file() {
  local f
  f=$(mktemp "$STATE/s.XXXXXX") || return 1
  printf '%s' "$1" > "$f"
  echo "$f"
}

# api <路径> <输出文件> [curl 参数...]  →  打印 HTTP 状态码
api() {
  local path="$1" out="$2"
  shift 2
  curl -sS --max-time 60 -o "$out" -w '%{http_code}' -H @"$STATE/auth.hdr" -A "macyun-agent/$AGENT_VERSION" \
       "$@" "$SERVER/api/agent/$path" 2>>"$LOG"
}

# 命令超时：with_timeout <秒> <命令...>
with_timeout() {
  local secs="$1"
  shift
  "$@" &
  local pid=$!
  ( sleep "$secs"; kill -9 "$pid" ) >/dev/null 2>&1 &
  local watcher=$!
  wait "$pid"
  local rc=$?
  kill "$watcher" >/dev/null 2>&1
  wait "$watcher" 2>/dev/null
  return $rc
}

# 以某个用户的身份、在他的登录会话里运行（UU 远程的命令行要连到正在运行的 UU 主程序）
as_user() {
  local u="$1" uid
  shift
  uid=$(id -u "$u" 2>/dev/null) || return 1
  launchctl asuser "$uid" sudo -u "$u" -H "$@"
}

console_user() {
  echo "show State:/Users/ConsoleUser" | scutil 2>/dev/null | awk '/Name :/ && $3 != "loginwindow" {print $3; exit}'
}

rand_from() {   # rand_from <字符集> <长度>
  local s=""
  while [ ${#s} -lt "$2" ]; do
    s="$s$(head -c 512 /dev/urandom | tr -dc "$1")"
  done
  printf '%s' "${s:0:$2}"
}

new_uu_code() {   # UU 远程要求 8–16 位，包含数字和大写字母
  local c
  while :; do
    c=$(rand_from 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789' 10)
    case "$c" in *[0-9]*) case "$c" in *[A-Z]*) printf '%s' "$c"; return ;; esac ;; esac
  done
}

new_password() {
  local p
  while :; do
    p=$(rand_from 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789' 14)
    case "$p" in *[0-9]*) case "$p" in *[a-z]*) case "$p" in *[A-Z]*) printf '%s' "$p"; return ;; esac ;; esac ;; esac
  done
}

# ---------------------------------------------------------------- 硬件与资源

serial_number() {
  ioreg -c IOPlatformExpertDevice -d 2 2>/dev/null | awk -F'"' '/IOPlatformSerialNumber/ {print $4; exit}'
}

hw_text() { system_profiler SPHardwareDataType 2>/dev/null; }
gpu_cores() { system_profiler SPDisplaysDataType 2>/dev/null | grep -i 'Total Number of Cores'; }
disk_bytes() { diskutil info disk0 2>/dev/null | sed -n 's/.*Disk Size:.*(\([0-9]*\) Bytes).*/\1/p' | head -1; }
mem_bytes() { sysctl -n hw.memsize 2>/dev/null; }
os_version() { echo "$(sw_vers -productVersion 2>/dev/null) ($(sw_vers -buildVersion 2>/dev/null))"; }
computer_name() { scutil --get ComputerName 2>/dev/null || hostname; }

m_cpu() {
  top -l 2 -n 0 -s 1 2>/dev/null | awk '/CPU usage/ {idle=$7} END {sub(/%/, "", idle); if (idle != "") printf "%.1f", 100 - idle}'
}

m_mem_used() {
  vm_stat 2>/dev/null | awk '
    /page size of/ { for (i = 1; i <= NF; i++) if ($i ~ /^[0-9]+$/) ps = $i }
    /^Pages active/ { sub(/\./, "", $3); a = $3 }
    /^Pages wired down/ { sub(/\./, "", $4); w = $4 }
    /^Pages occupied by compressor/ { sub(/\./, "", $5); c = $5 }
    END { if (ps) printf "%.0f", (a + w + c) * ps }'
}

m_disk() {   # 打印「总字节 已用字节」；APFS 下用数据卷所在容器的总量减去可用量
  { df -k /System/Volumes/Data 2>/dev/null || df -k /; } | awk 'NR == 2 {printf "%.0f %.0f", $2 * 1024, ($2 - $4) * 1024}'
}

m_gpu() {
  ioreg -r -d 1 -w 0 -c IOAccelerator 2>/dev/null | grep -o '"Device Utilization %"=[0-9]*' | head -1 | cut -d= -f2
}

m_uptime() {
  local boot
  boot=$(sysctl -n kern.boottime 2>/dev/null | sed -n 's/^{ sec = \([0-9]*\),.*/\1/p')   # "{ sec = 1764790000, usec = 0 } ..."
  [ -n "$boot" ] && echo $(( $(date +%s) - boot ))
}

net_iface() { route -n get default 2>/dev/null | awk '/interface:/ {print $2; exit}'; }

m_net() {   # 打印「接收字节 发送字节」（开机以来累计，服务器算速度）
  netstat -ibn 2>/dev/null | awk -v i="$1" '$1 == i && $3 ~ /^<Link/ {print $7, $10; exit}'
}

# ---------------------------------------------------------------- 远程软件

# 后台「代理设置」可以指定路径，否则按名字和 Bundle ID 查找
find_app() {   # find_app <uu|sunlogin> <指定的路径>
  local kind="$1" given="$2" a name bid
  if [ -n "$given" ]; then [ -d "$ROOT$given" ] && { echo "$ROOT$given"; return 0; }; return 1; fi
  for a in "$APPS"/*.app; do
    [ -d "$a" ] || continue
    name=$(basename "$a")
    case "$kind:$name" in
      uu:*加速*|uu:*Booster*) continue ;;
      uu:*UU*远程*|uu:*UURemote*|uu:*"UU Remote"*|uu:*GameViewer*|uu:*uuyc*) echo "$a"; return 0 ;;
      sunlogin:*Sunlogin*|sunlogin:*向日葵*|sunlogin:*Oray*) echo "$a"; return 0 ;;
    esac
  done
  for a in "$APPS"/*.app; do
    [ -f "$a/Contents/Info.plist" ] || continue
    bid=$(PlistBuddy -c 'Print :CFBundleIdentifier' "$a/Contents/Info.plist" 2>/dev/null | tr 'A-Z' 'a-z')
    case "$kind:$bid" in
      uu:*accelerat*|uu:*booster*) continue ;;
      uu:*gameviewer*|uu:*uuyc*|uu:*uuremote*) echo "$a"; return 0 ;;
      sunlogin:*oray*|sunlogin:*sunlogin*) echo "$a"; return 0 ;;
    esac
  done
  return 1
}

cached_app() {   # cached_app <uu|sunlogin>：10 分钟内复用上次的查找结果（心跳每 30 秒都要用）
  local kind="$1" given p at now
  given=$(state_get "given_${kind}_app")
  p=$(state_get "app_$kind"); at=$(state_get "app_${kind}_at"); now=$(date +%s)
  if [ -n "$at" ] && [ $((now - at)) -lt 600 ] && [ "$(state_get "app_${kind}_for")" = "$given" ]; then
    [ "$p" = "-" ] && return 1
    [ -d "$p" ] && { echo "$p"; return 0; }
  fi
  p=$(find_app "$kind" "$given") || p="-"
  state_put "app_$kind" "$p"; state_put "app_${kind}_at" "$now"; state_put "app_${kind}_for" "$given"
  [ "$p" = "-" ] && return 1
  echo "$p"
}

uu_app() { cached_app uu; }
sunlogin_app() { cached_app sunlogin; }
forget_apps() { rm -f "$STATE"/app_* "$STATE"/uu_cli_*; }

uu_cli() {
  local given f app at now
  given=$(state_get given_uu_cli)
  if [ -n "$given" ]; then
    [ -x "$ROOT$given" ] && { echo "$ROOT$given"; return 0; }
    return 1
  fi
  f=$(state_get uu_cli_path); at=$(state_get uu_cli_at); now=$(date +%s)
  if [ -n "$at" ] && [ $((now - at)) -lt 600 ]; then
    [ "$f" = "-" ] && return 1
    [ -x "$f" ] && { echo "$f"; return 0; }
  fi
  f=$(command -v uuyc-cli 2>/dev/null)
  if [ -z "$f" ]; then
    app=$(uu_app)
    f=$( { [ -n "$app" ] && find "$app" -maxdepth 6 -name 'uuyc-cli*' -type f 2>/dev/null
           find /usr/local/bin /opt/homebrew/bin "$ROOT/Library/Application Support" -maxdepth 4 -name 'uuyc-cli*' -type f 2>/dev/null; } |
         while read -r c; do [ -x "$c" ] && { echo "$c"; break; }; done )
  fi
  state_put uu_cli_path "${f:--}"; state_put uu_cli_at "$now"
  [ -n "$f" ] && echo "$f"
}

app_running() { [ -n "$1" ] && pgrep -f "$1/Contents/MacOS/" >/dev/null 2>&1; }

tool_state() {   # missing | installed | running
  if [ -z "$1" ]; then echo missing; elif app_running "$1"; then echo running; else echo installed; fi
}

ssh_state() {
  netstat -an -p tcp 2>/dev/null | awk '$4 ~ /\.22$/ && $6 == "LISTEN" {f = 1} END {print (f ? "on" : "off")}'
}

# 在客户的登录会话里运行 UU 远程命令行。UU 主程序必须在运行，并且已经授权。
UU_OUT=""
uu() {
  local cu cli
  cu=$(console_user)
  if [ -z "$cu" ]; then UU_OUT="没有用户登录桌面（停在登录界面），UU 远程无法运行"; return 90; fi
  cli=$(uu_cli) || { UU_OUT="找不到 uuyc-cli 命令行"; return 91; }
  UU_OUT=$(with_timeout 25 as_user "$cu" "$cli" "$@" 2>&1)
}

uu_start() {
  local app cu
  app=$(uu_app) || return 1
  cu=$(console_user)
  [ -n "$cu" ] || return 1
  app_running "$app" || { as_user "$cu" open -g -a "$app" >/dev/null 2>&1; sleep 6; }
  app_running "$app"
}

uu_restart() {   # 断开所有正在进行的远程连接
  local app
  app=$(uu_app) || return 1
  pkill -f "$app/Contents/MacOS/" >/dev/null 2>&1
  sleep 2
  uu_start
}

parse_uu_id() {   # 从 `assist id` 的输出里取设备 ID（JSON 或纯文本都试一下）
  local s v
  s=$(printf '%s' "$1" | tr -d '\r')
  v=$(printf '%s\n' "$s" | sed -n 's/.*"[A-Za-z_]*[Ii][Dd]"[[:space:]]*:[[:space:]]*"\{0,1\}\([A-Za-z0-9][A-Za-z0-9 _-]*[A-Za-z0-9]\)"\{0,1\}.*/\1/p' | head -1)
  [ -z "$v" ] && v=$(printf '%s\n' "$s" | grep -oE '[0-9]{3}[0-9 ]{3,}[0-9]' | head -1)
  [ -z "$v" ] && v=$(printf '%s\n' "$s" | grep -oE '[A-Za-z0-9]{6,}' | grep '[0-9]' | head -1)
  printf '%s' "$v" | tr -d ' '
}

sunlogin_plists() {
  local p
  for p in "$ROOT"/Library/LaunchDaemons/*.plist "$ROOT"/Library/LaunchAgents/*.plist; do
    case "$(basename "$p" | tr 'A-Z' 'a-z')" in *oray*|*sunlogin*) [ -f "$p" ] && echo "$p" ;; esac
  done
}

sunlogin_stop() {
  local p uid
  uid=$(id -u "$(console_user)" 2>/dev/null)
  sunlogin_plists | while read -r p; do
    case "$p" in
      */LaunchDaemons/*) launchctl bootout system "$p" >/dev/null 2>&1 ;;
      */LaunchAgents/*) [ -n "$uid" ] && launchctl bootout "gui/$uid" "$p" >/dev/null 2>&1 ;;
    esac
  done
  pkill -i -f 'sunlogin' >/dev/null 2>&1
  pkill -i -f 'oray' >/dev/null 2>&1
  return 0
}

sunlogin_start() {
  local p uid cu app
  cu=$(console_user)
  uid=$(id -u "$cu" 2>/dev/null)
  sunlogin_plists | while read -r p; do
    case "$p" in
      */LaunchDaemons/*) launchctl bootstrap system "$p" >/dev/null 2>&1 ;;
      */LaunchAgents/*) [ -n "$uid" ] && launchctl bootstrap "gui/$uid" "$p" >/dev/null 2>&1 ;;
    esac
  done
  app=$(sunlogin_app) && [ -n "$cu" ] && ! app_running "$app" && as_user "$cu" open -g -a "$app" >/dev/null 2>&1
  return 0
}

sunlogin_id() {   # 尽量读出向日葵识别码；读不到时后台手动填写
  local t
  t=$(state_get tenant)
  { find "$ROOT/Library/Application Support/Oray" "$ROOT/etc" ${t:+"$ROOT/Users/$t/Library/Application Support/Oray"} \
         -maxdepth 3 -type f \( -name '*.conf' -o -name '*.ini' -o -name '*.cfg' \) 2>/dev/null; } |
    while read -r f; do grep -h -o 'fastcode=[A-Za-z]*[0-9][0-9]*' "$f" 2>/dev/null; done |
    head -1 | sed 's/^fastcode=[A-Za-z]*//'
}

# ---------------------------------------------------------------- 账户与 SSH

ssh_group_ensure() {
  dseditgroup -o read com.apple.access_ssh >/dev/null 2>&1 || dseditgroup -o create -q com.apple.access_ssh >/dev/null 2>&1
  # 运维账户和除客户以外的管理员始终可以 SSH
  local u t
  t=$(state_get tenant)
  for u in $OPS_USER $(dscl . -read /Groups/admin GroupMembership 2>/dev/null | cut -d: -f2); do
    [ "$u" = root ] || [ "$u" = "$t" ] || [ "$u" = "$1" ] || dseditgroup -o edit -a "$u" -t user com.apple.access_ssh >/dev/null 2>&1
  done
}

ssh_allow() {   # ssh_allow <用户> on|off
  ssh_group_ensure "$1"
  if [ "$2" = on ]; then
    dseditgroup -o edit -a "$1" -t user com.apple.access_ssh >/dev/null 2>&1
  else
    dseditgroup -o edit -d "$1" -t user com.apple.access_ssh >/dev/null 2>&1
    pkill -u "$1" -f sshd >/dev/null 2>&1
  fi
  return 0
}

ssh_enable() {
  [ "$(ssh_state)" = on ] && return 0
  systemsetup -setremotelogin on >/dev/null 2>&1
  sleep 1
  [ "$(ssh_state)" = on ] && return 0
  launchctl enable system/com.openssh.sshd >/dev/null 2>&1
  launchctl bootstrap system /System/Library/LaunchDaemons/ssh.plist >/dev/null 2>&1
  sleep 1
  [ "$(ssh_state)" = on ]
}

password_ok() { dscl . -authonly "$1" "$2" >/dev/null 2>&1; }

set_password() {
  sysadminctl -resetPasswordFor "$1" -newPassword "$2" >/dev/null 2>&1
  password_ok "$1" "$2" && return 0
  dscl . -passwd "/Users/$1" "$2" >/dev/null 2>&1
  password_ok "$1" "$2"
}

write_kcpassword() {   # 自动登录用的 /etc/kcpassword：密码与固定密钥异或，补零到 12 的倍数
  local pw="$1" f="$ROOT/etc/kcpassword" i=0 n c k
  local xor=(125 137 82 35 210 188 221 234 163 185 31)
  n=$(( (${#pw} / 12 + 1) * 12 ))
  : > "$f.tmp" || return 1
  chmod 600 "$f.tmp"
  while [ $i -lt $n ]; do
    if [ $i -lt ${#pw} ]; then c=$(printf '%d' "'${pw:$i:1}"); else c=0; fi
    k=$(( c ^ ${xor[$((i % 11))]} ))
    printf "\\$(printf '%03o' "$k")" >> "$f.tmp"
    i=$((i + 1))
  done
  mv -f "$f.tmp" "$f"
  chown root:wheel "$f" >/dev/null 2>&1
  return 0
}

set_autologin() {   # set_autologin <用户> <密码>
  if [ -z "$ROOT" ]; then
    defaults delete /Library/Preferences/com.apple.loginwindow autoLoginUser >/dev/null 2>&1 || true
    rm -f /etc/kcpassword
    return 0
  fi
  sysadminctl -autologin set -userName "$1" -password "$2" >/dev/null 2>&1
  if [ "$(defaults read /Library/Preferences/com.apple.loginwindow autoLoginUser 2>/dev/null)" != "$1" ] || [ ! -f "$ROOT/etc/kcpassword" ]; then
    write_kcpassword "$2" && defaults write /Library/Preferences/com.apple.loginwindow autoLoginUser -string "$1"
  fi
  [ "$(defaults read /Library/Preferences/com.apple.loginwindow autoLoginUser 2>/dev/null)" = "$1" ]
}

ensure_tenant() {   # ensure_tenant <用户> <密码> <是否管理员 1|0>
  local t="$1" pw="$2" adm="$3"
  if id "$t" >/dev/null 2>&1; then
    set_password "$t" "$pw" || { DETAIL="$DETAIL\n无法修改账户 $t 的密码"; return 1; }
  else
    if [ "$adm" = 1 ]; then sysadminctl -addUser "$t" -fullName "$t" -password "$pw" -admin >/dev/null 2>&1
    else sysadminctl -addUser "$t" -fullName "$t" -password "$pw" >/dev/null 2>&1; fi
    id "$t" >/dev/null 2>&1 || { DETAIL="$DETAIL\n无法创建账户 $t（sysadminctl -addUser 失败）"; return 1; }
    createhomedir -c -u "$t" >/dev/null 2>&1
    password_ok "$t" "$pw" || set_password "$t" "$pw" || { DETAIL="$DETAIL\n账户 $t 的密码没有生效"; return 1; }
  fi
  if [ "$adm" = 1 ]; then dseditgroup -o edit -a "$t" -t user admin >/dev/null 2>&1
  else dseditgroup -o edit -d "$t" -t user admin >/dev/null 2>&1; fi
  state_put tenant "$t"
  return 0
}

# ---------------------------------------------------------------- 安装软件

install_from_dir() {   # 目录里有 .pkg 就用 installer 装，否则把 .app 复制到「应用程序」
  local dir="$1" p a name found=1
  for p in "$dir"/*.pkg "$dir"/*.mpkg "$dir"/*/*.pkg; do
    [ -e "$p" ] || continue
    installer -pkg "$p" -target / >>"$LOG" 2>&1 && found=0
    return $found
  done
  for a in "$dir"/*.app "$dir"/*/*.app; do
    [ -d "$a" ] || continue
    name=$(basename "$a")
    rm -rf "${APPS:?}/$name"
    ditto "$a" "$APPS/$name" && xattr -dr com.apple.quarantine "$APPS/$name" >/dev/null 2>&1
    found=0
  done
  return $found
}

install_signed_remote_pkg() {
  /usr/sbin/pkgutil --check-signature "$1" >>"$LOG" 2>&1 || return 1
  /usr/sbin/spctl --assess --type install "$1" >>"$LOG" 2>&1 || return 1
  /usr/sbin/installer -pkg "$1" -target / >>"$LOG" 2>&1
}

install_remote_from_disk() {
  local dir="$1" id="$2" pkg app name stage
  for pkg in "$dir"/*.pkg "$dir"/*/*.pkg; do
    [ -f "$pkg" ] && [ ! -L "$pkg" ] || continue
    install_signed_remote_pkg "$pkg"
    return $?
  done
  app=$(APPS="$dir" find_app "$id" '') || return 1
  [ ! -L "$app" ] || return 1
  /usr/bin/codesign --verify --deep --strict "$app" >>"$LOG" 2>&1 || return 1
  /usr/sbin/spctl --assess --type execute "$app" >>"$LOG" 2>&1 || return 1
  name=$(basename "$app")
  [ ! -e "$APPS/$name" ] && [ ! -L "$APPS/$name" ] || return 1
  stage=$(mktemp -d "$APPS/.macyun-remote.XXXXXX") || return 1
  if /usr/bin/ditto "$app" "$stage/$name" && mv -n "$stage/$name" "$APPS/$name" &&
     [ ! -e "$stage/$name" ]; then
    rmdir "$stage"
    return 0
  fi
  rm -rf "$stage"
  return 1
}

install_remote_download() {
  local id="$1" url="$2" sha="$3" f got mp rc=1
  [ "$(state_get paired-install)" = 1 ] || return 1
  case "$id" in uu|sunlogin) ;; *) return 1 ;; esac
  [[ "$url" == https://* && "$sha" =~ ^[0-9a-f]{64}$ ]] || return 1
  if find_app "$id" '' >/dev/null; then
    DETAIL="$DETAIL\n$id：已安装，保留当前版本"
    return 0
  fi
  f=$(mktemp "$STATE/remote-installer.XXXXXX") || return 1
  if /usr/bin/curl --disable -fsSL --proto =https --proto-redir =https --max-time 900 --retry 2 -o "$f" "$url" 2>>"$LOG"; then
    got=$(shasum -a 256 "$f" | awk '{print $1}')
    if [ "$got" = "$sha" ]; then
      case "$(head -c 4 "$f")" in
        xar!)
          if mv "$f" "$f.pkg"; then
            f="$f.pkg"
            install_signed_remote_pkg "$f" && rc=0
          fi
          ;;
        PK*) DETAIL="$DETAIL\n$id：请在后台使用已签名的 PKG 或 DMG 安装包" ;;
        *)
          if mp=$(mktemp -d "$STATE/remote-disk.XXXXXX"); then
            if /usr/bin/hdiutil attach -nobrowse -readonly -noautoopen -mountpoint "$mp" "$f" </dev/null >>"$LOG" 2>&1; then
              install_remote_from_disk "$mp" "$id" && rc=0
              /usr/bin/hdiutil detach "$mp" >/dev/null 2>&1
            fi
            rmdir "$mp" 2>/dev/null
          fi
          ;;
      esac
    else
      DETAIL="$DETAIL\n$id：安装包 SHA-256 校验失败"
    fi
  else
    DETAIL="$DETAIL\n$id：下载失败"
  fi
  rm -f "$f"
  if [ "$rc" = 0 ]; then
    DETAIL="$DETAIL\n$id：已安装"
  else
    DETAIL="$DETAIL\n$id：安装未完成，请检查 macOS 安装日志"
  fi
  return "$rc"
}

install_pkg() {   # install_pkg <名称> <下载地址> <sha256 或 ->
  if [ -z "$ROOT" ]; then
    install_remote_download "$@"
    return $?
  fi
  local id="$1" url="$2" sha="$3" f got mp tmpd kind rc
  if [ "$(state_get "pkg_$id")" = "$url|$sha" ] && [ "$sha" != "-" ]; then DETAIL="$DETAIL\n$id：已是最新，跳过"; return 0; fi
  f="$STATE/download.$id"
  rm -f "$f"
  # Everything here is installed as root: only with a checksum, and an https link may not be redirected to plain http.
  case "$sha" in [0-9a-f][0-9a-f][0-9a-f][0-9a-f]*) ;; *) DETAIL="$DETAIL\n$id：没有校验值，拒绝安装"; return 1 ;; esac
  local proto=()
  case "$url" in https://*) proto=(--proto =https --proto-redir =https) ;; esac
  if ! curl -fsSL "${proto[@]}" --max-time 1800 --retry 3 -o "$f" "$url" 2>>"$LOG"; then DETAIL="$DETAIL\n$id：下载失败 $url"; return 1; fi
  got=$(shasum -a 256 "$f" | awk '{print $1}')
  [ "$got" = "$sha" ] || { DETAIL="$DETAIL\n$id：校验失败"; rm -f "$f"; return 1; }
  case "$url" in
    *.pkg|*.mpkg) kind=pkg ;;
    *.zip) kind=zip ;;
    *.dmg) kind=dmg ;;
    *) case "$(head -c 4 "$f")" in xar!) kind=pkg ;; PK*) kind=zip ;; *) kind=dmg ;; esac ;;
  esac
  rc=1
  case "$kind" in
    pkg) installer -pkg "$f" -target / >>"$LOG" 2>&1 && rc=0 ;;
    zip) tmpd=$(mktemp -d "$STATE/unzip.XXXXXX") && ditto -x -k "$f" "$tmpd" && install_from_dir "$tmpd" && rc=0
         rm -rf "$tmpd" ;;
    dmg) mp=$(mktemp -d "$STATE/mnt.XXXXXX")
         if yes | hdiutil attach -nobrowse -readonly -noautoopen -mountpoint "$mp" "$f" >>"$LOG" 2>&1; then
           install_from_dir "$mp" && rc=0
           hdiutil detach "$mp" -force >/dev/null 2>&1
         fi
         rmdir "$mp" 2>/dev/null ;;
  esac
  rm -f "$f"
  if [ $rc = 0 ]; then state_put "pkg_$id" "$url|$sha"; DETAIL="$DETAIL\n$id：已安装"; else DETAIL="$DETAIL\n$id：安装失败（$kind）"; fi
  return $rc
}

power_baseline() {   # 不睡眠、断电恢复后自动开机（2024 年后的机型支持「通电即开机」）
  pmset -a sleep 0 disksleep 0 displaysleep 0 womp 1 autorestart 1 powernap 0 >/dev/null 2>&1
  pmset autorestartatconnect 1 >/dev/null 2>&1 || pmset -a autorestartatconnect 1 >/dev/null 2>&1
  return 0
}

# ---------------------------------------------------------------- 任务

arg() { printf '%s\n' "$JOB_ARGS" | sed -n "s/^$1=//p" | head -1; }
args_all() { printf '%s\n' "$JOB_ARGS" | sed -n "s/^$1=//p"; }

# post_result <ok 1|0> <说明> [更多 curl 参数...]；stage=partial 表示任务还在进行
post_result() {
  local ok="$1" msg="$2" code n=0
  shift 2
  while [ $n -lt 6 ]; do
    code=$(api result "$STATE/result.out" --data-urlencode "job=$JOB_ID" --data-urlencode "ok=$ok" --data-urlencode "msg=$msg" "$@")
    case "$code" in
      200) log "任务 #$JOB_ID $JOB_KIND：$( [ "$ok" = 1 ] && echo 完成 || echo 失败 ) $msg"; return 0 ;;
      401|409) log "任务 #$JOB_ID 的结果被服务器拒绝（$code）"; return 1 ;;
    esac
    n=$((n + 1))
    sleep 5
  done
  log "任务 #$JOB_ID 的结果发送失败"
  return 1
}

DETAIL=""
detail_args() { printf '%b' "$DETAIL" | sed '/^$/d' > "$STATE/detail.txt"; echo "detail@$STATE/detail.txt"; }

# 配置远程软件：确保客户账户在屏幕上登录、UU 远程在运行，设置新连接密码并读出设备 ID。
# 返回 0 完成，2 还不能做（原因在 WAIT），1 失败。成功时把要回报的字段写进 REPORT 数组。
WAIT=""
REPORT=()
configure_remote() {
  local t cu app id code f
  t=$(state_get tenant)
  [ -n "$t" ] || t=$(arg tenant)
  cu=$(console_user)
  REPORT=()
  if [ "$cu" != "$t" ]; then
    WAIT="等待客户账户 $t 自动登录（现在屏幕上是：${cu:-登录界面}）"
    return 2
  fi
  app=$(uu_app)
  if [ -z "$app" ]; then
    DETAIL="$DETAIL\n没有安装 UU 远程，跳过"
  else
    uu_start || { WAIT="UU 远程启动不了，请在屏幕上打开它看看"; return 2; }
    uu assist id
    local rc=$?
    if [ $rc != 0 ] || [ -z "$(parse_uu_id "$UU_OUT")" ]; then
      WAIT="等待在屏幕上给 UU 远程授权（录屏与系统录音、辅助功能）：$(printf '%s' "$UU_OUT" | head -c 200)"
      return 2
    fi
    id=$(parse_uu_id "$UU_OUT")
    code=$(new_uu_code)
    uu assist set-code "$code" || { DETAIL="$DETAIL\nUU 设置连接密码失败"; return 1; }
    uu assist allow on || { DETAIL="$DETAIL\nUU 开启远程协助失败"; return 1; }
    f=$(secret_file "$code") || return 1
    REPORT=(--data-urlencode "uu_id=$id" --data-urlencode "uu_code@$f")
    DETAIL="$DETAIL\nUU 远程设备 ID：$id，已设置新的连接密码"
  fi
  sunlogin_start
  id=$(sunlogin_id)
  if [ -n "$id" ]; then REPORT+=(--data-urlencode "sunlogin_id=$id"); DETAIL="$DETAIL\n向日葵识别码：$id"
  elif [ -n "$(sunlogin_app)" ]; then DETAIL="$DETAIL\n向日葵已启动，识别码和验证码请在后台手动填写"; fi
  state_put access open
  rm -f "$STATE/uu_killed"
  REPORT+=(--data-urlencode "access=open")
  return 0
}

# 设置过程跨越重启：把未完成的任务记下来，开机后接着做
resume_save() { printf 'job=%s\nkind=%s\ndeadline=%s\n' "$JOB_ID" "$JOB_KIND" "$1" > "$STATE/resume"; }

resume_step() {
  [ -f "$STATE/resume" ] || return 0
  JOB_ID=$(sed -n 's/^job=//p' "$STATE/resume"); JOB_KIND=$(sed -n 's/^kind=//p' "$STATE/resume")
  local deadline last
  deadline=$(sed -n 's/^deadline=//p' "$STATE/resume")
  JOB_ARGS="$(cat "$STATE/resume.args" 2>/dev/null)"
  DETAIL=""
  configure_remote
  case $? in
    0) rm -f "$STATE/resume" "$STATE/resume.args"; state_put resume_msg ""
       last="远程已重新配置"
       [ "$JOB_KIND" = setup ] && last="初始化完成，远程已开放"
       [ "$JOB_KIND" = reset ] && last="重置完成，远程已开放"
       post_result 1 "$last" "${REPORT[@]}" --data-urlencode "$(detail_args)"
       rm -f "$STATE"/s.* ;;
    1) rm -f "$STATE/resume" "$STATE/resume.args"; state_put resume_msg ""
       post_result 0 "配置远程失败" --data-urlencode "$(detail_args)" ;;
    2) state_put resume_msg "$WAIT"
       if [ "$(date +%s)" -gt "${deadline:-0}" ]; then
         rm -f "$STATE/resume" "$STATE/resume.args"; state_put resume_msg ""
         post_result 0 "超时：$WAIT"
       else
         last=$(state_get resume_ping)
         if [ $(( $(date +%s) - ${last:-0} )) -ge 300 ]; then   # 每 5 分钟告诉服务器还在等，避免任务超时
           state_put resume_ping "$(date +%s)"
           post_result 1 "$WAIT" --data-urlencode "stage=partial"
         fi
       fi ;;
  esac
  JOB_ID="" JOB_KIND="" JOB_ARGS=""
  return 0
}

wait_for_remote() {   # 现在就试几次；还不行就留到之后的循环里继续（不阻塞心跳）
  local i=0 rc
  while [ $i -lt 3 ]; do
    configure_remote
    rc=$?
    [ $rc != 2 ] && return $rc
    i=$((i + 1))
    [ "$ONCE" = 1 ] && break
    sleep 10
  done
  resume_save $(( $(date +%s) + ${1:-4800} ))
  printf '%s\n' "$JOB_ARGS" > "$STATE/resume.args"
  state_put resume_msg "$WAIT"
  state_put resume_ping "$(date +%s)"
  post_result 1 "$WAIT" --data-urlencode "stage=partial" --data-urlencode "$(detail_args)"
  return 2
}

job_setup() {
  local t adm pw line id url sha f fails=0 paired
  t=$(arg tenant); adm=$(arg tenant_admin)
  [ -n "$t" ] || t=mac
  paired=$(state_get paired-install)
  if [ "$paired" = 1 ] && id "$t" >/dev/null 2>&1 && [ "$(state_get tenant)" != "$t" ]; then
    post_result 0 "本机已有账户 $t。请在后台选择未占用的客户账户名，再重新初始化。"
    return
  fi
  DETAIL="${DETAIL:+$DETAIL\n}客户账户：$t（$( [ "$adm" = 1 ] && echo 管理员 || echo 标准用户 )）"
  power_baseline
  args_all pkg > "$STATE/pkgs.txt"
  while read -r line; do
    [ -n "$line" ] || continue
    id=${line%%|*}; line=${line#*|}; sha=${line##*|}; url=${line%|*}
    install_pkg "$id" "$url" "$sha" || fails=$((fails + 1))
  done < "$STATE/pkgs.txt"
  forget_apps
  if [ "$paired" = 1 ] && [ "$fails" -gt 0 ]; then
    post_result 0 "$fails 个远程工具未安装成功，请确认安装包和校验值后重试。" --data-urlencode "$(detail_args)"
    return
  fi
  pw=$(new_password)
  if ! ensure_tenant "$t" "$pw" "$adm"; then post_result 0 "创建客户账户失败" --data-urlencode "$(detail_args)"; return; fi
  ssh_enable || DETAIL="$DETAIL\nSSH（远程登录）没能自动打开：请在「系统设置 → 通用 → 共享」里打开「远程登录」"
  ssh_allow "$t" on
  if [ "$paired" != 1 ]; then
    set_autologin "$t" "$pw" || DETAIL="$DETAIL\n自动登录没有设置成功（FileVault 开着时无法自动登录）"
  fi
  state_put access open
  f=$(secret_file "$pw")
  post_result 1 "已创建客户账户 $t$( [ $fails -gt 0 ] && echo "，$fails 个软件没装上" )" --data-urlencode "stage=partial" \
    --data-urlencode "tenant_user=$t" --data-urlencode "tenant_password@$f" --data-urlencode "$(detail_args)"
  rm -f "$f"
  pw=""
  if [ "$(console_user)" = "$t" ]; then
    wait_for_remote 4800
    case $? in
      0) post_result 1 "初始化完成，远程已开放" "${REPORT[@]}" --data-urlencode "$(detail_args)" ;;
      1) post_result 0 "配置远程失败" --data-urlencode "$(detail_args)" ;;
    esac
  else
    resume_save $(( $(date +%s) + 4800 ))
    printf '%s\n' "$JOB_ARGS" > "$STATE/resume.args"
    if [ "$paired" = 1 ]; then
      state_put resume_msg "请在这台 Mac 上登录客户账户 $t，并为远程工具授权。"
      state_put resume_ping "$(date +%s)"
      post_result 1 "请在这台 Mac 上登录客户账户 $t，并为远程工具授权。" --data-urlencode "stage=partial"
      pair_status "MacYun 已完成登记（设备 #$MACHINE_ID）。" "请登录客户账户 $t，并在系统设置为远程工具授权。"
      return
    fi
    state_put resume_msg "重启后自动登录客户账户 $t"
    post_result 1 "正在重启，重启后自动登录客户账户 $t" --data-urlencode "stage=partial"
    reboot_soon
  fi
}

job_remote() {
  DETAIL=""
  wait_for_remote 3000
  case $? in
    0) post_result 1 "远程已重新配置" "${REPORT[@]}" --data-urlencode "$(detail_args)" ;;
    1) post_result 0 "配置远程失败" --data-urlencode "$(detail_args)" ;;
  esac
}

job_rotate() {
  local t pw f
  DETAIL=""
  t=$(state_get tenant); [ -n "$t" ] || t=$(arg tenant)
  configure_remote
  case $? in
    1) post_result 0 "更换 UU 连接密码失败" --data-urlencode "$(detail_args)"; return ;;
    2) post_result 0 "现在不能更换：$WAIT"; return ;;
  esac
  pw=$(new_password)
  if id "$t" >/dev/null 2>&1 && set_password "$t" "$pw"; then
    set_autologin "$t" "$pw" >/dev/null 2>&1
    f=$(secret_file "$pw")
    REPORT+=(--data-urlencode "tenant_user=$t" --data-urlencode "tenant_password@$f")
    DETAIL="$DETAIL\n客户账户 $t 的密码已更换（钥匙串需要客户下次登录时更新）"
  else
    DETAIL="$DETAIL\n客户账户密码没有更换"
  fi
  post_result 1 "已更换连接密码" "${REPORT[@]}" --data-urlencode "$(detail_args)"
  rm -f "$STATE"/s.*
}

job_lock() {
  local t
  DETAIL=""
  t=$(state_get tenant); [ -n "$t" ] || t=$(arg tenant)
  if uu assist allow off && uu assist set-code "$(new_uu_code)"; then
    uu_restart >/dev/null 2>&1
    DETAIL="UU 远程：已关闭远程协助并换成随机连接密码，现有连接已断开"
  elif [ -n "$(uu_app)" ]; then
    pkill -f "$(uu_app)/Contents/MacOS/" >/dev/null 2>&1
    state_put uu_killed 1
    DETAIL="UU 远程：命令行不可用（$UU_OUT），已直接退出 UU 远程并在锁定期间保持关闭"
  fi
  sunlogin_stop
  DETAIL="$DETAIL\n向日葵：已停止"
  [ -n "$t" ] && ssh_allow "$t" off && DETAIL="$DETAIL\nSSH：已禁止账户 $t 登录并断开现有会话"
  # A new password for the customer account, so nothing else that logs in with it (屏幕共享, file sharing, a remote tool
  # the customer added) still works. It is reported (stored encrypted) so the renewal can show the right one.
  local pw f REPORT_PW=()
  if [ -n "$t" ] && id "$t" >/dev/null 2>&1; then
    pw=$(new_password)
    if set_password "$t" "$pw"; then
      set_autologin "$t" "$pw" >/dev/null 2>&1
      f=$(secret_file "$pw")
      REPORT_PW=(--data-urlencode "tenant_user=$t" --data-urlencode "tenant_password@$f")
      DETAIL="$DETAIL\n客户账户 $t：已更换密码"
    fi
    pw=""
  fi
  state_put access locked
  post_result 1 "已锁定远程" --data-urlencode "access=locked" "${REPORT_PW[@]}" --data-urlencode "$(detail_args)"
  rm -f "$STATE"/s.*
}

job_unlock() {
  local t
  DETAIL=""
  t=$(state_get tenant); [ -n "$t" ] || t=$(arg tenant)
  [ -n "$t" ] && ssh_allow "$t" on
  rm -f "$STATE/uu_killed"
  configure_remote
  case $? in
    0) post_result 1 "已解锁，连接密码已更换" "${REPORT[@]}" --data-urlencode "$(detail_args)" ;;
    1) post_result 0 "解锁时配置远程失败" --data-urlencode "$(detail_args)" ;;
    2) post_result 0 "现在不能解锁：$WAIT" ;;
  esac
  rm -f "$STATE"/s.*
}

reboot_soon() { [ -n "$MACYUN_TEST" ] && return 0; ( sleep 5; shutdown -r now ) >/dev/null 2>&1 & }

# 重置客户环境（客户在网站上点「重置系统」，或后台点「重置客户环境」）：注销并删除客户账户和它的个人文件夹，
# 然后和初始化一样建一个全新的账户、换新密码、重启后自动登录并重新配置远程。系统本身和已装的软件保留。
job_reset() {
  local t uid
  t=$(state_get tenant); [ -n "$t" ] || t=$(arg tenant)
  [ -n "$t" ] || t=mac
  # 只处理普通的账户名；绝不碰运维账户和系统账户
  if ! printf '%s' "$t" | grep -Eq '^[a-z_][a-z0-9_]{0,30}$' || [ "$t" = "$OPS_USER" ]; then
    post_result 0 "拒绝重置：客户账户名 $t 不安全"; return
  fi
  case "$t" in root|daemon|nobody|admin|wheel|guest|macyun|_*) post_result 0 "拒绝重置：$t 是系统账户"; return ;; esac
  DETAIL="重置客户账户：$t"
  if id "$t" >/dev/null 2>&1; then
    uid=$(id -u "$t")
    if [ "${uid:-0}" -lt 501 ]; then post_result 0 "拒绝重置：$t 不是普通用户（UID $uid）"; return; fi
    ssh_allow "$t" off
    launchctl bootout "user/$uid" >/dev/null 2>&1
    launchctl bootout "gui/$uid" >/dev/null 2>&1
    pkill -9 -u "$uid" >/dev/null 2>&1
    sleep 3
    sysadminctl -deleteUser "$t" >/dev/null 2>&1 || dscl . -delete "/Users/$t" >/dev/null 2>&1
    if id "$t" >/dev/null 2>&1; then post_result 0 "删除客户账户 $t 失败" --data-urlencode "$(detail_args)"; return; fi
    [ -d "$ROOT/Users/$t" ] && rm -rf "${ROOT:?}/Users/${t:?}"
    DETAIL="$DETAIL\n已删除旧账户和它的个人文件夹"
  fi
  rm -f "$STATE/tenant"
  job_setup
}

job_update() {
  if [ -z "$ROOT" ]; then post_result 0 "请通过设备管理安装独立签名的版本"; return; fi
  local sha tmp got
  sha=$(arg sha256)
  tmp="$HOME_DIR/agent.sh.new"
  if ! curl -fsS --max-time 120 -o "$tmp" "$SERVER/api/agent/agent.sh" 2>>"$LOG"; then post_result 0 "下载新版本失败"; return; fi
  got=$(shasum -a 256 "$tmp" | awk '{print $1}')
  if [ -n "$sha" ] && [ "$got" != "$sha" ]; then rm -f "$tmp"; post_result 0 "新版本校验失败"; return; fi
  chmod 755 "$tmp" && mv -f "$tmp" "$HOME_DIR/agent.sh"
  post_result 1 "已更新，代理正在重启"
  touch "$STATE/restart"
}

probe_text() {
  local app cli cu t
  t=$(state_get tenant)
  cu=$(console_user)
  echo "== 代理 =="
  echo "版本 $AGENT_VERSION · 服务器 $SERVER · 机器 #$MACHINE_ID · 运维账户 ${OPS_USER:-未知} · 客户账户 ${t:-未创建} · 远程 $(state_get access)"
  echo; echo "== 系统 =="
  sw_vers 2>&1; uname -a
  hw_text | sed -n '/Model Name/,/Activation Lock/p'
  echo "FileVault：$(fdesetup status 2>&1)"
  echo "SIP：$(csrutil status 2>&1)"
  echo "MDM：$(profiles status -type enrollment 2>&1 | tr '\n' ' ')"
  echo; echo "== 电源 =="
  pmset -g cap 2>&1 | tr '\n' ' '; echo
  pmset -g custom 2>&1 | grep -E 'sleep|autorestart|womp|powernap' | tr -s ' ' | tr '\n' ';'; echo
  pmset -g sched 2>&1
  echo; echo "== 账户 =="
  echo "屏幕登录：${cu:-（登录界面）}"
  echo "自动登录：$(defaults read /Library/Preferences/com.apple.loginwindow autoLoginUser 2>&1)"
  [ -n "$t" ] && id "$t" 2>&1
  echo "管理员：$(dscl . -read /Groups/admin GroupMembership 2>&1)"
  echo; echo "== SSH =="
  echo "监听：$(ssh_state)  $(systemsetup -getremotelogin 2>&1)"
  echo "允许 SSH 的账户：$(dscl . -read /Groups/com.apple.access_ssh GroupMembership 2>&1)"
  echo; echo "== UU 远程 =="
  app=$(uu_app); echo "App：${app:-找不到}  状态：$(tool_state "$app")"
  [ -n "$app" ] && echo "Bundle ID：$(PlistBuddy -c 'Print :CFBundleIdentifier' "$app/Contents/Info.plist" 2>&1)  版本：$(PlistBuddy -c 'Print :CFBundleShortVersionString' "$app/Contents/Info.plist" 2>&1)"
  [ -n "$app" ] && echo "App 里的可执行文件：" && find "$app/Contents" -maxdepth 3 -type f -perm -u+x 2>/dev/null | head -20
  cli=$(uu_cli); echo "uuyc-cli：${cli:-找不到}"
  if [ -n "$cli" ]; then
    echo "--- uuyc-cli version"; with_timeout 15 "$cli" version 2>&1 | head -c 1000; echo
    if [ -n "$cu" ]; then
      echo "--- uuyc-cli assist id（以 $cu 身份）"; uu assist id; echo "退出码 $?"; printf '%s\n' "$UU_OUT" | head -c 2000; echo
      echo "--- uuyc-cli help assist"; uu help assist; printf '%s\n' "$UU_OUT" | head -c 3000; echo
    fi
  fi
  echo; echo "== 向日葵 =="
  app=$(sunlogin_app); echo "App：${app:-找不到}  状态：$(tool_state "$app")"
  echo "启动项："; sunlogin_plists
  echo "配置文件："
  find "$ROOT/Library/Application Support" "$ROOT/Library/Preferences" ${t:+"$ROOT/Users/$t/Library/Application Support"} \
       -maxdepth 3 \( -iname '*oray*' -o -iname '*sunlogin*' \) -not -path '*Macyun*' 2>/dev/null | head -30
  echo "识别码（自动读取）：$(sunlogin_id)"
  echo; echo "== 应用程序 =="
  ls "$APPS" 2>&1 | head -80
  echo; echo "== 网络 =="
  local i; i=$(net_iface); echo "默认网卡 $i · 局域网 IP $(ipconfig getifaddr "$i" 2>/dev/null)"
  echo; echo "== 代理日志（最后 40 行）=="
  tail -40 "$LOG" 2>/dev/null
}

job_probe() {
  probe_text 2>&1 | head -c 55000 > "$STATE/probe.txt"
  post_result 1 "诊断完成" --data-urlencode "probe@$STATE/probe.txt"
}

run_job() {
  log "开始任务 #$JOB_ID：$JOB_KIND"
  DETAIL=""
  local k   # 后台「代理设置」里指定的软件路径，心跳时也要用
  for k in uu_app uu_cli sunlogin_app; do
    if [ "$(state_get "given_$k")" != "$(arg $k)" ]; then state_put "given_$k" "$(arg $k)"; forget_apps; fi
  done
  case "$JOB_KIND" in
    setup) job_setup ;;
    remote) job_remote ;;
    rotate) job_rotate ;;
    lock) job_lock ;;
    unlock) job_unlock ;;
    reboot) post_result 1 "正在重启"; reboot_soon ;;
    shutdown) post_result 1 "正在关机"; [ -n "$MACYUN_TEST" ] || ( sleep 5; shutdown -h now ) >/dev/null 2>&1 & ;;
    refresh) rm -f "$STATE/hw_at"; forget_apps; post_result 1 "下一次心跳会上报完整信息" ;;
    probe) job_probe ;;
    update) job_update ;;
    reset) job_reset ;;
    *) post_result 0 "这个版本的代理不认识任务「$JOB_KIND」，请先更新代理" ;;
  esac
  rm -f "$STATE"/s.* 2>/dev/null
}

# 锁定期间保持锁定（例如客户自己又打开了向日葵，或者机器重启了）
enforce_lock() {
  [ "$(state_get access)" = locked ] || return 0
  local app
  app=$(sunlogin_app) && app_running "$app" && sunlogin_stop
  if [ -n "$(state_get uu_killed)" ]; then
    app=$(uu_app) && app_running "$app" && pkill -f "$app/Contents/MacOS/" >/dev/null 2>&1
  fi
  return 0
}

# ---------------------------------------------------------------- 心跳

heartbeat() {
  local f=() dsk net iface hw_at now code uuapp slapp tag a b c busy=""
  now=$(date +%s)
  [ -f "$STATE/busy" ] && kill -0 "$(cat "$STATE/busy")" 2>/dev/null && busy=$(cat "$STATE/busy")
  iface=$(net_iface)
  dsk=$(m_disk)
  net=$(m_net "$iface")
  uuapp=$(uu_app)
  slapp=$(sunlogin_app)
  [ -n "$SELF_SHA" ] || SELF_SHA=$(shasum -a 256 "$HOME_DIR/agent.sh" 2>/dev/null | awk '{print $1}')
  f+=(--data-urlencode "v=$AGENT_VERSION" --data-urlencode "sha=$SELF_SHA" --data-urlencode "busy=$busy")
  f+=(--data-urlencode "cpu=$(m_cpu)" --data-urlencode "gpu=$(m_gpu)" --data-urlencode "mem_used=$(m_mem_used)" --data-urlencode "mem_total=$(mem_bytes)")
  f+=(--data-urlencode "disk_total=${dsk%% *}" --data-urlencode "disk_used=${dsk##* }" --data-urlencode "rx=${net%% *}" --data-urlencode "tx=${net##* }")
  f+=(--data-urlencode "uptime=$(m_uptime)" --data-urlencode "load=$(sysctl -n vm.loadavg 2>/dev/null | tr -d '{}' | awk '{print $1, $2, $3}')")
  f+=(--data-urlencode "lan_ip=$(ipconfig getifaddr "$iface" 2>/dev/null)" --data-urlencode "hostname=$(computer_name)")
  f+=(--data-urlencode "os=$(os_version)" --data-urlencode "console=$(console_user)")
  f+=(--data-urlencode "uu=$(tool_state "$uuapp")" --data-urlencode "uu_cli=$( [ -n "$uuapp" ] && uu_cli)")
  f+=(--data-urlencode "sunlogin=$(tool_state "$slapp")" --data-urlencode "ssh=$(ssh_state)")
  f+=(--data-urlencode "tenant=$(state_get tenant)" --data-urlencode "access=$(state_get access)" --data-urlencode "resume=$(state_get resume_msg)")
  hw_at=$(state_get hw_at)
  if [ $(( now - ${hw_at:-0} )) -ge 600 ]; then   # 硬件信息（含激活锁状态）每 10 分钟上报一次
    hw_text > "$STATE/hw.txt"
    f+=(--data-urlencode "hw@$STATE/hw.txt" --data-urlencode "gpu_cores=$(gpu_cores)" --data-urlencode "disk_bytes=$(disk_bytes)" --data-urlencode "mem_bytes=$(mem_bytes)")
    state_put hw_at "$now"
  fi
  code=$(api heartbeat "$STATE/heartbeat.out" "${f[@]}")
  case "$code" in
    200) ;;
    401) log "服务器拒绝了这台 Mac 的密钥（可能已在后台解除绑定）。请重新运行安装命令。"; return 41 ;;
    *) log "心跳失败（HTTP $code）"; return 1 ;;
  esac
  JOB_ID="" JOB_KIND="" JOB_ARGS=""
  while read -r tag a b c; do
    case "$tag" in
      interval) [ "$a" -ge 10 ] 2>/dev/null && INTERVAL=$a ;;
      job) JOB_ID=$a; JOB_KIND=$b; JOB_ARGS=$(b64dec "$c") ;;
    esac
  done < "$STATE/heartbeat.out"
  return 0
}

cycle() {
  local rc
  if [ ! -f "$STATE/busy" ] || ! kill -0 "$(cat "$STATE/busy")" 2>/dev/null; then
    rm -f "$STATE/busy"
    resume_step
  fi
  enforce_lock
  heartbeat
  rc=$?
  [ $rc = 41 ] && return 41
  [ $rc != 0 ] && return 1
  [ -n "$JOB_ID" ] || return 0
  if [ "$ONCE" = 1 ]; then
    run_job
  else
    ( run_job ) &
    echo $! > "$STATE/busy"
  fi
  return 0
}

# ---------------------------------------------------------------- 命令

pair_status() {
  local stage
  mkdir -p "$(dirname "$PAIR_STATUS")" || return 1
  stage=$(mktemp "$(dirname "$PAIR_STATUS")/.macyun-status.XXXXXX") || return 1
  if printf '%s\n' "$@" > "$stage" && chmod 644 "$stage" && mv -f "$stage" "$PAIR_STATUS"; then
    return 0
  fi
  rm -f "$stage"
  return 1
}

pair_handoff() {
  local server="$1" out="$2" id token stage
  [ "$(head -1 "$out")" = ok ] || return 1
  id=$(sed -n 's/^machine //p' "$out")
  token=$(sed -n 's/^token //p' "$out")
  [[ "$id" =~ ^[1-9][0-9]*$ && "$token" =~ ^ma_[A-Za-z0-9_-]{43}$ ]] || return 1
  stage=$(mktemp "$HOME_DIR/.agent-conf.XXXXXX") || return 1
  if ! printf 'SERVER=%s\nTOKEN=%s\nMACHINE_ID=%s\nOPS_USER=\n' "$server" "$token" "$id" > "$stage" ||
     ! state_put paired-install 1 || ! mv -f "$stage" "$CONF"; then
    rm -f "$stage"
    return 1
  fi
  rm -f "$STATE/pairing-request" "$STATE/pairing-terminal" "$STATE/hw_at"
  pair_status "MacYun 已完成登记（设备 #$id）。"
  return 0
}

cmd_pair_run() {
  [ ! -s "$CONF" ] || { cmd_run; return; }
  local server="$1" pairing_token code terminal req stage header out status serial
  if [ -z "$ROOT" ] && [ "$server" != 'https://macyun.top' ]; then
    pair_status '安装包的 MacYun 服务器地址无效。'
    return 0
  fi
  mkdir -p "$STATE" && chmod 700 "$HOME_DIR" "$STATE" || return 1
  terminal=$(state_get pairing-terminal)
  [ -z "$terminal" ] || { pair_status "$terminal"; return 0; }
  if [ -z "$ROOT" ]; then
    while ! fdesetup status 2>/dev/null | grep -q 'FileVault is On'; do
      pair_status '请打开 FileVault 并等待此 Mac 开始登记。'
      sleep 30
    done
  fi

  serial=$(serial_number)
  if ! [[ "$serial" =~ ^[A-Za-z0-9]{6,32}$ ]]; then
    pair_status '无法读取此 Mac 的序列号。重启后代理会再次尝试。'
    return 0
  fi
  req="$STATE/pairing-request"
  if [ ! -s "$req" ]; then
    pairing_token="mp_$(head -c 32 /dev/urandom | base64 | tr '+/' '-_' | tr -d '=\r\n')"
    code=$(od -An -N4 -tx1 /dev/urandom | tr -d '[:space:]' | tr '[:lower:]' '[:upper:]')
    [[ "$pairing_token" =~ ^mp_[A-Za-z0-9_-]{43}$ && "$code" =~ ^[0-9A-F]{8}$ ]] || return 1
    stage=$(mktemp "$STATE/pairing-request.XXXXXX") || return 1
    if ! printf '%s\n%s\n' "$pairing_token" "$code" > "$stage" || ! mv -f "$stage" "$req"; then
      rm -f "$stage"
      return 1
    fi
  fi
  pairing_token=$(sed -n '1p' "$req")
  code=$(sed -n '2p' "$req")
  [[ "$pairing_token" =~ ^mp_[A-Za-z0-9_-]{43}$ && "$code" =~ ^[0-9A-F]{8}$ ]] || return 1
  header="$STATE/pairing.hdr"
  out="$STATE/pairing.out"
  hw_text > "$STATE/pairing-hw.txt"
  local fields=(
    --data-urlencode "code=$code" --data-urlencode "v=$AGENT_VERSION" --data-urlencode "serial=$serial"
    --data-urlencode "hw@$STATE/pairing-hw.txt" --data-urlencode "gpu_cores=$(gpu_cores)"
    --data-urlencode "disk_bytes=$(disk_bytes)" --data-urlencode "mem_bytes=$(mem_bytes)"
    --data-urlencode "hostname=$(computer_name)" --data-urlencode "os=$(os_version)"
    --data-urlencode "setup_done=$(stat -f %m "$ROOT/var/db/.AppleSetupDone" 2>/dev/null)"
  )
  pair_status '正在连接 MacYun。' "核对码：$code"
  while :; do
    printf 'Authorization: Bearer %s\n' "$pairing_token" > "$header" || return 1
    status=$(curl --disable -sS --max-time 25 -o "$out" -w '%{http_code}' -H @"$header" \
      -A "macyun-agent/$AGENT_VERSION" "${fields[@]}" "$server/api/agent/pair" 2>>"$LOG")
    rm -f "$header"
    case "$status" in
      200)
        if pair_handoff "$server" "$out"; then
          rm -f "$out" "$STATE/pairing-hw.txt"
          cmd_run
          return
        fi
        pair_status '无法保存登记结果，代理将重试。' "核对码：$code"
        ;;
      202) pair_status '已提交登记请求，请在 MacYun 管理后台核对并批准。' "核对码：$code" ;;
      400) terminal='MacYun 无法识别此 Mac 的登记信息。' ;;
      409) terminal='此序列号已登记，请到 MacYun 后台核对机器记录。' ;;
      410)
        if [ "$(head -1 "$out")" = 'error rejected' ]; then
          terminal='登记请求已拒绝。确认授权后可重新安装，提交新的请求。'
        else
          terminal='登记请求已过期。可重新安装，提交新的请求。'
        fi ;;
      *) pair_status '暂时无法连接登记服务，代理将重试。' "核对码：$code" ;;
    esac
    rm -f "$out"
    if [ -n "$terminal" ]; then
      state_put pairing-terminal "$terminal"
      rm -f "$req" "$STATE/pairing-hw.txt"
      pair_status "$terminal"
      return 0
    fi
    sleep 30
  done
}

cmd_register() {
  local server="$1" key="$2" ops="$3" out code kf ok id token label
  mkdir -p "$STATE" && chmod 700 "$HOME_DIR" "$STATE"
  out="$STATE/register.out"
  kf=$(secret_file "$key")
  hw_text > "$STATE/hw.txt"
  code=$(curl -sS --max-time 60 -o "$out" -w '%{http_code}' -A "macyun-agent/$AGENT_VERSION" \
    --data-urlencode "key@$kf" --data-urlencode "v=$AGENT_VERSION" --data-urlencode "serial=$(serial_number)" \
    --data-urlencode "hw@$STATE/hw.txt" --data-urlencode "gpu_cores=$(gpu_cores)" --data-urlencode "disk_bytes=$(disk_bytes)" \
    --data-urlencode "mem_bytes=$(mem_bytes)" --data-urlencode "hostname=$(computer_name)" --data-urlencode "os=$(os_version)" \
    --data-urlencode "setup_done=$(stat -f %m "$ROOT/var/db/.AppleSetupDone" 2>/dev/null)" \
    "$server/api/agent/register")
  rm -f "$kf"
  ok=$(head -1 "$out" 2>/dev/null)
  if [ "$code" != 200 ] || [ "$ok" != ok ]; then
    case "$ok" in
      "error bad_key") echo "登记密钥不对或已更换，请从后台重新复制安装命令" >&2 ;;
      "error too_many") echo "尝试太频繁，请一小时后再试" >&2 ;;
      "error bad_serial") echo "读不到这台 Mac 的序列号" >&2 ;;
      "error already_registered") echo "这台 Mac 已经登记过。要重新安装，请先在后台这台机器的页面点「解除代理绑定」，再运行安装命令" >&2 ;;
      *) echo "服务器返回 HTTP $code：$ok" >&2 ;;
    esac
    return 1
  fi
  id=$(sed -n 's/^machine //p' "$out"); token=$(sed -n 's/^token //p' "$out"); label=$(b64dec "$(sed -n 's/^label //p' "$out")")
  printf 'SERVER=%s\nTOKEN=%s\nMACHINE_ID=%s\nOPS_USER=%s\n' "$server" "$token" "$id" "$ops" > "$CONF"
  chmod 600 "$CONF"
  rm -f "$out" "$STATE/hw_at" "$STATE/resume" "$STATE/resume.args" "$STATE/busy"
  echo "已登记为机器 #$id（$label）"
  log "已登记为机器 #$id（$label），服务器 $server"
}

cmd_status() {
  load_conf || return 1
  echo "代理版本：$AGENT_VERSION"
  echo "服务器：$SERVER · 机器 #$MACHINE_ID · 运维账户：${OPS_USER:-未知}"
  echo "客户账户：$(state_get tenant) · 远程：$(state_get access)"
  [ -f "$STATE/resume" ] && echo "未完成的设置：$(state_get resume_msg)"
  echo "屏幕登录：$(console_user)"
  echo "UU 远程：$(tool_state "$(uu_app)") $(uu_app)"
  echo "向日葵：$(tool_state "$(sunlogin_app)") $(sunlogin_app)"
  echo "SSH：$(ssh_state)"
  launchctl print system/top.macyun.agent 2>/dev/null | grep -E 'state|pid' | head -3
  echo "最近日志："
  tail -10 "$LOG" 2>/dev/null
}

cmd_run() {
  load_conf || exit 1
  log "代理 $AGENT_VERSION 启动（机器 #$MACHINE_ID）"
  rm -f "$STATE/busy" "$STATE/restart"
  if [ "$(state_get access)" = locked ]; then
    local t; t=$(state_get tenant)
    [ -n "$t" ] && ssh_allow "$t" off
    sunlogin_stop
  fi
  local rc
  while :; do
    cycle
    rc=$?
    if [ -f "$STATE/restart" ]; then
      [ -f "$STATE/busy" ] && wait "$(cat "$STATE/busy")" 2>/dev/null
      rm -f "$STATE/restart"
      log "代理退出，launchd 会用新版本重新启动"
      exit 0
    fi
    if [ $rc = 41 ]; then sleep 300; else sleep "$INTERVAL"; fi
  done
}

main() {
  [ "$(id -u)" = 0 ] || [ -n "$MACYUN_TEST" ] || { echo "请用 sudo 运行" >&2; exit 1; }
  mkdir -p "$STATE" 2>/dev/null
  case "${1:-}" in
    register) shift; cmd_register "$@" ;;
    pair-run) cmd_pair_run "${2:-}" ;;
    run) cmd_run ;;
    once) ONCE=1; load_conf || exit 1; cycle; rc=$?; [ -f "$STATE/restart" ] && rm -f "$STATE/restart"; exit $rc ;;
    status) cmd_status ;;
    probe) load_conf >/dev/null 2>&1; probe_text ;;
    version) echo "$AGENT_VERSION" ;;
    *) sed -n '2,16p' "$0"; exit 1 ;;
  esac
}

main "$@"
