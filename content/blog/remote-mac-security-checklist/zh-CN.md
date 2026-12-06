---
title: 远程 Mac 安全设置清单：开放 SSH 前要做的 10 项设置（附命令）
description: 远程 Mac 开放 SSH 前要做的 10 项安全设置，附命令：改密码、SSH 密钥、关闭密码登录、防火墙、系统更新、屏幕共享、密钥管理、备份和日志。
seo_title: 远程 Mac 安全设置清单：开放 SSH 前的 10 项设置和命令 – MacYun
keywords: 远程 Mac 安全, Mac SSH 安全设置, macOS 防火墙命令, Mac 关闭 SSH 密码登录, 云 Mac 安全设置
date: 2026-12-05
category: mac
---
一台有公网 IP、开着 SSH 的 Mac，上线后很快就会收到来自世界各地的自动登录尝试。这不是针对你，而是互联网的常态。做好远程 Mac 安全设置，就是把门关好。下面这份清单按优先级排列，每一项都给出了可以直接复制的命令或设置位置，照着做一遍大约需要半小时。

> 改 SSH 配置前，**保持当前的 SSH 连接不要断开**，另开一个窗口测试新配置能登录，再关闭旧窗口。这样即使改错了，也还有一条连接可以改回来。

## 1. 改掉初始密码
第一次登录就改：

```bash
passwd
```

用一个长而独特的密码，不要和其他网站重复。

## 2. 改用 SSH 密钥登录
在你自己的电脑上生成密钥，再把公钥放到 Mac 上：

```bash
ssh-keygen -t ed25519
ssh-copy-id 用户名@机器IP
```

Windows 没有 `ssh-copy-id`，可以用 PowerShell：

```powershell
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh 用户名@机器IP "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"
```

## 3. 关闭 SSH 密码登录
确认密钥能登录后，新建一个配置文件。macOS 的 SSH 服务会读取 `/etc/ssh/sshd_config.d/` 目录下的配置，同一项设置以先读到的为准，所以文件名用数字小的开头：

```bash
sudo tee /etc/ssh/sshd_config.d/010-hardening.conf <<'EOF'
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
EOF
```

保持当前连接，另开一个窗口用密钥登录测试。UU 远程、向日葵是独立的连接方式，不受这项设置影响，万一 SSH 进不去还可以从它们登录修复。

## 4. 开启防火墙和隐身模式
```bash
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --setglobalstate on
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --setstealthmode on
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate
```

隐身模式开启后，机器不会回应 ping 之类的探测。也可以在「系统设置 → 网络 → 防火墙」里图形化操作。

## 5. 保持系统更新
```bash
softwareupdate -l
sudo softwareupdate -i -a
```

安装需要重启的更新时，先确认没有正在跑的任务，重启可以在「我的设备」里操作。

## 6. 不要把屏幕共享直接暴露在公网
macOS 自带的屏幕共享基于 VNC，协议本身不加密。需要用时，通过 SSH 隧道连接，而不是直接开放 5900 端口：

```bash
ssh -L 5901:localhost:5900 用户名@机器IP
```

然后在 VNC 客户端里连接 `localhost:5901`。几种远程方式的安全性对比见 [Windows 远程连接 Mac 的 4 种方法](post:remote-access-mac-from-windows)。

## 7. 关掉用不到的共享服务
在「系统设置 → 通用 → 共享」里检查一遍：文件共享、远程管理、远程 Apple 事件、打印机共享……用不到的都关掉。开放的服务越少，被攻击的入口就越少。

## 8. 密钥和令牌不要写进代码
API 密钥、数据库密码、云服务令牌，不要写进代码仓库，也不要写在 shell 历史里。放进环境变量或钥匙串，`.env` 文件加入 `.gitignore`。用 Claude Code 时尤其要注意，它能读取项目目录里的文件。

## 9. 定期备份
重要的代码推送到远程仓库，其他数据定期同步到你自己的存储。租用的机器到期后数据只保留 7 天，超过期限整盘抹除；条款也写明，设备上的数据由你自己负责备份。

## 10. 看看谁在尝试登录
```bash
last | head -20
log show --last 1d --predicate 'process BEGINSWITH "sshd"' | tail -50
```

第一条看最近的登录记录，第二条看过去一天 SSH 的日志。发现不认识的成功登录，马上改密码、检查 `~/.ssh/authorized_keys`。

## 做完以后
- 用 Claude Code 的，接着看 [租 Mac 跑 Claude Code 的完整步骤](post:claude-code-on-a-rented-mac)。
- 想了解租用机器在服务商一侧的安全措施，看 [租来的云 Mac 安全吗](post:is-a-rented-mac-safe)。
- 如果把系统改乱了，可以在「我的设备」里重置系统：删除你的用户账户和全部文件，换一个全新的账户，约 10 分钟完成，删除的数据不可恢复。

[[cta:mini]]

## 常见问题 {faq}
### 一定要装 VPN 吗？
不一定。SSH 只用密钥登录、关闭密码登录、开启防火墙，已经能挡住绝大多数自动化攻击。需要开放屏幕共享这类不加密的服务时，再考虑 VPN 或 SSH 隧道。
### 改了 SSH 配置后连不上了怎么办？
先用还没断开的旧连接把配置改回来；旧连接也断了的，用 UU 远程或向日葵登录修复。
### 要不要改 SSH 默认的 22 端口？
改端口能减少日志里的扫描噪音，但不能替代密钥登录。先做好前面几项，再决定要不要改。
