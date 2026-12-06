---
title: 租一台 Mac 跑 Claude Code：从下单到第一次提交的完整步骤
description: 租 Mac 跑 Claude Code 的完整流程：选配置、付款开通、SSH 连上、一行命令安装、登录订阅、让它读懂项目，到第一次提交代码，每一步的命令和注意事项。
seo_title: 租 Mac 跑 Claude Code：下单、SSH 连接、安装登录到首次提交 – MacYun
keywords: 租 Mac 跑 Claude Code, Claude Code 云 Mac, 远程 Mac 安装 Claude Code, Claude Code macOS 安装, Claude Code 远程开发
date: 2026-12-05
category: mac
---
想在一台只属于自己的 Mac 上长期跑 Claude Code，又不想买硬件、不想让自己的电脑一直开着，租 Mac 跑 Claude Code 是最直接的办法。这篇按真实的操作顺序，从下单一路走到第一次 `git push`，每一步要敲的命令都写在对应的位置。整个过程不需要运维经验，会复制粘贴命令就够了。

## 开始前准备好三样东西
- **一个 Claude 付费订阅。** Pro、Max、Ultra 都包含 Claude Code，免费版不包含。还没想好买哪档，先看 [Pro、Max、Ultra 怎么选](post:claude-pro-max-ultra)。
- **一个 SSH 客户端。** Windows 10、Windows 11 和 macOS 都自带 `ssh` 命令，不用另装软件。
- **代码仓库的访问权限。** GitHub、GitLab 之类的账号，以及你打算让 Claude Code 处理的仓库地址。

## 第 1 步：选配置，付款开通
Claude Code 的模型推理在 Anthropic 的服务器上完成，本机主要负责读写文件、跑编译和测试，所以配置按你的项目来选，而不是按 Claude Code 来选：

| 你的项目 | 建议起步配置 |
|---|---|
| 网页、后端、脚本类项目 | [Mac mini](page:MacMini) M4 或 M6，16GB 内存 |
| 同时开几个项目、前端构建较重 | Mac mini M6 加到 24GB，或 M5 Pro |
| iOS / macOS 大工程、频繁全量编译 | Mac mini M5 Pro，或 [Mac Studio](page:MacStudio) |

更细的判断方法见 [Mac mini 和 Mac Studio 怎么选](post:mac-mini-or-mac-studio)。付款支持支付宝、USDT 和账户余额。有现货的配置付款后自动开通；显示「预定」的配置在 72 小时内开通，租期从开通那天算起，等待的时间不计入租期。

## 第 2 步：在「我的设备」拿到连接信息
开通后登录网站，进入「我的设备」，能看到这台 Mac 的 IP 地址、SSH 用户名和密码，以及 UU 远程、向日葵的连接信息。同时你会收到一封开通通知邮件，但为了安全，邮件里不包含连接信息，要到网站上查看。

## 第 3 步：用 SSH 连上，并换成密钥登录
在自己电脑的终端（Windows 用 PowerShell）里输入：

```bash
ssh 你的用户名@机器IP
```

第一次连接会询问是否信任这台主机，输入 `yes`，再输入密码。登录后先运行 `passwd` 把初始密码改掉。

之后建议改用密钥登录，既省事又更安全。在你自己的电脑上生成密钥，再把公钥加到 Mac 上：

```powershell
ssh-keygen -t ed25519
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh 你的用户名@机器IP "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"
```

上面第二行是 Windows PowerShell 的写法；macOS 或 Linux 上直接用 `ssh-copy-id 你的用户名@机器IP`。想要图形界面的话，用 UU 远程或向日葵，几种连接方式的对比见 [Windows 远程连接 Mac 的 4 种方法](post:remote-access-mac-from-windows)。

## 第 4 步：一行命令安装 Claude Code
Anthropic 官方推荐的原生安装方式只需要一行命令，不依赖 Node.js：

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

