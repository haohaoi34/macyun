---
title: Claude Code 后台运行：用 tmux 让任务 7×24 小时不断，断线也能接着看
description: 关掉 SSH 窗口，Claude Code 任务就停了。本文用 tmux 让 Claude Code 后台持续运行，附快捷键表、断线恢复对话的命令和无人值守注意事项。
seo_title: Claude Code 后台运行：tmux 让任务 7×24 小时不中断 – MacYun
keywords: Claude Code 后台运行, Claude Code tmux, Claude Code 长任务, Claude Code 断线, Claude Code 远程运行
date: 2026-12-05
category: mac
---
在远程 Mac 上直接运行 Claude Code，有个让人头疼的问题：SSH 窗口一关、网络一断，进程跟着结束，跑了一半的任务就停了。让 Claude Code 后台运行的办法是 tmux：它在服务器上开一个会话，你断开时会话继续运行，下次连上再「接回来」，屏幕上的内容一点不少。下面是完整的用法。

## 三分钟上手
```bash
brew install tmux           # 安装（需要 Homebrew）
tmux new -s claude          # 新建一个叫 claude 的会话
claude                      # 在会话里启动 Claude Code，开始任务
```

想离开时，先按 `Ctrl+b`，松开，再按 `d`，会话就转到后台。这时可以放心关掉 SSH 窗口。

下次连上机器后：

```bash
tmux ls                     # 看看有哪些会话
tmux attach -t claude       # 接回 claude 会话
```

## 常用操作速查
| 想做什么 | 按键或命令 |
|---|---|
| 离开会话（后台继续运行） | `Ctrl+b` 然后 `d` |
| 接回会话 | `tmux attach -t claude` |
| 列出所有会话 | `tmux ls` |
| 在会话里新开一个窗口 | `Ctrl+b` 然后 `c` |
| 在窗口之间切换 | `Ctrl+b` 然后 `n` 或 `p` |
| 上下滚动查看输出 | `Ctrl+b` 然后 `[`，按 `q` 退出 |
| 彻底结束会话 | `tmux kill-session -t claude` |

建议在 `~/.tmux.conf` 里加两行，开启鼠标滚动、保留更多历史输出：

```bash
set -g mouse on
set -g history-limit 50000
```

## 一个实用的布局
在同一个会话里开两个窗口：第一个跑 Claude Code，第二个用来看 `git diff`、跑测试或看日志。用 `Ctrl+b` `c` 新建，`Ctrl+b` `n` 切换，互不干扰。

想把 Claude Code 的输出存一份日志，在会话里运行：

```bash
tmux pipe-pane -o 'cat >> ~/claude-session.log'
```

## 会话没了，对话还能接上
如果机器重启了，tmux 会话不会自动恢复。不过 Claude Code 的对话记录保存在本机，重新启动时可以接着上一次的对话：

```bash
claude -c      # 继续最近一次对话
claude -r      # 从历史对话列表里选一个恢复
```

## 无人值守时要注意的三件事
**1. 权限确认会让任务停下来。** Claude Code 修改文件、执行命令前会征求你的同意。你不在的时候，它会一直等着。可以提前在 Claude Code 里用 `/permissions` 允许那些安全、常用的操作，比如运行测试命令；涉及删除、推送、改配置的操作，仍然留给自己确认。

**2. 额度用完任务会停。** Claude Code 和网页版共用订阅额度，碰到 5 小时会话限额或每周限额就会暂停，要等重置。额度规则见 [Claude 用量限制说明](post:claude-usage-limits)，长时间跑任务的人可以看看 [Pro 够不够用](post:claude-code-pro-or-max)。

**3. 机器要一直开着。** 自己的电脑合盖、睡眠，任务一样会停。放在一台常开的远程 Mac 上最省心；自己的 Mac mini 要设置不睡眠、断电自启，见 [Mac mini 24 小时开机设置](post:mac-mini-running-24-7)。只想在某个任务期间防止睡眠，可以用 `caffeinate -i claude`。

## 用脚本批量跑任务
有一批明确、重复的任务，可以用 Claude Code 的非交互模式，在 tmux 里一条条执行：

```bash
claude -p "给 src/utils 下每个函数补充单元测试，并运行测试" > result.txt
```

`-p` 会执行完任务后输出结果并退出，适合放进脚本。先在交互模式里把流程试顺，再交给脚本。

## 还没有远程 Mac
从下单、连接到安装 Claude Code 的完整步骤，见 [租 Mac 跑 Claude Code](post:claude-code-on-a-rented-mac)。开放远程访问前，记得按 [远程 Mac 安全清单](post:remote-mac-security-checklist) 做一遍设置。

[[cta:mini]]

## 常见问题 {faq}
### 不用 tmux，用 nohup 可以吗？
Claude Code 是交互式程序，需要你随时查看和确认，nohup 只适合不需要交互的命令。tmux 能让你随时接回去继续操作，更合适。
### 断电后任务会恢复吗？
tmux 会话不会恢复，需要重新启动 Claude Code，再用 `claude -c` 接上之前的对话。重要的任务要让它分阶段提交代码，避免进度丢失。
### 能同时开几个 Claude Code 任务吗？
可以在不同的 tmux 窗口里各开一个，但它们共用同一份订阅额度，额度会消耗得更快。
