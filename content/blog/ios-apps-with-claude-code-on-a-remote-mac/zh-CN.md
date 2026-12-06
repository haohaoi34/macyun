---
title: 没有 Mac 怎么开发 iOS：远程 Mac + Xcode + Claude Code 的完整工作流
description: 没有 Mac 也能开发 iOS：租一台远程 Mac 装好 Xcode，让 Claude Code 改代码、跑 xcodebuild 构建和测试，再打包上传。附全部命令。
seo_title: 没有 Mac 怎么开发 iOS：远程 Mac、Xcode 和 Claude Code 工作流 – MacYun
keywords: 没有 Mac 开发 iOS, 远程 Mac Xcode, Claude Code iOS 开发, Windows 开发 iOS, 云 Mac 打包 iOS
date: 2026-12-05
category: mac
---
开发 iOS 应用绕不开 Xcode，而 Xcode 只能在 macOS 上运行。没有 Mac 开发 iOS，或者自己的 Mac 太旧跑不动新版 Xcode，最省事的办法是租一台远程 Mac。这篇把整条工作流串起来：环境准备、让 Claude Code 参与开发、构建测试，到最后打包上传，每一步的命令都可以直接复制。

## 整体分工
| 环节 | 在哪里做 | 用什么 |
|---|---|---|
| 写代码、改代码 | 远程 Mac 的终端 | Claude Code，或 VS Code Remote-SSH |
| 编译、跑单元测试 | 远程 Mac 的终端 | `xcodebuild` |
| 在模拟器里点一点、看界面 | 远程 Mac 的桌面 | UU 远程、向日葵 |
| 签名、打包、上传 | 远程 Mac | Xcode、Transporter |

大部分时间都在终端里完成，只有看界面和首次登录开发者账号时需要远程桌面。

## 第 1 步：选机器
中小型项目选 [Mac mini](page:MacMini) M6 加到 24GB 内存，Xcode 和模拟器都比较吃内存；大型工程、频繁全量编译，选 M5 Pro 或 [Mac Studio](page:MacStudio)。判断方法见 [Mac mini 和 Mac Studio 怎么选](post:mac-mini-or-mac-studio)。

## 第 2 步：装好 Xcode 和模拟器
从 App Store 安装 Xcode 后，在终端里完成初始化：

```bash
sudo xcodebuild -license accept
xcodebuild -runFirstLaunch
xcodebuild -downloadPlatform iOS
xcrun simctl list devices available
```

第三条下载 iOS 模拟器运行时，体积较大；最后一条列出可用的模拟器，后面要用到它们的名字。

## 第 3 步：登录 Apple 开发者账号
签名和上架需要你自己的 Apple 开发者账号。用 UU 远程或向日葵连上桌面，打开 Xcode 的「设置 → 账户」登录。这一步只需要做一次。从 Windows 连 Mac 的几种方法见 [Windows 远程连接 Mac 的 4 种方法](post:remote-access-mac-from-windows)。

## 第 4 步：让 Claude Code 了解项目
安装并登录 Claude Code（步骤见 [租 Mac 跑 Claude Code](post:claude-code-on-a-rented-mac)），进入项目目录运行 `claude`，再输入 `/init` 生成 `CLAUDE.md`。然后把构建和测试命令补充进去，例如：

```text
## 构建和测试
- 构建：xcodebuild -scheme MyApp -destination 'generic/platform=iOS Simulator' build
- 测试：xcodebuild test -scheme MyApp -destination 'platform=iOS Simulator,name=模拟器名称'
- 提交前必须测试通过
```

这样它改完代码会自己运行构建和测试，看到编译错误就接着修。

## 第 5 步：日常开发的节奏
一个典型的任务是这样的：

1. 告诉 Claude Code 要做什么，例如「设置页加一个深色模式开关，跟随系统设置」；
2. 它修改 SwiftUI 代码，运行构建，根据报错继续修改；
3. 运行测试，全部通过后给你看改动；
4. 你用 `git diff` 检查，再在模拟器里看一眼效果。

想让它直接看界面，可以先截一张模拟器的图：

```bash
xcrun simctl io booted screenshot screen.png
```

再让 Claude Code 读取这张图，它能根据截图检查布局问题。

## 第 6 步：打包和上传
```bash
xcodebuild archive -scheme MyApp -archivePath build/MyApp.xcarchive
xcodebuild -exportArchive -archivePath build/MyApp.xcarchive \
  -exportOptionsPlist ExportOptions.plist -exportPath build/
```

导出的 `.ipa` 可以用 Xcode 的 Organizer 或 Apple 的 Transporter 应用上传到 App Store Connect。证书、描述文件和审核要求，以 Apple 官方文档为准。

## 跨平台项目也一样
Flutter、React Native、Unity 等跨平台项目，最终打包 iOS 版本时同样需要 macOS 和 Xcode。代码可以在任何系统上写，只把 iOS 的构建和签名放到远程 Mac 上做。只需要上架一次的，租 1 个月就够，见 [短期租 Mac 的 5 种场景](post:short-term-mac-rental)。

## 让构建在后台跑
完整的 archive 往往要很久。把命令放进 tmux 会话，断开远程连接也不会中断，做法见 [让 Claude Code 7×24 小时跑任务](post:claude-code-24-7-on-a-remote-mac)。

[[cta:mini]]

## 常见问题 {faq}
### 租的 Mac 能直接上架 App Store 吗？
能完成打包和上传，但上架需要你自己的 Apple 开发者账号，并通过 Apple 的审核，Mac 只是构建环境。
### 能用真机调试吗？
远程 Mac 在机房里，没法插你手上的 iPhone。日常开发以模拟器为主，真机测试可以通过 TestFlight 分发安装。
### Claude Code 能直接操作 Xcode 的图形界面吗？
它在终端里工作，通过 `xcodebuild`、`xcrun simctl` 等命令完成构建、测试和截图，不直接点击 Xcode 界面。
