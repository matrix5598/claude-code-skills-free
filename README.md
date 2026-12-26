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

Copy the skills into your Claude Code skills folder:

```bash
git clone https://github.com/matrix5598/claude-code-skills-free.git
mkdir -p ~/.claude/skills && cp -r claude-code-skills-free/skills/* ~/.claude/skills/
```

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
| [`safe-guard`](skills/safe-guard/SKILL.md) | Installs a PreToolUse hook that asks before `rm -rf`, `DROP TABLE`, force-push to main, `terraform destroy` and friends. Tested, stdlib only. |
| [`prove-it`](skills/prove-it/SKILL.md) | No more "should work": runs build, tests and a direct check per claim, then reports a ✅ / ❌ / ❓ table. |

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

## Contributing

Found a case a skill misses? Open an issue or a pull request. Keep skills short, concrete and testable.

## License

MIT. Use them in private and commercial projects.

---

<div align="center">
Made by <a href="https://genzlabs.de/en/">Genzlabs</a> · Apps, websites and Shopify themes, built fast and built right.<br>
⭐ Star the repo if a skill saved you time.
</div>
