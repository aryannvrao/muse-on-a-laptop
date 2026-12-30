"""Decides which actions need the user's OK. It prevents accidents; it is not a sandbox."""
import re
from pathlib import Path

SECRET = re.compile(r"(?:^|[\\/\s\"'=:<>({`,@])(\.env(?:\.(?!example|sample|template)[\w.*?-]+|[*?]+)?|id_(?:rsa|ed25519|ecdsa)|\.ssh|\.aws|\.gnupg|\.git-credentials|\.netrc|\.credentials\.json|"
                    r"[^\\/\s\"'`<>({,=]+\.(?:pem|pfx|p12|key))(?=$|[\\/\s\"'`;|&)<>},:])", re.I)
KEYFILE = re.compile(r"\.(pem|pfx|p12|key)$", re.I)

GIT = r"\bgit(?:\.exe)?\s+(?:(?:-[cC]|--git-dir|--work-tree)\s+(?:\"[^\"]*\"|'[^']*'|\S+)\s+|-\S+\s+)*"
REST = r"[^;&|\n]*"
RULES = [  # (pattern, what it does)
    (GIT + r"push\b", "sends commits to a remote repository"),
    (GIT + rf"(reset\b{REST}--hard|clean\s{REST}(-\w*f|--force)|checkout\s+(-f\b|--force|\.(\s|$)|({REST}\s)?--\s)|switch\s{REST}(-f\b|--force|--discard-changes)"
           rf"|restore\s(?!{REST}--staged)|restore\s{REST}--worktree|branch\s{REST}(?-i:-D)\b|stash\s+(drop|clear)|filter-branch|rebase\b|update-ref\s+-d|reflog\s+expire)", "throws away or rewrites work in git"),
    (r"\b(shutdown|bcdedit|diskpart|mkfs\S*|cipher\s+/w|vssadmin|wevtutil\s+cl)\b|\bformat\s+[a-z]:|\bdd\s+.*\bof=", "can damage the system or a disk"),
    (r"\breg(\.exe)?\s+(add|delete|import)\b|\bschtasks\b|\bsc(\.exe)?\s+(create|delete|config|stop)\b|\bnetsh\b|\bsetx\b|\bSet-ExecutionPolicy\b|\b(New|Set|Remove)-(ItemProperty|Service|NetFirewallRule|LocalUser)\b|\bnet\s+(user|localgroup|stop)\b|\b(icacls|takeown)\b|\bMpPreference\b", "changes Windows settings"),
    (r"\b(taskkill|Stop-Process|pkill|killall)\b", "stops running programs"),
    (r"\b(winget|choco|scoop)\s+(install|uninstall|upgrade)\b|\bnpm\s+(i|install|uninstall)\s+(.*\s)?(-g|--global)\b|\bmsiexec\b", "installs or removes software"),
    (r"\bpip[3x]?\s+(install|uninstall|download|wheel)\b", "installs or removes Python packages"),
    (r"\b(curl|wget|iwr|Invoke-WebRequest)\b[^\n]*\|\s*(ba|z)?sh\b|\biex\b|Invoke-Expression|\s-enc(odedcommand)?\s", "runs code straight from the internet or hidden code"),
    (r"\b(ssh|scp|sftp|ftp|rsync)\s+\S", "connects to another computer"),
    (r"\bgh\s+(pr|issue|release|repo|gist|secret|workflow)\s+(create|merge|close|delete|edit|comment|review|run|set)\b|\b(npm|yarn|cargo|twine)\s+(publish|upload)\b|\bdocker\s+push\b", "publishes or changes something online"),
    (r"\bdocker\s+(system|volume|image|container)\s+prune\b|\bdocker\s+(rm|rmi|volume\s+rm)\b", "deletes Docker data"),
    (r"\b(DROP\s+(TABLE|DATABASE|SCHEMA)|TRUNCATE\s+TABLE)\b", "deletes a database or table"),
]
RULES = [(re.compile(p, re.I), why) for p, why in RULES]
WORDS = r"(?:[^\n;&|]|&(?!&))*?"  # an address may contain a single &
HTTP_WRITE = re.compile(rf"\bcurl\b{WORDS}\s(?-i:-[a-zA-Z]*[dFT])\s*\S|\b(?:curl|wget|iwr|irm|Invoke-WebRequest|Invoke-RestMethod|https?)\b{WORDS}"
                        r"(?:\s(?-i:-[a-zA-Z]*X)\s*[\"']?(?:POST|PUT|PATCH|DELETE)|--(?:request|method)[ =]\s*[\"']?(?:POST|PUT|PATCH|DELETE)|-Method[\s:]+[\"']?(?:POST|PUT|PATCH|DELETE)|--(?:data|form|json|post-data|post-file|body|upload-file)\S*)", re.I)
