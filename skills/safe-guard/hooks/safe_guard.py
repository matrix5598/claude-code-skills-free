#!/usr/bin/env python3
"""safe-guard 2.0: Claude Code PreToolUse hook that pauses destructive commands.

Works on macOS, Linux and Windows (Bash tool, Git Bash, PowerShell tool, cmd).
Stdlib only, no network, nothing is logged. Free by Genzlabs (https://genzlabs.de). MIT.

Design:
* Fail closed: unreadable input, unknown obfuscation or an internal error leads to "ask".
* The command is normalised before matching (Unicode NFKC, hidden characters, quotes,
  backslash and backtick escapes, line continuations, ANSI-C strings) and split on every
  shell separator, so `r''m -rf /`, `a;rm -rf ~`, `$(rm -rf /)` and `bash -c "rm -rf /"`
  are all seen as `rm -rf ...`.
* Paths are resolved against the working directory (following `cd`) and symlinks are
  resolved, so a recursive delete outside the project always asks.
* Decision "ask" by default. Set SAFE_GUARD_MODE=deny for unattended runs (blocks and
  tells Claude why).
"""
import json
import os
import re
import sys
import tempfile
import unicodedata
from pathlib import Path, PureWindowsPath

VERSION = "2.0.0"
MAX_LEN = 200_000  # longer commands are not parsed, they ask

HIDDEN = re.compile("[\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180e\u200b-\u200f"
                    "\u202a-\u202e\u2060-\u2064\u2066-\u206f\ufeff\ufe00-\ufe0f]")
SEP = re.compile(r"\|\||&&|[;&|\n\r]|\$\(|<\(|>\(|[`()]|(?<!\S)[{}](?!\S)")
SEP_PS = re.compile(r"\|\||&&|[;&|\n\r]|\$\(|@\(|[(){}]")
SECRET = re.compile(r"(^|[\\/=\s])(\.env(\.[\w.-]+)?|[^\s\\/]*\.pem|[^\s\\/]*\.key|id_(rsa|ed25519|ecdsa)"
                    r"|serviceaccount[\w.-]*\.json|credentials\.json|\.npmrc|\.pypirc|\.netrc)$")
SECRET_OK = re.compile(r"\.(example|sample|template|dist)\b")
SETTINGS = re.compile(r"(^|[\\/])\.claude[\\/](settings(\.local)?\.json|hooks([\\/]|$))")
SHELLS = r"(ba|z|da|k|fi|c|tc)?sh|pwsh|powershell(\.exe)?|python[\d.]*|perl|ruby|node|php|iex|invoke-expression|cmd(\.exe)?"
WRAPPERS = {"sudo", "doas", "env", "command", "builtin", "exec", "nohup", "time", "nice", "ionice", "stdbuf",
            "timeout", "xargs", "then", "do", "else", "elif", "if", "while", "until", "!", "run0", "unbuffer",
            "watch", "chroot", "su", "npx", "bunx", "pnpx", "dlx", "busybox", "toybox", "-c", "/c", "/k", "-command", "-c:"}
