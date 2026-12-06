---
title: Claude Usage Limits Explained: the 5-Hour Window, Weekly Caps and Resets
description: How Claude's five-hour session window starts and resets, how weekly caps work, what drains usage fastest and where to check yours, with an example.
seo_title: Claude Usage Limits: 5-Hour Window and Weekly Caps – MacYun
keywords: Claude usage limits, Claude 5 hour limit, Claude weekly limit, Claude limit reset, Claude usage limit reached
date: 2026-12-05
category: claude
---
Claude usage limits trip up almost everyone at first: you hit a wall after what feels like a handful of messages, then a few hours later everything works again. The rules are simpler than they look. Per Anthropic's help center, paid plans have two kinds of usage limit: **a session limit that resets every five hours** and **weekly limits that reset once a week**. This guide defines the terms, works through a real day, and clears up the usual misunderstandings. It reflects the help center as of December 5, 2026.

## The vocabulary
**Session limit (five-hour limit).** Caps how much you can use Claude within a five-hour period. The period starts when you send your first message, and the limit resets in full five hours later.

**Weekly limits.** Cap your total use across the week. They apply across all models and reset at a fixed time each week assigned to your account. Some plans, including Max and Ultra, also have a separate weekly limit for Fable.

**Shared pool.** Usage on claude.ai, Claude Desktop and Claude Code all counts toward the same limits, and so does the mobile app.

**Length limit.** A different thing entirely: how much a single conversation can hold. Hitting it means starting a new conversation, not waiting for a reset.

## One day, worked through
| Time | What happens |
|---|---|
| 09:00 | First message of the day; a session starts and will reset at 14:00 |
| 09:00–11:30 | Steady Claude Code work |
| 11:30 | Session limit reached; nothing more until 14:00 |
| 14:00 | Allowance fully restored, but no new session has started yet |
| 15:20 | Next message; a new session starts, resetting at 20:20 |

Two things to notice. Sessions don't start on the hour or at a fixed time; they start with your first message. And the reset is complete, not a gradual trickle back.

## Where to check yours
- **Web or desktop:** Settings > Usage. "Current session" shows how much of the five-hour session you've used and how long until it resets; below that are your weekly limits and their reset times.
- **Claude Code:** type `/status`.

Verified Ultra accounts don't have a five-hour limit, so they don't see a Current session bar. They still have weekly limits.

## What drains usage fastest
Anthropic lists four factors: the length and complexity of the conversation, the features you use, the model you choose, and the effort level. Long Claude Code sessions in a big repository hit several of these at once, which is why developers reach the limit faster than people who mostly chat.

## Four common misunderstandings
**"A new conversation resets my limit."** No. A fresh conversation means later messages carry less context, so they cost less, but usage you've already spent doesn't come back.

**"The mobile app has its own allowance."** No. Web, desktop, mobile and Claude Code share one pool.

**"Ultra is unlimited."** No. Verified Ultra accounts have no five-hour limit, but the weekly limit still applies, set at ten times Pro's weekly usage.

**"A long conversation and a usage limit are the same thing."** No. The length limit is per conversation; the usage limits are about quantity over time.

## When you run out
You can wait for the reset, upgrade, turn on usage credits to keep going and pay for what you use, or switch to a Console account and buy API credits. Which makes sense depends on how often it happens; [is Pro enough for Claude Code](post:claude-code-pro-or-max) walks through the decision, and [Claude Pro vs Max vs Ultra](post:claude-pro-max-ultra) compares the allowances.

Anthropic notes that limits may be adjusted over time. Treat its [usage limits article](https://support.claude.com/en/articles/11647753) as the reference.

## Sharing makes all of this worse
Everyone signed in to one account draws on the same five-hour and weekly limits, which is one reason sharing goes badly; see [shared vs dedicated Claude accounts](post:shared-vs-dedicated-claude-account).

[[cta:claude]]

## FAQ {faq}
### Does the weekly limit reset on Monday?
Not necessarily. It resets at a fixed weekly time assigned to your account, which you can see in Settings > Usage.
### Does the Free plan have limits too?
Yes. Free has five-hour and weekly limits with a smaller allowance, and it doesn't include Claude Code.
### Why did I hit the limit after only a few messages?
Usually because the conversation was long or the task was complex: in Claude Code, large files and long sessions add up quickly. A higher effort level or a more capable model also uses more.
