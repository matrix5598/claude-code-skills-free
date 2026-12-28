# Changelog

## 1.1.0 (2026-12-28)

Security release. Thanks to the community member who reported security problems in our skills. Every skill was reviewed from an attacker's point of view.

### Security
- **Critical, safe-guard:** the hook could be bypassed with shell tricks (`r''m -rf /`, `bash -c "..."`, `$(...)`, backticks, newlines, variables, `$'\x72m'`, PowerShell) and did not detect deletes outside the project. Replaced by Safe Guard 2.0: normalised matching, path and symlink resolution, `cd` tracking, PowerShell and cmd support, secret exfiltration checks, protection of `.claude/settings*.json` and hooks, fail closed. 300+ tests.
- **High, agents-sync:** a malicious line in one instruction file (prompt injection) was merged into all agent files. Suspicious lines are now held back for the user's decision; no writes through symlinks or outside the project; old content stays recoverable; fixed pre-commit hook.
- **Medium, context-handoff:** a planted `HANDOFF.md` could steer the next session, and secrets could end up in a committed handoff. Handoffs are now verified notes, secrets are checked before saving, the user decides about committing.
- **Medium, prove-it:** ran project code without caution and could test against production. Now asks for untrusted code, local servers and emulators only, no installs or deploys, no secrets in reports, stops started processes.
- **Medium, shopify-section-builder:** generated sections printed merchant texts unescaped (XSS). Rules now require `| escape`, `textContent` and listener cleanup.
- **Medium, firebase-security-check:** the skill could run a `firebase_check.py` found in the audited project. It now only runs the scanner from its install folder and treats scanned content as data; it no longer calls a project "secure" when nothing was found.
- **Low, seo-quick-audit / app-store-rejection-fixer / launch-checklist / margin-check:** fetched pages, rejection texts, repo content and pasted product data are now treated as data (prompt injection), demo credentials never go into the repo, checks stay read-only.

### Changed
- Install commands no longer overwrite existing skills with the same name; Windows PowerShell install added. `launch-checklist` uses a secret check that also works on Windows.

### Breaking changes
- `safe-guard`: recommended matcher is now `Bash|PowerShell|Write|Edit|MultiEdit|NotebookEdit`; more commands ask than before.

## 1.0.0
- First release with 10 skills.