URL = re.compile(r"https?://([^/\s\"':]+)", re.I)
LOCAL = re.compile(r"^(localhost|127\.\d+\.\d+\.\d+|\[?::1\]?|.*\.localhost)$", re.I)
SWEEP = re.compile(r"\bfind\b[^;|\n]*(-delete|-exec(dir)?\s+(\S*/)?rm)\b|\bshutil\.rmtree\b|\bRemove-Item\b|\brmSync\b", re.I)
FAR = re.compile(r"(^|[\s\"'(])(/(?!tmp\b)([a-z]|\s|$)|[a-zA-Z]:[\\/]|~|\.\.)")

# Commands whose folder and targets matter, wherever a command can start.
STEP = re.compile(r"(?:^|[;&|(\n{`!]|\b(?:do|then|else|elif|if|while|until)\b)\s*(?:(?:sudo|command|exec|builtin|nohup|time|env|nice|timeout\s+\S+|\w+=\S*)\s+)*"
                  r"(?:(?P<cd>cd|pushd|chdir|Set-Location|sl)|(?P<x>xargs\s+(?:-\S+\s+(?:\d+\s+)?)*)?\\?(?:[^\s;&|()]*/)?"
                  r"(?P<cmd>rmdir|rm|rd|del|erase|Remove-Item|ri|unlink|shred|mv|move|Move-Item|cp|copy|Copy-Item|ln|mkdir|md|New-Item|touch|chmod|tee|sed)(?:\.exe)?)(?=\s|$)"
                  r"(?P<args>(?:\"(?:\\.|[^\"\\])*\"|'[^']*'|[^;&|\n)\"'])*)", re.I)
DELETES = {"rmdir", "rm", "rd", "del", "erase", "remove-item", "ri", "unlink", "shred"}
REDIRECT = re.compile(r"(?:^|[^-=<>&\d])\d?>>?\|?\s*(\"[^\"]*\"|'[^']*'|[^\s;&|<>()\"']+)")
NESTED = re.compile(r"\b(?:powershell|pwsh|cmd|bash|sh|wsl)(?:\.exe)?\s(?:[^\n;&|]*?\s)?(?:-\w*c|-Command|//?[ck])\s+(.+)|\beval\s+(.+)", re.I | re.S)
HEREDOC = re.compile(r"^([^\n]*)<<-?\s*(['\"]?)(\w+)\2([^\n]*)\n(.*?)^\s*\3[ \t]*$", re.S | re.M)
HOME = re.compile(r"\$(?:HOME|USERPROFILE)\b|\$\{(?:HOME|USERPROFILE)\}|\$env:USERPROFILE\b|%USERPROFILE%", re.I)
UNREADABLE = "deletes files at a place I can't read from the command"


def real(path, cwd):
    s = str(path).strip().strip("\"'")
    m = re.match(r"^/([a-zA-Z])(/|$)(.*)", s)  # Git Bash writes C:\x as /c/x
    if m:
        s = f"{m[1]}:/{m[3]}"
    p = Path(s).expanduser()
    return (p if p.is_absolute() else Path(cwd) / p).resolve()


def inside(path, root):
    try:
        path.relative_to(Path(root).resolve())
        return True
    except ValueError:
        return False


def exists(token, folder):
    try:
        return real(token, folder).exists()
    except (OSError, ValueError, RuntimeError):
        return False


def split(command):
    """(the command without text that is only written to a file, the same without code for other languages)"""
    command = re.sub(r"\\\r?\n", " ", command)

    def body(m, only_shell):
        first = m[1] + m[4]
        if (m[2] or not re.search(r"\$\(|`", m[5])) and not re.search(r"\b(ba|z)?sh\b", first):
            if only_shell or re.search(r"\b(cat|tee)\b", m[1]):
                return first
        return first + "\n" + m[5]
    return HEREDOC.sub(lambda m: body(m, False), command), HEREDOC.sub(lambda m: body(m, True), command)


def words(args):
    return [re.sub(r"[\"']", "", t) for t in re.findall(r"(?:\"[^\"]*\"|'[^']*'|[^\s\"'])+", args)]


def steps(shell, cwd):
    """(match, folder it runs in) for each command that matters, and (None, new folder) for each cd. A folder is None when unclear."""
    here = Path(cwd)
    for m in STEP.finditer(shell):
        if not m["cd"]:
            yield m, here
            continue
        to = [w for w in words(m["args"]) if not re.match(r"^(-\w|--$|/d$|\d?>)", w)]
        t = to[0] if to else "~"
        try:
            here = None if t == "-" or re.search(r"[$`%*?{]", t) or here is None and not fixed(t) else real(t, here or cwd)
        except (OSError, ValueError, RuntimeError):
            here = None
        yield None, here