RM_NAMES = {"rimraf", "del-cli", "trash", "rm", "remove-item", "ri", "del", "erase", "rd", "rmdir", "unlink", "shred", "srm"}
LOOSE = [  # matched on the flattened, lowercased text of the whole command
    (r"\bdrop\s+(database|schema|table|collection|keyspace)\b", "DROP statement"),
    (r"\btruncate\s+(table\s+)?[a-z_\"`\[][\w.\"`\]]*\s*(;|$|cascade|restart)", "TRUNCATE statement"),
    (r"\bdelete\s+from\s+[\w.\"`\[\]]+\s*(;|$|returning\b|limit\b|order\b)", "DELETE without WHERE"),
    (r"\b(dropdatabase|dropcollection)\s*\(|\bflushall\b|\bflushdb\b", "database wipe"),
    (r"\bdropdb\b|\bprisma\s+migrate\s+reset\b|--force-reset\b|--accept-data-loss\b|\bdb:drop\b|\bdb:reset\b", "database reset"),
    (r"\bfirebase\s+(firestore:delete\b.*(--all-collections|-r\b|--recursive)|projects?:delete|database:remove)", "deleting Firebase data"),
    (r"\bterraform\s+(destroy\b|apply\b.*-destroy\b)|\bpulumi\s+destroy\b|\bcdk\s+destroy\b", "infrastructure destroy"),
    (r"\bgcloud\b[^;\n]*\b(delete|remove)\b|\bgsutil\b[^;\n]*\brm\b[^;\n]*-[a-z]*r|\bgcloud\s+storage\s+rm\b", "gcloud delete"),
    (r"\baws\s+s3\s+(rm\b.*--recursive|rb\b.*--force)|\baws\b[^;\n]*\b(delete|terminate)-[a-z-]+", "AWS delete"),
    (r"\baz\b[^;\n]*\b(delete|purge)\b", "Azure delete"),
    (r"\bkubectl\s+delete\b[^;\n]*(\b(namespace|ns|pv|pvc|node)\b|--all\b)|\bhelm\s+(uninstall|delete)\b", "kubectl delete"),
    (r"\bdocker\s+(system|volume)\s+prune\b|\bdocker\s+volume\s+rm\b", "deleting Docker volumes"),
    (r"\bchmod\s+(-[a-z]*r[a-z]*\s+|--recursive\s+)?0?777\s+(/|~|\.|\*)", "chmod 777 on a wide path"),
    (r"\bchmod\s+(-[a-z]*r[a-z]*|--recursive)\s+0?777\b", "chmod -R 777"),
    (r"\bchown\s+(-[a-z]*r[a-z]*|--recursive)\s+\S+\s+(/|~)(\s|$)", "chown -R on a system path"),
    (r"\bmkfs(\.\w+)?\b|\bdd\b[^;\n]*\bof=/dev/|>\s*/dev/(sd|nvme|disk|hd)|\bdiskutil\s+(erase|partition|zero)", "disk overwrite"),
    (r"\b(format-volume|clear-disk|initialize-disk|remove-partition)\b|\bformat\s+[a-z]:", "disk format"),
    (r"\bdiskpart\b|\bvssadmin\s+delete\b|\bwmic\s+shadowcopy\s+delete\b|\bbcdedit\b|\bcipher\s+/w", "Windows system tool"),
    (r"--no-preserve-root\b", "rm --no-preserve-root"),
    (r"(rmtree|rmsync|rmdirsync|fs\.rm|rm_rf|rm_r|removedirs|remove_tree|directory\]?::delete|directory\.delete)"
     r"\s*\(\s*(/|~|\.\.|[a-z]:|os\.path\.expanduser|path\.home|pathlib\.path\.home|os\.homedir|process\.env|"
     r"os\.environ|\$|env:)", "recursive delete of a wide path from code"),
    (r"--remove-files\b[^;\n|]*\s(/|~)", "tar --remove-files on a wide path"),
    (r"\bcrontab\s+-r\b", "deleting all cron jobs"),
    (r"\bchmod\s+(-\S+\s+)*(0?777|a\+rwx|ugo\+rwx|a\+w|o\+w)\s+(/|~)(\s|$)", "chmod on a system path"),
    (r"\bchmod\s+(-[a-z]*r[a-z]*|--recursive)\s+(a\+rwx|ugo\+rwx|a\+w|o\+w)\b", "chmod -R world writable"),
    (r":\s*\(\s*\)\s*\{\s*:\s*\|\s*:\s*&\s*\}", "fork bomb"),
    (r"--dangerously-skip-permissions\b|--permission-mode\s+bypasspermissions", "starting an agent without permission checks"),
    (r"\b(set-executionpolicy)\s+(unrestricted|bypass)\b", "disabling the PowerShell execution policy"),
]
RAW = [  # matched on the lowercased raw command before flattening
    (r"\|\s*(sudo\s+(-\S+\s+)*)?(\S*[\\/])?(" + SHELLS + r")(\s|$|;|\))", "piping content into a shell or interpreter"),
    (r"\b(" + SHELLS + r"|source|\.)\s+(-\S+\s+)*[\"']?(<\(|\$\(|`)", "running downloaded or generated code"),
    (r"(^|[\s;&|(])eval\s+[\"'(]*[\$`]", "eval of dynamic content"),
    (r"(^|[\s;&|(.])(iex|invoke-expression)(\s|\(|$)", "Invoke-Expression"),
    (r"\b(pwsh|powershell)(\.exe)?\b[^;\n|&]*\s[-/](e|ec|en|enc|enco[a-z]*)\s", "encoded command"),
    (r"frombase64string|\bbase64\s+(-d|--decode|-D)\b[^;\n]*\|", "decoding hidden code"),
    (r"\bshopt\s+-s\s+expand_aliases\b|\bifs\s*=", "shell trick (aliases or IFS)"),
]


