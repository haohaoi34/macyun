---
title: Why Claude Accounts Get Suspended: What Anthropic's Policies Say
description: Anthropic lists three reasons for Claude bans: Usage Policy violations, unsupported locations and Terms breaches. What each means, plus ban data.
seo_title: Why Claude Accounts Get Suspended: Reasons and Data – MacYun
keywords: why Claude accounts get suspended, why was my Claude account suspended, Claude account banned, Claude ban reasons, Claude account disabled, Anthropic usage policy
date: 2026-12-05
category: claude
---
Why do Claude accounts get suspended? Anthropic's help center article "Safeguards warnings and appeals" gives the official answer: an account may be banned for repeated violations of the Usage Policy, for being created from an unsupported location, or for violating the Terms of Service. Anthropic notes these are examples, not a complete list, and that its Safeguards team uses detection and monitoring to enforce the policy. Below, each reason is unpacked using Anthropic's own documents, starting with how often bans actually happen.

## How common are bans?
Anthropic publishes enforcement numbers on its [Transparency Hub](https://www.anthropic.com/transparency/system-trust-reporting):

| Period | Accounts banned | Appeals | Bans overturned on appeal |
|---|---|---|---|
| July–December 2025 | 1.45 million | 52,000 | 1,700 |
| January–June 2026 | 11.4 million | 398,000 | 42,000 |

That works out to roughly 3% of appeals succeeding in the second half of 2025 and roughly 11% in the first half of 2026 (our arithmetic, not Anthropic's). The report counts accounts, not people, and doesn't break bans down by reason.

## Reason 1: Repeated Usage Policy violations
The [Usage Policy](https://www.anthropic.com/legal/aup) applies to everyone who sends input to Anthropic's products, including the Claude apps, Claude Code and the API. For developers, the sections on computer and network security matter most: writing malware, or helping to break into or attack systems you aren't authorised to test, is prohibited.

Note the word "repeated". Anthropic says it warns users when it believes their prompts violate the policy; for API customers, warnings are tied to ongoing thresholds of violative behaviour across the whole API account. If you think a warning was a mistake, the help center gives an address to email with the details.

## Reason 2: Account creation from an unsupported location
Claude is offered only in certain countries and regions, listed on Anthropic's [supported countries page](https://www.anthropic.com/supported-countries), and the consumer terms require users to follow that policy. To be clear: renting a remote machine or using any particular network does not change which regions Claude supports. Whether your account complies depends on your own circumstances.

## Reason 3: Terms of Service violations
Anthropic's [consumer terms](https://www.anthropic.com/legal/consumer-terms) contain several rules that trip people up in everyday use:

- **No account sharing.** You may not share your login information, API key or account credentials with anyone, or make your account available to anyone else.
- **Age.** Users must be at least 18, or older where local law requires it.
- **No automated access.** Unless you use an API key or have explicit permission, you may not access the services through bots, scripts or other non-human means.
- **No reselling** the services, and no using them to build a competing product.

The terms also say Anthropic may suspend or terminate access at any time without notice.

## What "ordinary use" of a subscription means
The help center's sign-in article adds a line many people miss: subscription plans can only be used by the subscriber, and their included usage is designed for ordinary use of Anthropic's own apps, meaning Claude on the web, desktop and mobile, and Claude Code. Pooling one account among several people, or wiring a personal subscription into high-volume third-party automation, drifts away from that. The sharing problem is covered in [shared vs dedicated Claude accounts](post:shared-vs-dedicated-claude-account).

## An identity check is not a ban
Anthropic is rolling out identity verification for some use cases and routine integrity checks, handled by its partner Persona. It asks for a government-issued photo ID and a live selfie. Seeing that prompt means your account hit a verification step, not that it has been banned.

## Myths worth dropping
- **"A new device or network will fix it."** None of the published reasons are about hardware or connections; they are about how the account is used and whether it complies with the terms.
- **"Bans always come with a warning."** Warnings exist for policy-violating prompts, but the terms allow suspension without notice.
- **"A third party can get me unbanned."** Anthropic only describes its own appeal form.

## If it has already happened
A banned account can usually still sign in to appeal and export data. The full process is in [Claude account suspended? How to appeal and export your data](post:claude-account-suspended-what-to-do).

[[cta:claude]]

## FAQ {faq}
### Will I always get a warning before a ban?
Not necessarily. Anthropic warns on prompts it believes violate the Usage Policy, but its terms allow suspension or termination without notice.
### Does using Claude on a rented Mac look like account sharing?
No. Sharing means letting someone else use your account. Signing in to your own account on a machine you rent, and using it yourself, is the same as signing in on your own laptop.
### How often do appeals succeed?
According to Anthropic's Transparency Hub, 42,000 of 398,000 appeals in January–June 2026 led to the ban being overturned, about one in ten.
