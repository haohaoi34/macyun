#!/bin/bash
# macyun 代理安装脚本。在 Mac 上用管理员账户打开「终端」运行（后台「代理设置」里有完整命令）：
#   curl -fsSL __SERVER__/api/agent/install.sh | sudo bash -s -- <登记密钥>
# 服务器发出这个文件时会填好自己的地址和代理文件的校验值。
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
[ -n "$KEY" ] || die "缺少登记密钥。请从后台「代理设置」复制完整的安装命令"
if [ -z "$ROOT" ] && [ "$(uname -s)" != Darwin ]; then die "只能在 macOS 上安装"; fi
case "$SERVER" in
  https://*) ;;
  http://*) say "注意：服务器地址不是 https，只适合内网测试" ;;
  *) die "安装脚本不完整，请从后台重新复制命令" ;;
esac

if [ -z "$ROOT" ] && fdesetup status 2>/dev/null | grep -q "is On"; then
  say "注意：这台 Mac 开着 FileVault。开着它时无法自动登录客户账户，重启后需要有人在屏幕上输入密码。"
  say "建议到「系统设置 → 隐私与安全性 → FileVault」关闭后再安装。"
fi

# 1. 下载代理，并确认就是服务器公布的那个文件
mkdir -p "$HOME_DIR/state" || die "无法创建 $HOME_DIR"
chmod 700 "$HOME_DIR" "$HOME_DIR/state"
tmp="$HOME_DIR/agent.sh.new"
curl -fsS --max-time 120 --retry 3 -o "$tmp" "$SERVER/api/agent/agent.sh" || die "无法从 $SERVER 下载代理，请检查网络"
got=$(shasum -a 256 "$tmp" | awk '{print $1}')
[ "$got" = "$AGENT_SHA256" ] || { rm -f "$tmp"; die "代理文件校验失败（服务器可能刚更新过），请重新运行安装命令"; }
chmod 755 "$tmp" && mv -f "$tmp" "$HOME_DIR/agent.sh"

# 2. 运行安装的人是我们自己的运维账户：锁定客户远程时，这个账户的 SSH 保持可用
OPS_USER="${SUDO_USER:-}"
[ "$OPS_USER" = root ] && OPS_USER=""

# 3. 向服务器登记（发送序列号和硬件配置；登记密钥只用这一次，不会保存在这台 Mac 上）
say "正在向 $SERVER 登记这台 Mac…"
/bin/bash "$HOME_DIR/agent.sh" register "$SERVER" "$KEY" "$OPS_USER" || die "登记没有成功，原因见上面"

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
say "安装完成。代理已在后台运行，后台「添加机器」页面的「刚登记的机器」里会看到这台 Mac（序列号、配置和公网 IP 已自动上报）。"
say "接下来代理会自动：安装远程软件 → 创建客户账户 → 重启并自动登录客户账户。"
say "重启后请留在这台 Mac 前，给 UU 远程（和向日葵）打开「录屏与系统录音」和「辅助功能」权限。"
say "日志：/Library/Logs/macyun-agent.log    状态：sudo /bin/bash \"/Library/Application Support/Macyun/agent.sh\" status"