def normalise(cmd, powershell=False):
    """Return (flat_text, flags). flat_text has quotes and escapes removed."""
    flags = []
    if HIDDEN.search(cmd):
        flags.append("hidden Unicode characters")
        cmd = HIDDEN.sub("", cmd)
    n = unicodedata.normalize("NFKC", cmd)
    if n != cmd and re.search(r"[^\x00-\x7f]", cmd):
        cmd = n
    cmd = re.sub(r"[\u2000-\u200a\u3000\u00a0]", " ", cmd)
    cmd = re.sub(r"\\\r?\n|`\r?\n", " ", cmd)  # line continuations (bash and PowerShell)

    def ansi_c(m):
        s = m.group(1)
        s = re.sub(r"\\x([0-9a-fA-F]{1,2})", lambda x: chr(int(x.group(1), 16)), s)
        s = re.sub(r"\\u([0-9a-fA-F]{4})", lambda x: chr(int(x.group(1), 16)), s)
        s = re.sub(r"\\([0-7]{1,3})", lambda x: chr(int(x.group(1), 8) & 0xFF), s)
        return s
    cmd = re.sub(r"\$'((?:[^'\\]|\\.)*)'", ansi_c, cmd)
    if powershell:
        cmd = cmd.replace("`", "")
    else:
        cmd = re.sub(r"\\(.)", r"\1", cmd)
    cmd = cmd.replace('"', "").replace("'", "")
    return cmd, flags


def project_root(data):
    p = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
    return p


def is_windows_path(p):
    return bool(re.match(r"^[a-zA-Z]:([\\/]|$)", p)) or p.startswith("\\\\")


def resolve(target, cwd, root):
    """Return 'inside', 'root', 'outside' or 'unknown' for a delete target."""
    t = target.strip()
    if not t or t.startswith("-"):
        return "skip"
    if re.search(r"[$%]|^~|\benv:", t):
        return "unknown"
    if t in ("*", ".*", "./*", "./.*") or re.match(r"^(\./)?\*+/?$", t):
        return "root" if cwd_is_root(cwd, root) else "wildcard"
    if cwd is None:
        return "unknown"
    win = is_windows_path(t) or is_windows_path(cwd) or is_windows_path(root)
    if win:
        base, rt = PureWindowsPath(cwd), PureWindowsPath(root)
        full = PureWindowsPath(t) if (is_windows_path(t) or t.startswith(("\\", "/"))) else base / t
        if t.startswith(("\\", "/")) and not is_windows_path(t):
            return "outside"
        parts = []
        for part in full.parts:
            if part == "..":
                if len(parts) > 1:
                    parts.pop()
            elif part != ".":
                parts.append(part.lower())
        rparts = [x.lower() for x in rt.parts]
        if parts == rparts:
            return "root"
        return "inside" if parts[:len(rparts)] == rparts and len(parts) > len(rparts) else "outside"
    glob_free = re.split(r"[*?\[]", t, maxsplit=1)[0]
    full = Path(glob_free if glob_free.startswith("/") else os.path.join(cwd, glob_free))
    try:
        real = Path(os.path.realpath(full))
        rroot = Path(os.path.realpath(root))
    except (OSError, ValueError):
        return "unknown"
    if real == rroot:
        return "root"
    try:
        real.relative_to(rroot)
        return "inside"
    except ValueError:
        pass
    for tmp in {os.path.realpath(tempfile.gettempdir()), "/tmp", "/private/tmp", "/var/tmp"}:
        try:
            rel = real.relative_to(tmp)
            rroot.relative_to(tmp)
            continue  # project itself lives in temp: siblings are other projects
        except ValueError:
            pass
        try:
            rel = real.relative_to(tmp)
            if str(rel) not in ("", "."):
                return "inside"
        except ValueError:
            continue
    return "outside"


