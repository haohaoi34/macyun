#!/bin/bash
# Production runs a verified local release from the managed distribution channel.
set -u
SERVER="__SERVER__"
AGENT_SHA256="__AGENT_SHA256__"
AGENT_VERSION="__AGENT_VERSION__"
KEY="${1:-}"
ROOT="${MACYUN_ROOT:-}"                     # 仅供测试：装到另一个根目录下
HOME_DIR="$ROOT/Library/Application Support/Macyun"
PLIST="$ROOT/Library/LaunchDaemons/top.macyun.agent.plist"
LABEL="top.macyun.agent"
export PATH="${MACYUN_PATH:+$MACYUN_PATH:}/usr/bin:/bin:/usr/sbin:/sbin"

say() { printf '%s\n' "$*"; }
die() { printf '\n安装失败：%s\n' "$*" >&2; exit 1; }

say "macyun 代理 $AGENT_VERSION 安装程序"
[ "$(id -u)" = 0 ] || die "需要管理员权限，请在命令前加 sudo"
if [ -z "$ROOT" ] && [ "$(uname -s)" != Darwin ]; then die "只能在 macOS 上安装"; fi
existing="$HOME_DIR/agent.conf"
enrolling=1
if [ -z "$ROOT" ]; then
  SERVER="${1:-}"
  KEY=""
  if [ -s "$existing" ]; then
    enrolling=0
  else
    [ -t 0 ] || die "请在可信终端运行并输入单次登记密钥"
    read -r -s -p "单次登记密钥：" KEY
    printf '\n'
  fi
fi
if [ "$enrolling" = 1 ]; then
  [ -n "$KEY" ] || die "缺少登记密钥"
  case "$SERVER" in
    https://*) ;;
    http://*) [ -n "$ROOT" ] || die "正式登记需要 HTTPS" ;;
    *) die "请指定网站的 HTTPS 地址" ;;
  esac
fi

if [ -z "$ROOT" ]; then
  fdesetup status 2>/dev/null | grep -q "FileVault is On" || die "请先通过设备管理启用 FileVault 并托管恢复密钥"
fi

# 1. 下载代理，并确认就是服务器公布的那个文件
mkdir -p "$HOME_DIR/state" || die "无法创建 $HOME_DIR"
chmod 700 "$HOME_DIR" "$HOME_DIR/state"
tmp=$(mktemp "$HOME_DIR/agent.XXXXXX") || die "无法创建安装临时文件"
trap 'rm -f "$tmp"' EXIT
if [ -n "$ROOT" ]; then
  curl -fsS --max-time 120 --retry 3 -o "$tmp" "$SERVER/api/agent/agent.sh" || die "无法下载测试代理"
  got=$(shasum -a 256 "$tmp" | awk '{print $1}')
  [ "$got" = "$AGENT_SHA256" ] || die "测试代理校验失败"
else
  public_key="/Library/Managed Preferences/Macyun/release-public.pem"
  [ -f "$public_key" ] || die "缺少由设备管理分发的发布公钥"
  [ "$(/usr/bin/stat -f '%u:%Lp' "$public_key")" = '0:644' ] || die "发布公钥权限无效"
  release_dir=$(cd "$(dirname "$0")" && pwd) || die "无法定位本地发布物"
  cp "$release_dir/agent.sh" "$tmp" || die "缺少本地代理文件"
  /usr/bin/openssl dgst -sha256 -verify "$public_key" -signature "$release_dir/agent.sh.sig" "$tmp" >/dev/null ||
    die "代理发布签名校验失败"
  candidate=$(sed -n 's/^AGENT_VERSION="\([0-9][0-9.]*\)"$/\1/p' "$tmp")
  current=$(sed -n 's/^AGENT_VERSION="\([0-9][0-9.]*\)"$/\1/p' "$HOME_DIR/agent.sh" 2>/dev/null)
  [ -n "$candidate" ] || die "代理缺少合法版本"
  if [ -n "$current" ]; then
    [ "$(printf '%s\n%s\n' "$current" "$candidate" | sort -t. -k1,1n -k2,2n -k3,3n | tail -1)" = "$candidate" ] ||
      die "拒绝安装旧版本"
  fi
fi

# 2. 运行安装的人是我们自己的运维账户：锁定客户远程时，这个账户的 SSH 保持可用
OPS_USER="${SUDO_USER:-}"
[ "$OPS_USER" = root ] && OPS_USER=""

# 3. 向服务器登记（发送序列号和硬件配置；登记密钥只用这一次，不会保存在这台 Mac 上）
if [ "$enrolling" = 1 ]; then
  say "正在向 $SERVER 登记这台 Mac…"
  /bin/bash "$tmp" register "$SERVER" "$KEY" "$OPS_USER" || die "登记没有成功，原因见上面"
fi
chmod 700 "$tmp" && mv -f "$tmp" "$HOME_DIR/agent.sh" || die "无法安装代理"

# 4. 开机自动运行，并在退出后自动重启
mkdir -p "$(dirname "$PLIST")" "$ROOT/Library/Logs"
cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array><string>/bin/bash</string><string>/Library/Application Support/Macyun/agent.sh</string><string>run</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ThrottleInterval</key><integer>20</integer>
  <key>StandardOutPath</key><string>/Library/Logs/macyun-agent.out.log</string>
  <key>StandardErrorPath</key><string>/Library/Logs/macyun-agent.out.log</string>
</dict>
</plist>
PLIST
chmod 644 "$PLIST"
chown root:wheel "$PLIST" 2>/dev/null
launchctl bootout "system/$LABEL" >/dev/null 2>&1
launchctl enable "system/$LABEL" >/dev/null 2>&1
launchctl bootstrap system "$PLIST" || die "无法启动代理服务（launchctl bootstrap）"

say ""
say "安装完成。代理已在后台运行，后台「机群监控」里会看到这台机器。"
say "请通过设备管理部署远程软件并授权，然后在后台核验设备及擦除记录。"
say "日志：/Library/Logs/macyun-agent.log    状态：sudo /bin/bash \"/Library/Application Support/Macyun/agent.sh\" status"
