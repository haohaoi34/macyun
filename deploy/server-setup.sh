#!/bin/sh
# One-time preparation of a fresh Ubuntu 22.04 / 24.04 or Debian 12 server. Run as root from the project folder:
#     sudo sh deploy/server-setup.sh
# It is safe to run again. What it does:
#   - installs Docker (official repository), with log rotation
#   - firewall: only SSH, 80 and 443 are reachable (PostgreSQL and the back end stay inside Docker)
#   - SSH: turns off password login, but only after checking that a key is already set up, so you cannot lock yourself out
#   - fail2ban against SSH password guessing, automatic security updates
#   - hourly encrypted database backup, copied off-site (deploy/backup.sh; fill BACKUP_* in deploy/.env first)
set -eu

if [ "$(id -u)" -ne 0 ]; then
  echo "请用 root 运行：sudo sh deploy/server-setup.sh"
  exit 1
fi
. /etc/os-release
case "$ID" in
  ubuntu|debian) ;;
  *) echo "这个脚本只支持 Ubuntu 和 Debian（当前是 $ID）。"; exit 1 ;;
esac
PROJECT=$(cd "$(dirname "$0")/.." && pwd)
SSH_PORT=$(sshd -T 2>/dev/null | awk '/^port /{print $2; exit}')
SSH_PORT=${SSH_PORT:-22}
export DEBIAN_FRONTEND=noninteractive

echo "== 系统更新与基础软件"
apt-get update -q
apt-get -y -q upgrade
apt-get -y -q install ca-certificates curl gnupg ufw fail2ban unattended-upgrades python3 python3-pil nodejs cron age rclone

echo "== Docker"
if ! command -v docker >/dev/null 2>&1 || ! docker compose version >/dev/null 2>&1; then
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL "https://download.docker.com/linux/$ID/gpg" -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/$ID $VERSION_CODENAME stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update -q
  apt-get -y -q install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
if [ ! -f /etc/docker/daemon.json ]; then
  printf '{\n  "log-driver": "json-file",\n  "log-opts": {"max-size": "20m", "max-file": "5"}\n}\n' > /etc/docker/daemon.json
  systemctl restart docker
fi
systemctl enable --now docker

echo "== 防火墙：只放行 SSH（端口 $SSH_PORT）、80、443"
ufw default deny incoming >/dev/null
ufw default allow outgoing >/dev/null
ufw allow "$SSH_PORT/tcp" >/dev/null
ufw allow 80/tcp >/dev/null
ufw allow 443/tcp >/dev/null
ufw allow 443/udp >/dev/null
ufw --force enable >/dev/null
ufw status | head -12

echo "== SSH"
KEYS=0
for f in /root/.ssh/authorized_keys /home/*/.ssh/authorized_keys; do
  if [ -s "$f" ] && grep -qE '^(ssh-|ecdsa-|sk-)' "$f"; then KEYS=1; fi
done
if [ "$KEYS" -eq 1 ]; then
  cat > /etc/ssh/sshd_config.d/60-minibay.conf <<'CONF'
# macyun server: keys only
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin prohibit-password
MaxAuthTries 4
CONF
  if sshd -t; then
    systemctl reload ssh 2>/dev/null || systemctl reload sshd
    echo "已关闭 SSH 密码登录（只能用密钥）。请先另开一个终端确认密钥能登录，再关闭当前连接。"
  else
    rm -f /etc/ssh/sshd_config.d/60-minibay.conf
    echo "SSH 配置检查失败，已撤销改动，SSH 设置保持原样。"
  fi
else
  echo "没有找到任何 SSH 公钥（authorized_keys），为避免把你锁在外面，这次没有关闭密码登录。"
  echo "把公钥加到 ~/.ssh/authorized_keys 后再运行一次这个脚本。"
fi

echo "== fail2ban 与自动安全更新"
mkdir -p /etc/fail2ban/jail.d
cat > /etc/fail2ban/jail.d/minibay-sshd.local <<CONF
[sshd]
enabled = true
port = $SSH_PORT
backend = systemd
maxretry = 5
findtime = 10m
bantime = 1h
CONF
systemctl enable --now fail2ban >/dev/null 2>&1 || true
systemctl restart fail2ban || true
cat > /etc/apt/apt.conf.d/20auto-upgrades <<'CONF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
CONF

echo "== 每小时加密备份数据库并传到异地"
chmod +x "$PROJECT/deploy/backup.sh" "$PROJECT/deploy/restore.sh"
rm -f /etc/cron.d/minibay-backup
cat > /etc/cron.d/macyun-backup <<CONF
# macyun: hourly encrypted PostgreSQL backup, copied off-site (see deploy/backup.sh)
17 * * * * root $PROJECT/deploy/backup.sh >> /var/log/macyun-backup.log 2>&1
CONF
chmod 644 /etc/cron.d/macyun-backup
cat > /etc/logrotate.d/macyun-backup <<'CONF'
/var/log/macyun-backup.log {
  weekly
  rotate 8
  compress
  missingok
  notifempty
}
CONF

if [ -f "$PROJECT/deploy/.env" ]; then
  chmod 600 "$PROJECT/deploy/.env"
fi

echo
echo "服务器准备好了。接下来："
echo "  1. 填写 deploy/.env 和 tools/site.config.json（见 README）"
echo "  2. 在本机生成网站后上传 dist，或在服务器上装好 Node.js 后运行 cd tools && python3 site_build.py"
echo "  3. sh deploy/deploy.sh"
echo "备份每小时一次，加密后传到 deploy/.env 里设置的异地存储。deploy/.env（尤其是 FERNET_KEY）和备份私钥要另外保存在服务器以外的地方。"