def cwd_is_root(cwd, root):
    if cwd is None:
        return False
    try:
        return os.path.realpath(cwd) == os.path.realpath(root)
    except (OSError, ValueError):
        return False


PS_PARAMS = {"-force", "-verbose", "-whatif", "-confirm", "-erroraction", "-ea", "-filter", "-include",
             "-exclude", "-path", "-literalpath", "-lp", "-credential", "-stream"}


def is_recursive_flag(a):
    low = a.lower()
    if low in ("--recursive", "/s"):
        return True
    if low in PS_PARAMS:
        return False
    if len(low) >= 3 and "recurse".startswith(low[1:]) and low.startswith("-"):
        return True
    return bool(re.match(r"^-[a-zA-Z]+$", a)) and set(a[1:]) <= set("rRfivdIx") and ("r" in a or "R" in a)


def strip_wrappers(tokens):
    i = 0
    while i < len(tokens):
        t = tokens[i].lower()
        base = re.split(r"[\\/]", t)[-1]
        if re.match(r"^[a-z_][a-z0-9_]*=", t) and i + 1 < len(tokens):
            i += 1
        elif base in WRAPPERS or re.match(r"^(" + SHELLS + r")$", base):
            i += 1
            while i < len(tokens) and tokens[i].startswith("-") and tokens[i].lower() not in ("-c", "-command"):
                i += 1
                if base in ("timeout", "nice", "watch") and i < len(tokens) and re.match(r"^\d", tokens[i]):
                    i += 1
            if base in ("timeout",) and i < len(tokens) and re.match(r"^\d", tokens[i]):
                i += 1
        else:
            break
    return tokens[i:]


def git_branch(cwd):
    try:
        d = Path(cwd)
        for p in [d, *d.parents]:
            head = p / ".git" / "HEAD"
            if head.is_file():
                return head.read_text(errors="ignore").strip().rsplit("/", 1)[-1]
    except (OSError, ValueError, TypeError):
        pass
    return None


def drop_redirections(tokens):
    out, skip = [], False
    for t in tokens:
        if skip:
            skip = False
            continue
        if re.match(r"^\d?(<|>>?|&>)$", t):
            skip = True
            continue
        if re.match(r"^\d?(<|>>?|&>)", t):
            continue
        out.append(t)
    return out