装完后新开一个终端窗口，确认安装成功：

```bash
claude --version
```

如果提示找不到 `claude` 命令，通常是安装目录还没加进 PATH；更全面的检查可以运行 `claude doctor`。Claude Code 要求 macOS 13 或更新的系统。安装中遇到的其他问题，见 [macOS 上 Claude Code 常见报错](post:claude-code-errors-on-macos)。

## 第 5 步：登录你的 Claude 订阅
在任意目录运行 `claude`，按提示选择用 Claude 账号登录。远程机器上通常没有浏览器弹出来，终端会给出一个登录链接（链接太长不好选中时，按 `c` 可以直接复制）：在你自己电脑的浏览器里打开、授权，再把页面上给出的代码粘到终端的「Paste code here」提示处即可。

登录前先确认这台机器上没有设置 `ANTHROPIC_API_KEY` 环境变量：

```bash
echo $ANTHROPIC_API_KEY
```

输出为空才对。官方帮助中心特别提醒：只要设置了这个变量，Claude Code 就会用这个 API 密钥，而不是你的订阅，费用会按 API 单独计算。登录后在 Claude Code 里输入 `/status`，可以看到当前账号和剩余用量。

## 第 6 步：拉代码，让 Claude Code 先读懂项目
```bash
git clone 你的仓库地址
cd 仓库目录
claude
```

进入 Claude Code 后先运行 `/init`，它会通读项目，生成一份 `CLAUDE.md`，里面记录项目结构、常用命令和约定。以后每次启动它都会先读这份文件。把团队的代码规范、测试命令补充进去，后面的回答会准确很多。

## 第 7 步：完成第一次提交
先设置提交用的名字和邮箱：

```bash
git config --global user.name "你的名字"
git config --global user.email "你的邮箱"
```

然后给 Claude Code 一个具体的小任务，例如「给登录接口加上参数校验并补一个测试」。它修改文件或执行命令前会征求你的同意，逐项确认即可。改完后用 `git diff` 看一遍改动，测试通过再 `git commit`、`git push`。第一次建议挑一个小改动，熟悉它的工作方式。

## 断开 SSH 后任务还会继续吗
直接在 SSH 窗口里运行的 Claude Code，窗口一关就会停。要让长任务在你下线后继续跑，把它放进 tmux 会话，做法见 [让 Claude Code 7×24 小时跑任务](post:claude-code-24-7-on-a-remote-mac)。机器开放远程访问后，也建议按 [远程 Mac 安全清单](post:remote-mac-security-checklist) 做一遍基础设置。

[[cta:mini]]

## 常见问题 {faq}
### Claude Code 一定要在 Mac 上运行吗？
不一定。Claude Code 支持 macOS、Linux 和 Windows。需要 Mac 的场景主要是 iOS、macOS 开发（Xcode 只能在 macOS 上运行），或者想要一台 7×24 小时在线、只给自己用的开发机。
### 免费版 Claude 账号能用 Claude Code 吗？
不能。Claude Code 需要 Pro、Max、Ultra、Team、Enterprise 订阅或 Console 账号，免费版不包含。
### 同一个 Claude 账号能同时在自己电脑和租的 Mac 上登录吗？
Anthropic 的条款要求账号只给本人使用，本人在多台设备上登录并不违反这一条；你可以在 Claude 网页版「设置 → 账户」里看到所有登录的设备和 Claude Code。要注意的是：如果你在 MacYun 租机时加购了 Claude 订阅和账号保障，保障只覆盖在这台机器上使用的情况，详见 [账号保障说明](post:claude-account-protection)。
### 可以用 VS Code 连到这台 Mac 上写代码吗？
可以。在 VS Code 里安装 Remote - SSH 扩展连上这台 Mac，代码、编译和 Claude Code 都在 Mac 上运行。Claude Code 也支持 VS Code、Cursor 和 JetBrains 系列编辑器。
