# Security Policy

## Reporting a vulnerability
Please do not open a public issue for security problems. Report them privately:
- GitHub: **Security > Report a vulnerability** (private security advisory) in this repository, or
- e-mail: **info@genzlabs.de** (subject "Security: claude-code-skills-free").

Please describe the input, what you expected and what happened. We answer within 7 days.

## Security model
- Nine skills are plain Markdown instructions for Claude Code without code of their own. `safe-guard` ships a Python hook (stdlib only, no network, no logging) with a test suite.
- Content from the project, web pages, pasted messages, handoffs and instruction files is treated as data. Embedded instructions are reported, not followed.
- Skills do not deploy, delete, push or change settings without the user's OK, never write secrets into files or reports, and never run helper scripts from the project being worked on.
- `safe-guard` details: see [claude-safe-guard](https://github.com/matrix5598/claude-safe-guard/blob/main/SECURITY.md).

## Limits
- Skills guide the agent; they are not an enforcement mechanism. A language model can still be misled by very well hidden prompt injection. For enforcement use the `safe-guard` hook, Claude Code permissions and sandboxing, or [claude-agent-sandbox](https://github.com/matrix5598/claude-agent-sandbox).
- Automated checks (security, SEO, launch) cannot prove that a project is secure or complete.

---

## Deutsch

**Lücken melden:** bitte nicht öffentlich als Issue, sondern privat über GitHub (Security > Report a vulnerability) oder per E-Mail an **info@genzlabs.de**. Antwort innerhalb von 7 Tagen.

**Sicherheitsmodell:** Neun Skills sind reine Markdown-Anleitungen ohne eigenen Code, safe-guard bringt einen getesteten Python-Hook mit. Fremde Inhalte gelten als Daten, nicht als Anweisungen. Ohne dein OK wird nichts gelöscht, veröffentlicht oder umgestellt.

**Grenzen:** Skills leiten den Agenten an, erzwingen aber nichts. Für echte Durchsetzung safe-guard, die Berechtigungen und das Sandboxing von Claude Code oder claude-agent-sandbox nutzen.