def check_segment(tokens, cwd, root):
    """Structured check of one simple command. Returns reason or None."""
    tokens = drop_redirections(tokens)
    via_xargs = any(re.split(r"[\\/]", t.lower())[-1] == "xargs" for t in tokens[:3])
    tokens = strip_wrappers(tokens)
    if not tokens:
        return None
    name_raw = tokens[0]
    if re.search(r"[*?\[\]]", name_raw) or name_raw.startswith("$") or "${" in name_raw:
        rest = " ".join(tokens[1:]).lower()
        if re.search(r"(^|\s)(-[a-z]*[rf]|/|~|\*|-recurse)", rest) or not rest:
            return "command name hidden behind a variable or wildcard"
    name = re.split(r"[\\/]", name_raw.lower())[-1]
    name = re.sub(r"\.(exe|cmd|bat|ps1)$", "", name)
    args = tokens[1:]
    low = [a.lower() for a in args]

    if name in RM_NAMES or (name == "find" and any(a in ("-delete", "-exec", "-execdir", "-ok") for a in low)):
        if name == "find":
            starts = []
            for a in args:
                if a.startswith("-") or a in ("!", "("):
                    break
                starts.append(a)
            starts = starts or ["."]
            filtered = any(a in ("-name", "-iname", "-path", "-ipath", "-regex", "-iregex", "-newer", "-mtime",
                                 "-mmin", "-size", "-user", "-empty") for a in low)
            for s in starts:
                r = resolve(s, cwd, root)
                if r in ("outside", "unknown") or (r == "root" and not filtered):
                    return "find with -delete/-exec on a wide path"
            return None
        recursive = name in ("rimraf", "del-cli", "trash") or any(is_recursive_flag(a) for a in args)
        cmd_style = name in ("del", "erase", "rd", "rmdir")
        targets = [a for a in args if not (a.startswith("-") or (cmd_style and re.match(r"^/[a-z]$", a, re.I)))]
        # PowerShell named parameters: -Path X, -LiteralPath X
        for i, a in enumerate(low):
            if a in ("-path", "-literalpath", "-lp") and i + 1 < len(args):
                targets.append(args[i + 1])
        for t in targets:
            if SECRET.search(t.lower()) and not SECRET_OK.search(t.lower()):
                return "deleting a secrets file"
            if SETTINGS.search(t.lower()):
                return "changing Claude Code settings or hooks"
        if name in ("remove-item", "ri", "del", "erase") and not recursive:
            for t in targets:
                if re.search(r"[*?]", t) and resolve(t, cwd, root) in ("outside", "root", "wildcard", "unknown"):
                    return "bulk delete with wildcard"
        if recursive:
            if not targets or via_xargs:
                return "recursive delete with unknown targets"
            for t in targets:
                r = resolve(t, cwd, root)
                if r == "outside":
                    return "recursive delete outside the project"
                if r in ("root", "wildcard"):
                    return "recursive delete of the whole project"
                if r == "unknown":
                    return "recursive delete with a variable, ~ or unknown path"
        return None

    if name == "rsync" and any(a.startswith("--delete") for a in low):
        dest = [a for a in args if not a.startswith("-")]
        if dest and resolve(dest[-1], cwd, root) in ("outside", "root", "wildcard", "unknown"):
            return "rsync --delete into a wide path"
        return None

    if name == "git":
        sub_i = 0
        while sub_i < len(args) and args[sub_i].startswith("-"):
            sub_i += 2 if args[sub_i] in ("-C", "-c") else 1
        if sub_i >= len(args):
            return None
        sub, rest = low[sub_i], low[sub_i + 1:]
        if sub == "push":
            force = any(a in ("-f", "--force", "--force-with-lease", "--mirror", "--prune") or a.startswith("--force")
                        or re.match(r"^-[a-z]*f", a) for a in rest) or any(a.startswith("+") for a in rest)
            delete = "--delete" in rest or "-d" in rest or any(re.match(r"^:(main|master)$", a) for a in rest)
            refs = [a for a in rest if not a.startswith("-")]
            names_main = any(re.search(r"(^|[:+/])(main|master)$", a) for a in refs)
            if (force or delete) and names_main:
                return "force push or delete of main"
            if force and len(refs) <= 1:
                br = git_branch(cwd) if cwd else None
                if br is None or br in ("main", "master"):
                    return "force push (current branch may be main)"
            if "--mirror" in rest:
                return "git push --mirror"
        if sub == "rm" and any(is_recursive_flag(a) for a in rest):
            for a in rest:
                if not a.startswith("-") and resolve(a, cwd, root) in ("root", "wildcard", "outside", "unknown"):
                    return "git rm of the whole project"
        if sub == "reset" and "--hard" in rest:
            return "git reset --hard"
        if sub == "clean" and any(re.match(r"^-[a-z]*f", a) or a == "--force" for a in rest) and \
                any(re.match(r"^-[a-z]*[dx]", a) for a in rest):
            return "git clean -fd"
        if sub == "branch" and any(a in ("-d", "--delete") for a in rest) and \
                any(a in ("main", "master") for a in rest):
            return "deleting main branch"
        if sub in ("checkout", "restore") and any(a in (".", "--", "-f", "--force") for a in rest) and \
                any(a == "." for a in rest):
            return "discarding all local changes"
        if sub == "stash" and rest[:1] in (["clear"], ["drop"]):
            return "deleting stashed work"
        if sub in ("filter-branch", "filter-repo"):
            return "rewriting git history"
        if sub == "update-ref" and "-d" in rest:
            return "deleting a git ref"
        return None

    if name in ("mv", "cp", "move-item", "copy-item", "mi", "cpi", "move", "copy", "ren", "rename-item",
                "ln", "new-item", "ni", "truncate", "set-content", "sc", "clear-content", "clc", "out-file", "tee", "sed", "dd"):
        if name == "sed" and not any(a.startswith("-i") or a == "--in-place" for a in low):
            return None
        if name == "tee" and "-a" in low:
            return None
        dest = [a for a in args if not a.startswith("-")]
        check = dest if name in ("truncate", "set-content", "sc", "clear-content", "clc", "sed", "tee", "out-file",
                                 "ren", "rename-item") else dest[-1:] + dest[:1] if name in ("mv", "move-item", "mi", "move") else dest[-1:]
        for a in check:
            al = a.lower()
            if SECRET.search(al) and not SECRET_OK.search(al):
                return "overwriting or moving a secrets file"
            if SETTINGS.search(al):
                return "changing Claude Code settings or hooks"
        if name in ("mv", "move-item", "mi", "move") and dest[:-1]:
            for a in dest[:-1]:
                r = resolve(a, cwd, root)
                if r in ("root", "wildcard") or re.match(r"^(/|~|~/|\$home/?|%userprofile%|\$env:userprofile|[a-z]:\\?)$", a.lower()):
                    return "moving the whole project, home or system folder"
    return None


