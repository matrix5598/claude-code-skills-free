---
name: safe-guard
description: Install a Claude Code PreToolUse hook (macOS, Linux, Windows) that pauses destructive commands (rm -rf on wide paths, DROP/TRUNCATE, force push to main, git reset --hard, cloud destroy/delete, deleting or leaking .env and keys, curl | sh, obfuscated commands) and asks the user first. Use when the user asks to make Claude Code safer, after an agent deleted something, or before letting an agent run unattended.
---

# Safe Guard 2.0

Agents occasionally run a destructive command with full confidence. This skill adds a small, readable safety net using Claude Code hooks. It never weakens existing settings.

## What it pauses (asks for confirmation)
- Recursive deletes (`rm -r`, `Remove-Item -Recurse`, `rd /s`, `rimraf`, `find -delete`, `rsync --delete`) on `/`, `~`, `$HOME`, the project root, `*`, variables, or any path outside the project. Paths are resolved against the working directory, `cd` is followed and symlinks are resolved.
- SQL and data wipes: `DROP`, `TRUNCATE`, `DELETE FROM` without `WHERE`, `FLUSHALL`, `prisma migrate reset`, `dropdb`
- Git: force push or delete of `main`/`master` (also `+main`, `HEAD:main`, `-f` while on main), `reset --hard`, `clean -fd`, `checkout -- .`, `stash clear`, `branch -D main`, history rewrites
- Cloud: `terraform destroy`, `firebase firestore:delete --all-collections`, `gcloud ... delete`, `aws s3 rm --recursive`, `kubectl delete namespace`, `docker volume prune`
- Secrets: deleting, overwriting, moving or sending `.env*`, `*.pem`, `*.key`, SSH keys, `serviceAccount*.json`, `credentials.json` over the network
- Remote or hidden code: `curl | sh`, `bash <(curl ...)`, `base64 -d | sh`, download then run, `eval "$X"`, `iex`, `powershell -enc`
- Shell tricks: quotes or backslashes inside names (`r''m`), `$'\x72m'`, variables or wildcards as command names, aliases, `IFS`, hidden Unicode characters
- Tampering with `.claude/settings*.json` or `.claude/hooks/` (so an agent cannot switch the guard off), `--dangerously-skip-permissions`
- Disk tools: `dd of=/dev/...`, `mkfs`, `diskutil erase`, `Format-Volume`, `diskpart`

If the hook cannot read or understand a command it asks (fail closed).

## Steps
1. Copy `hooks/safe_guard.py` and `hooks/test_safe_guard.py` from this skill folder to `.claude/hooks/` in the project. Do not rewrite them; they are tested (more than 200 must-catch and more than 100 harmless commands).
2. Find the Python command: `python3` on macOS and Linux, `py -3` on Windows (fallback `python`). Check it with `<python> --version`.
3. Register the hook in `.claude/settings.json` under `hooks.PreToolUse` with matcher `Bash|PowerShell|Write|Edit|MultiEdit|NotebookEdit`. Use the matching file from `examples/` (`settings.macos-linux.json`, `settings.windows-gitbash.json` or `settings.windows-powershell.json`). Merge with existing hooks, never replace them. Show the diff and wait for the user's OK before saving.
4. Run `<python> .claude/hooks/test_safe_guard.py` and report the summary line. Then verify the live hook: `echo '{"tool_name":"Bash","tool_input":{"command":"rm -rf ~"}}' | <python> .claude/hooks/safe_guard.py` must print a JSON with `"permissionDecision": "ask"`.
5. Tell the user: how to turn it off (remove the hook entry), that `SAFE_GUARD_MODE=deny` blocks instead of asking for unattended runs, and that it is a safety net, not a sandbox.

## Rules
- Ask, never silently deny, unless the user chose `SAFE_GUARD_MODE=deny`.
- Never edit, weaken or remove the hook to get a command through. If the guard asks, explain the command to the user and let them decide.
- Never suggest `--dangerously-skip-permissions` or `bypassPermissions` as a workaround.
- No network calls, no logging of command contents.
- Do not touch the user's global settings unless they ask; install per project by default.

---
Free skill by [Genzlabs](https://genzlabs.de/en/). More pro skills: https://genzlabs.de/en/skills/
