---
title: Renting a Dedicated Mac for Claude Code: From Order to First Commit
description: A step-by-step runbook for running Claude Code on a rented Mac: pick a config, connect over SSH, install, sign in to your plan and ship a first commit.
seo_title: Run Claude Code on a Rented Mac: Setup Runbook – MacYun
keywords: Claude Code on a rented Mac, rent a Mac for Claude Code, Claude Code on a remote Mac, cloud Mac for Claude Code, install Claude Code macOS, Claude Code SSH
date: 2026-12-05
category: mac
---
If you want Claude Code running on a Mac that stays online around the clock, without buying hardware or leaving your own laptop open, running Claude Code on a rented Mac is the shortest path. This runbook takes you from placing the order to pushing your first commit. Every command you need is in the step where you need it, and none of it assumes sysadmin experience.

## What you need before you start
- **A paid Claude plan.** Pro, Max and Ultra all include Claude Code; the Free plan does not. Not sure which tier? See [Claude Pro vs Max vs Ultra](post:claude-pro-max-ultra).
- **An SSH client.** macOS, Linux, Windows 10 and Windows 11 all ship with `ssh`.
- **Access to your repository** on GitHub, GitLab or wherever your code lives.

## Step 1: Pick a configuration (5 minutes)
Claude Code's model runs on Anthropic's servers. The Mac only reads and writes files and runs your builds and tests, so size the machine for your project, not for Claude Code:

| Your project | Sensible starting point |
|---|---|
| Web, backend, scripts | [Mac mini](page:MacMini) M4 or M6 with 16GB |
| Several projects open, heavy front-end builds | Mac mini M6 with 24GB, or M5 Pro |
| Large iOS or macOS codebases, frequent clean builds | Mac mini M5 Pro or [Mac Studio](page:MacStudio) |

You can pay with Alipay, USDT or account balance. In-stock configurations are set up automatically right after payment. Pre-order configurations are set up within 72 hours, and your term starts on the day the machine is delivered, not the day you paid.

## Step 2: Find your connection details
Sign in and open **My Devices**. You will see the machine's IP address, your SSH username and password, and connection details for the UU Remote and Sunlogin desktop apps. You also get an email saying the machine is ready, but for security the email does not contain the connection details.

## Step 3: Connect and switch to key-based login (10 minutes)
From your own computer:

```bash
ssh your-username@MACHINE_IP
```

Type `yes` to trust the host the first time, then enter the password. Change the initial password right away with `passwd`.

Next, set up an SSH key so you never type that password again. On macOS or Linux:

```bash
ssh-keygen -t ed25519
ssh-copy-id your-username@MACHINE_IP
```

On Windows, PowerShell has no `ssh-copy-id`, so use:

```powershell
ssh-keygen -t ed25519
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh your-username@MACHINE_IP "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"
```

If you also want a graphical desktop, the options are compared in [4 ways to remote into a Mac from Windows](post:remote-access-mac-from-windows).

## Step 4: Install Claude Code (2 minutes)
Anthropic's recommended native installer is one line and needs no Node.js:

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

Open a new terminal and confirm it worked:

```bash
claude --version
```

If the shell says `claude` is not found, the install directory is not on your PATH yet. `claude doctor` runs a fuller check. Claude Code needs macOS 13 or later.

## Step 5: Sign in to your plan, not the API
Before signing in, make sure no API key is set on the machine:

```bash
echo $ANTHROPIC_API_KEY
```

The output should be empty. Anthropic's help center is explicit: if `ANTHROPIC_API_KEY` is set, Claude Code authenticates with that key instead of your subscription and you are billed at API rates.

Now run `claude` and choose to sign in with your Claude account. A remote machine usually cannot open a browser, so the terminal prints a sign-in link; press `c` to copy it if it is awkward to select. Open it in the browser on your own computer, approve, and paste the code it shows at the "Paste code here" prompt. Type `/status` inside Claude Code to confirm which account you are on and how much usage is left.

## Step 6: Clone your code and let Claude Code learn it
```bash
git clone YOUR_REPO_URL
cd your-repo
claude
```

Run `/init` first. Claude Code reads the project and writes a `CLAUDE.md` file with the structure, common commands and conventions. It reads this file at the start of every session, so add your test command and team rules to it. Answers get noticeably better.

## Step 7: Make your first commit
```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

Give Claude Code a small, concrete task, such as "add input validation to the signup endpoint and a test for it". It asks before editing files or running commands, so approve each step. Review the change with `git diff`, run the tests, then commit and push. Starting small is the fastest way to learn how it works.

## Keep long tasks alive after you disconnect
A Claude Code session started directly in an SSH window dies when the window closes. Run it inside `tmux` instead:

```bash
brew install tmux
tmux new -s claude
claude
```

Detach with `Ctrl+b` then `d`; reattach later with `tmux attach -t claude`. If the session is ever lost, `claude -c` resumes your most recent conversation.

## Lock it down
A machine with a public IP and SSH open will see automated login attempts. Once your key works, turn off password logins, enable the macOS firewall and keep the system updated. Why this matters, and what the provider does on its side, is covered in [is it safe to sign in to Claude on a rented Mac](post:is-a-rented-mac-safe).

[[cta:mini]]

## FAQ {faq}
### Does Claude Code have to run on a Mac?
No. Claude Code supports macOS, Linux and Windows. You need a Mac when you build for Apple platforms, because Xcode only runs on macOS, or when you want a dedicated machine that stays online.
### Can I use the same Claude account on my laptop and on the rented Mac?
Anthropic's terms say the account is for you alone; signing in on more than one of your own devices is not sharing. You can see every signed-in device and Claude Code session under Settings > Account in Claude on the web.
### Can I edit code on the rented Mac from VS Code?
Yes. Connect with the Remote - SSH extension and everything, including Claude Code, runs on the Mac. Claude Code also integrates with VS Code, Cursor and JetBrains IDEs.
### How long does the whole setup take?
For an in-stock machine, most people go from payment to a first commit in well under an hour. The slowest part is usually cloning a large repository.