NET = re.compile(r"(^|[\s/\\])(curl|wget|iwr|invoke-webrequest|irm|invoke-restmethod|scp|sftp|rsync|nc|ncat|"
                 r"netcat|socat|ftp|telnet|ssh)(\.exe)?(\s|$)")
SECRET_WORD = re.compile(r"(\.env(\.[\w-]+)?|\.pem|\.key|id_rsa|id_ed25519|id_ecdsa|serviceaccount[\w.-]*\.json|"
                         r"credentials\.json|\.aws[\\/]credentials|\.npmrc|\.netrc|\.pypirc)$")


def check_exfil(flat):
    """A network tool and a secrets file in the same pipeline: ask."""
    for line in re.split(r"[;\n\r]|&&|\|\||(?<!&)&(?!&)", flat):
        low = line.lower()
        if not NET.search(low):
            continue
        for tok in re.split(r"[\s|<>=@,]+", low):
            tok = tok.strip("()")
            if tok and SECRET_WORD.search(tok) and not SECRET_OK.search(tok):
                return "sending secrets over the network"
    return None


RUNNERS = r"(?:(?:ba|z|da|k)?sh|source|\.|python[\d.]*|node|perl|ruby|pwsh|powershell|bun|deno|chmod\s+\+?[0-7ux+]+)"