def fixed(t):
    return re.match(r"^([/~]|[a-zA-Z]:)", t)


def secret(text, cwd=None):
    """The name of a file with secrets in this text. With cwd (for commands), only if such a file could really be meant."""
    if cwd is None:
        m = SECRET.search(str(text))
        return m[1] if m else None
    whole, shell = split(text)
    folders = [Path(cwd)] + [f for m, f in steps(shell, cwd) if m is None]
    for m in SECRET.finditer(whole):
        token = re.search(r"[^\s\"'`=<>({|;&,@]*$", whole[:m.end(1)])[0]
        key = KEYFILE.search(token)  # e.key is usually code, not a file
        if re.search(r"[*?]", token) or re.search(r"[$%]", token) and (not key or re.search(r"[\\/]", token)):
            return m[1]
        if None in folders and not key or any(exists(token, f) for f in folders if f):
            return m[1]
    return None


def risk(command, cwd, root):
    """Why this command needs an OK first, or None."""
    root = Path(root).resolve()
    whole, shell = split(command)
    shell = HOME.sub("~", shell)
    for rx, why in RULES:
        if rx.search(whole):
            return why
    if HTTP_WRITE.search(whole):
        hosts = [h for h in URL.findall(whole) if not LOCAL.match(h)]
        if hosts:
            return f"sends data to {hosts[0]}"
        if not URL.search(whole) and not re.search(r"localhost|127\.0\.0\.1", whole):
            return "sends data to an address I can't read from the command"
    here, folders = Path(cwd), [Path(cwd)]
    for m, folder in steps(shell, cwd):
        if m is None:
            here = folder
            folders.append(folder)
            continue
        # after ( cd x ) the folder is the old one again, so then every folder counts
        why = targets(m, folders if "(" in shell else [here], root)
        if why:
            return why
    if SWEEP.search(whole) and (FAR.search(whole) or any(f is None or not inside(f.resolve(), root) for f in folders)):
        return "deletes files, possibly outside the work folder"
    for m in REDIRECT.finditer(shell):
        t = m[1].strip("\"'")
        if here and not re.match(r"^/(dev|tmp)/", t) and not re.search(r"[$`%*]", t):
            try:
                p = real(t, here)
            except (OSError, ValueError, RuntimeError):
                continue
            if not inside(p, root) and p.parent.is_dir():
                return f"changes a file outside the work folder ({p})"
    m = NESTED.search(shell)
    if m:
        inner = (m[1] or m[2]).strip()
        q = re.match(r"(['\"])((?:\\.|(?!\1).)*)\1", inner, re.S)
        return risk(q[2].replace('\\"', '"') if q else inner.split("\n")[0], here or cwd, root)
    return None


def targets(m, folders, root):
    """Why this delete, move or copy needs an OK, or None."""
    cmd = m["cmd"].lower()
    flag = r"^(-|/[a-zA-Z]$|\d?>|<)" if cmd in ("rd", "rmdir", "del", "erase") else r"^(-|\d?>|<)"
    args = re.sub(r"\d?>>?\s*[^\s&]+", " ", m["args"])
    found = [t for t in words(args) if not re.match(flag, t)]
    if cmd == "sed":
        found = [t for t in found if re.search(r"(^|\s)(-\w*i|--in-place)", args) and any(f and exists(t, f) for f in folders)]
    elif cmd in ("cp", "copy", "copy-item", "ln"):
        found = found[-1:]
    delete = cmd in DELETES
    if m["x"] and delete:
        return UNREADABLE
    for t in found:
        if re.match(r"^/tmp/[^*?]", t) and ".." not in t:
            continue
        if re.search(r"[$`%]", t) or "{" in t and re.search(r"\.\.|[/\\~:]", t) or None in folders and not fixed(t):
            if delete:
                return UNREADABLE
            continue
        for f in folders:
            try:
                p = real(t.rstrip("*") or ".", f or root)
            except (OSError, ValueError, RuntimeError):
                return UNREADABLE if delete else None
            if not inside(p, root):
                return f"{'deletes' if delete else 'changes'} files outside the work folder ({p})"
            if delete and (p == root or re.fullmatch(r"(\.[\\/])*\*+[\\/]*", t) and Path(f or root).resolve() == root):
                return "deletes everything in the work folder"
            if delete and p.name == ".git":
                return "deletes the project's git history"
    return None
