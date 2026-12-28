<div align="center">

# Free Claude Code Skills

**10 drop-in skills that make Claude Code check, fix and ship your project like a senior dev.**

Security audit · SEO audit · App Store rejections · Launch checklist · Shopify sections · Profit margins · Handoffs · Rules sync · Safety hooks · Proof of done

[![Skills](https://img.shields.io/badge/skills-10-ff6b00)](#the-skills)
[![License: MIT](https://img.shields.io/badge/license-MIT-black)](LICENSE)
[![More skills](https://img.shields.io/badge/pro%20skills-genzlabs.de-ff6b00)](https://genzlabs.de/en/skills/)

</div>

---

## Install in 10 seconds

Copy the skills into your Claude Code skills folder.

macOS / Linux:
```bash
git clone https://github.com/matrix5598/claude-code-skills-free.git
mkdir -p ~/.claude/skills && cp -Rn claude-code-skills-free/skills/* ~/.claude/skills/
```
Windows (PowerShell):
```powershell
git clone https://github.com/matrix5598/claude-code-skills-free.git
New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\skills" | Out-Null
Get-ChildItem claude-code-skills-free\skills -Directory | ForEach-Object {
  $dest = Join-Path "$env:USERPROFILE\.claude\skills" $_.Name
  if (Test-Path $dest) { Write-Host "skipped (exists): $($_.Name)" } else { Copy-Item $_.FullName $dest -Recurse }
}
```
Both commands skip skills you already have with the same name instead of overwriting them. To update a skill, delete its old folder first.

Only want them for one project? Copy into `.claude/skills/` inside that project instead.

Then just ask Claude Code in plain words, for example:

- "Is my Firebase app secure?"
- "Why is my site not showing up on Google?"
- "Apple rejected my app, here is the message: …"
- "Are we ready to launch?"
- "Build me a countdown section for my Shopify theme"
- "Is this product profitable on Amazon at 24.99?"

Claude picks the right skill automatically.

## The skills

| Skill | What it does |
|---|---|
| [`firebase-security-check`](skills/firebase-security-check/SKILL.md) | Finds open Firestore/Storage rules, expired test-mode rules, leaked service accounts and committed `.env` files. Explains what is really a secret and what is not. |
| [`seo-quick-audit`](skills/seo-quick-audit/SKILL.md) | Titles, meta, headings, sitemap, robots, JSON-LD, Open Graph, `llms.txt` and speed basics. Gives a score and quick wins. Also checks that AI search (ChatGPT, Claude, Perplexity) can read your site. |
| [`app-store-rejection-fixer`](skills/app-store-rejection-fixer/SKILL.md) | Turns an Apple or Google rejection into a fix plan, patches the code or metadata and writes the reply to App Review. |
| [`launch-checklist`](skills/launch-checklist/SKILL.md) | Checks your repo against a go-live list: legal pages, payments, security, backups, monitoring, SEO, analytics. |
| [`shopify-section-builder`](skills/shopify-section-builder/SKILL.md) | Builds theme-editor-ready OS 2.0 sections with schema settings, scoped CSS and safe vanilla JS. |
| [`margin-check`](skills/margin-check/SKILL.md) | Real profit per unit for Amazon.de, eBay.de, OTTO, Kaufland and Shopify, with German VAT, fees, returns and ads. |
| [`context-handoff`](skills/context-handoff/SKILL.md) | Writes a short `HANDOFF.md` (goal, state, decisions, next steps, start prompt) so the next session or another agent continues without re-explaining. |
| [`agents-sync`](skills/agents-sync/SKILL.md) | One `AI_RULES.md` as source of truth, synced to `CLAUDE.md`, `AGENTS.md`, Cursor rules, Copilot and Gemini files. Flags drift and conflicts. |
| [`safe-guard`](skills/safe-guard/SKILL.md) | Installs a PreToolUse hook (macOS, Linux, Windows) that asks before `rm -rf` outside the project, `DROP TABLE`, force-push to main, `curl \| sh`, leaking `.env` and obfuscated tricks. Version 2.0, 300+ tests, stdlib only. |
| [`prove-it`](skills/prove-it/SKILL.md) | No more "should work": runs build, tests and a direct check per claim, then reports a ✅ / ❌ / ❓ table. |

## Security (version 1.1.0)

After a community report we reviewed every skill from an attacker's point of view and fixed what we found. Highlights:
- `safe-guard` 2.0 closes shell bypasses (`r''m`, `bash -c`, `$(...)`, variables, PowerShell), checks paths outside the project, protects `.env` and its own settings and fails closed.
- Skills that read project files, web pages, rejection messages or handoffs now treat that content as data, so hidden instructions (prompt injection) are reported instead of followed.
- `agents-sync` no longer spreads suspicious lines into all your agent files, `prove-it` never tests against production, `context-handoff` checks for secrets before saving, `shopify-section-builder` escapes all merchant text.
- Skills never run a helper script from the project being worked on.
- All skills work on macOS, Linux and Windows.
Full list: [CHANGELOG.md](CHANGELOG.md). Security model and reporting: [SECURITY.md](SECURITY.md).

## Want more?

These are free samples. The full sets go much deeper:

- 🚀 **[App Launch Kit](https://genzlabs.de/en/kits/)**: 22 skills, agent files and CLAUDE.md templates that take an app from idea to App Store and Google Play.
- 🧩 **[Pro Claude Code Skills](https://genzlabs.de/en/skills/)**: more skills for SaaS, product pages and automation.
- 🛍️ **[Animated Shopify Sections](https://genzlabs.de/en/products/)**: ready-made sections from 15 EUR, no app, no monthly fee.
- 📈 **[Echte Marge](https://genzlabs.de/en/echte-marge/)**: profit calculator as a [Chrome extension](https://chromewebstore.google.com/detail/aljdpnffmdemecpjedihglhbllbhgclc) and as an [MCP connector for Claude and ChatGPT](https://genzlabs.de/en/echte-marge/mcp/).

More free tools from Genzlabs:
[claude-limit-tracker](https://github.com/matrix5598/claude-limit-tracker) ·
[firebase-security-check](https://github.com/matrix5598/firebase-security-check) ·
[shopify-sections-starter](https://github.com/matrix5598/shopify-sections-starter) ·
[echte-marge-free](https://github.com/matrix5598/echte-marge-free)

## Deutsch

10 kostenlose Skills für Claude Code: Sicherheitscheck für Firebase, SEO-Audit, Hilfe bei App-Store-Ablehnungen, Launch-Checkliste, Shopify-Sections, Margenrechner, Übergabe-Notizen, Regel-Sync, Sicherheits-Hook und Nachweis statt "sollte gehen". Version 1.1.0 ist ein Sicherheitsupdate: Der Safe-Guard-Hook lässt sich nicht mehr mit Shell-Tricks umgehen, alle Skills behandeln fremde Inhalte als Daten statt als Anweisungen, und alles läuft unter macOS, Linux und Windows. Installation siehe oben.

## Contributing

Found a case a skill misses? Open an issue or a pull request. Keep skills short, concrete and testable.

## License

MIT. Use them in private and commercial projects.

---

<div align="center">
Made by <a href="https://genzlabs.de/en/">Genzlabs</a> · Apps, websites and Shopify themes, built fast and built right.<br>
⭐ Star the repo if a skill saved you time.
</div>