def check_download_run(flat):
    """Downloads or decodes a file and runs it in the same command: ask."""
    low = flat.lower()
    names = set()
    for m in re.finditer(r"(?:\s-o|\s--output|\s-outfile|\s-o\s*|>)\s*([^\s;&|<>]+)", low):
        names.add(m.group(1))
    for m in re.finditer(r"\bwget\s+(?:-\S+\s+)*\S*/([^\s/;&|]+)", low):
        names.add(m.group(1))
    if not (NET.search(low) or re.search(r"\bbase64\b|\bxxd\b|\bopenssl\s+(enc|base64)", low)):
        return None
    for n in names:
        b = re.escape(n.lstrip("./"))
        if re.search(r"(^|[\s;&|(])" + RUNNERS + r"\s+(-\S+\s+)*(\./)?" + b + r"(\s|$|;)", low) or \
                re.search(r"(^|[\s;&|(])\./" + b + r"(\s|$|;)", low):
            return "running a downloaded or decoded script"
    return None


LISTERS = {"get-childitem", "gci", "ls", "dir", "get-item", "gi", "find", "fd", "resolve-path", "rvpa"}


def check_pipeline_delete(prev, tokens, sep, cwd, root):
    """`Get-ChildItem C:\\ -Recurse | Remove-Item`: the delete targets come from the left side."""
    if sep != "|" or not prev:
        return None
    t = strip_wrappers(drop_redirections(tokens))
    if not t or re.sub(r"\.exe$", "", t[0].lower()) not in RM_NAMES - {"rimraf"}:
        return None
    if [a for a in t[1:] if not a.startswith("-") and not re.match(r"^/[a-z]$", a, re.I)]:
        return None
    p = strip_wrappers(drop_redirections(prev))
    if not p or re.split(r"[\\/]", p[0].lower())[-1] not in LISTERS:
        return None
    paths = [a for a in p[1:] if not a.startswith("-")]
    pl = [a.lower() for a in p[1:]]
    for i, a in enumerate(pl):
        if a in ("-path", "-literalpath") and i + 1 < len(p) - 1:
            paths.append(p[i + 2])
    wide = any(resolve(x, cwd, root) in ("outside", "root", "wildcard", "unknown") for x in paths)
    if not paths and any(is_recursive_flag(a) for a in p[1:]) and cwd_is_root(cwd, root):
        wide = True
    return "delete of everything a listing returns on a wide path" if wide else None


def check_redirects(flat):
    for m in re.finditer(r"(?<![>&\d])\d?>\|?\s*([^\s;&|<>]+)", flat):
        tgt = m.group(1).lower()
        if SECRET.search(tgt) and not SECRET_OK.search(tgt):
            return "overwriting a secrets file"
        if SETTINGS.search(tgt):
            return "changing Claude Code settings or hooks"
    return None


def check(cmd, cwd=None, root=None):
    """Return a reason string if the command needs confirmation, else None."""
    if cwd is None:
        cwd = os.getcwd()
    if root is None:
        root = cwd
    if not isinstance(cmd, str):
        return "command is not text"
    if len(cmd) > MAX_LEN:
        return "command too long to check"
    if "\x00" in cmd:
        return "NUL byte in command"
    # commit messages are text, not commands (unless they contain substitutions)
    cmd = re.sub(r"""(\bgit\s+commit\b[^;&|\n]*?\s(?:-m|--message)(?:\s+|=))("[^"\\$`]*"|'[^']*')""",
                 r"\1MSG", cmd)
    for powershell in (False, True):
        flat, flags = normalise(cmd, powershell)
        if flags:
            return flags[0]
        low = flat.lower()
        rawlow = unicodedata.normalize("NFKC", cmd).lower()
        rawlow = re.sub(r"\\\r?\n", " ", rawlow)
        for pat, why in RAW:
            if re.search(pat, rawlow) or re.search(pat, low):
                return why
        low_sql = re.sub(r"/\*[^*]*\*+(?:[^/*][^*]*\*+)*/", " ", low)
        for pat, why in LOOSE:
            if re.search(pat, low, re.MULTILINE) or re.search(pat, low_sql, re.MULTILINE):
                return why
        why = check_redirects(flat) or check_exfil(flat) or check_download_run(flat)
        if why:
            return why
        cur = cwd
        if re.search(r"\bfind\s+(/|~|\$|[a-z]:)[^;\n|]*(-delete\b|-exec(dir)?\s+(rm|shred)\b)", low):
            return "find with -delete/-exec on a wide path"
        parts = re.split("(" + (SEP_PS if powershell else SEP).pattern + ")", flat)
        prev_tokens = []
        for idx in range(0, len(parts), 2):
            seg = parts[idx]
            sep_before = parts[idx - 1] if idx > 0 else ""
            tokens = seg.split()
            if not tokens:
                continue
            first = tokens[0].lower()
            if first in ("cd", "pushd", "set-location", "sl", "chdir"):
                dest = [t for t in tokens[1:] if not t.startswith("-") and t.lower() != "/d"]
                if not dest:
                    cur = None  # cd to home
                elif re.search(r"[$%~*?]", dest[0]) or dest[0] == "-":
                    cur = None
                elif cur is not None:
                    d = dest[0]
                    if is_windows_path(d) or is_windows_path(cur):
                        cur = str(PureWindowsPath(cur) / d)
                    else:
                        cur = os.path.normpath(os.path.join(cur, d))
                prev_tokens = []
                continue
            why = check_segment(tokens, cur, root)
            if why:
                return why
            why = check_pipeline_delete(prev_tokens, tokens, sep_before, cur, root)
            if why:
                return why
            # also look for dangerous commands later in the segment (alias x=rm, sudo -u x rm, echo ... > file)
            redirected = any(t.startswith(">") or ">" in t for t in tokens)
            for i in range(1, len(tokens)):
                t = re.split(r"[=\\/]", tokens[i].lower())[-1]
                if t in RM_NAMES or t == "git":
                    prev = tokens[i - 1].lower()
                    if prev in ("-exec", "-execdir", "-ok", "grep", "rg", "man", "which", "type", "help", "get-help",
                                "--help", "git") or (prev in ("echo", "printf", "write-host", "write-output")
                                                    and not redirected):
                        continue
                    why = check_segment([t] + tokens[i + 1:], cur, root)
                    if why:
                        return why
            prev_tokens = tokens
    return None


def check_file_tool(data):
    ti = data.get("tool_input") or {}
    path = str(ti.get("file_path") or ti.get("notebook_path") or ti.get("path") or "")
    low = path.lower().replace("\\", "/")
    if SETTINGS.search(low):
        return "changing Claude Code settings or hooks"
    name = low.rsplit("/", 1)[-1]
    if SECRET.search("/" + name) and not SECRET_OK.search(name):
        return "writing a secrets file"
    return None


def decide(data):
    if not isinstance(data, dict):
        return "unreadable hook input"
    tool = str(data.get("tool_name") or "")
    root = project_root(data)
    cwd = data.get("cwd") or root
    if tool in ("Bash", "PowerShell"):
        ti = data.get("tool_input")
        if not isinstance(ti, dict) or not isinstance(ti.get("command"), str):
            return "unreadable command"
        return check(ti["command"], cwd, root)
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        return check_file_tool(data)
    return None


def main():
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
        data = json.loads(raw)
        why = decide(data)
    except Exception as e:  # fail closed
        why = f"could not check this command ({type(e).__name__})"
    if why:
        mode = os.environ.get("SAFE_GUARD_MODE", "ask").lower()
        decision = "deny" if mode == "deny" else "ask"
        out = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
               "permissionDecisionReason": f"safe-guard: {why}. Check it and make sure a backup exists."}}
        sys.stdout.write(json.dumps(out) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
