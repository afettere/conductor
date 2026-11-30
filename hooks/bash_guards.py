"""PreToolUse hook on Bash: four general guards, each switched in settings key `bash_guards`.

- `github_poll`: refuses a loop that waits on api.github.com with no way to see a refusal (a refused read prints
  nothing, and that silence looks like "still running").
- `pgrep_self_match`: refuses `pgrep -f` / `pkill -f` with a pattern that matches the shell running the command
  itself (the command line holds the pattern). Anchor it (`^npm run`) or bracket-escape it (`[n]pm run`).
- `background_timeout`: gives a background command that names no timeout `background_timeout_minutes` (default 60).
- `secret_file_write`: refuses a command that writes to .env files, *.pem, *.key, id_rsa or id_ed25519
  (`*.example`, `*.sample` and `*.template` stay writable).

Idle without a settings file. Fails open.
"""
import json, os, re, shlex, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import config  # noqa: E402

SEPARATORS = {"|", "||", "&", "&&", ";", ";;"}
SECRET = re.compile(r"(?:^\.env(?:\..+)?$|\.pem$|\.key$|^id_rsa$|^id_ed25519$)")
TEMPLATE = re.compile(r"\.(?:example|sample|template)$")
POLL_WAIT = [re.compile(p) for p in (r"(?:^|[;&|\s])sleep\s", r"(?:^|[;&|\s])until\s",
                                     r"(?:^|[;&|\s])while\s+(?:true|:)\s*(?:;|$|\n)", r"(?:^|[;&|]\s*)watch\s")]
POLL_SEES = [re.compile(p) for p in (r"--fail\b", r"curl\b[^;|&\n]*?(?:^|\s)-[a-zA-Z]*f[a-zA-Z]*\b", r"http_code")]


def strip_heredocs(text):
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        out.append(lines[i])
        m = re.search(r"<<-?\s*([\"']?)([A-Za-z_]\w*)\1", lines[i])
        i += 1
        if m:
            while i < len(lines) and lines[i].strip() != m.group(2):
                i += 1
            if i < len(lines):
                out.append(lines[i])
                i += 1
    return "\n".join(out)


def without_prose(cmd):
    """The command without heredoc bodies and without echo/printf words, which only print."""
    return re.sub(r"(?:^|([;&|])\s*)\s*(?:echo|printf)\b[^;&|]*", lambda m: m.group(1) or " ", strip_heredocs(cmd))


def segments(cmd):
    """The command split into simple commands, each a token list. Empty when the shell words can't be read."""
    lex = shlex.shlex(without_prose(cmd), posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    lex.commenters = ""
    try:
        toks = list(lex)
    except ValueError:
        return []
    segs, cur = [], []
    for t in toks:
        if t in SEPARATORS:
            segs.append(cur)
            cur = []
        else:
            cur.append(t)
    segs.append(cur)
    return [s for s in segs if s]


def github_poll(cmd):
    cmd = strip_heredocs(cmd)
    if "api.github.com" not in without_prose(cmd):
        return None
    if not any(p.search(cmd) for p in POLL_WAIT) or any(p.search(cmd) for p in POLL_SEES):
        return None
    return ("this waits on api.github.com (a sleep, `until`, `while true` or `watch` loop) with no way to see a "
            "refusal: a refused read prints nothing, and that looks like the job still running. Give curl `--fail` "
            "or test `-w '%{http_code}'`, or poll with `gh api` or the GitHub tools, or subscribe to the event.")


def self_excluding(pattern):
    return pattern.startswith("^") or bool(re.search(r"\[[^\]^\\]\]\S", pattern))


def pgrep_self_match(cmd):
    for seg in segments(cmd):
        for i, tok in enumerate(seg):
            if tok not in ("pgrep", "pkill"):
                continue
            rest = seg[i + 1:]
            if not any(t == "--full" or re.fullmatch(r"-[a-zA-Z]*f[a-zA-Z]*", t) for t in rest):
                continue
            pat = None
            skip = False
            for t in rest:
                if skip:
                    skip = False
                elif t in ("-u", "-U", "-g", "-G", "-P", "-s", "-t", "-d", "-F", "--signal", "-O"):
                    skip = True
                elif not t.startswith("-"):
                    pat = t
                    break
            if pat is not None and not self_excluding(pat):
                return (f"`{tok} -f {pat}` matches the shell that runs it, because that shell's command line holds "
                        f"the pattern. Anchor it (`^npm run`), bracket-escape its first letter (`[n]pm run`), or "
                        f"use `{tok} -F <pidfile>`.")
    return None


def is_secret(path):
    base = os.path.basename(path.rstrip("/"))
    return bool(SECRET.search(base)) and not TEMPLATE.search(base)


def secret_file_write(cmd):
    hit = None
    for m in re.finditer(r"""(?:^|[^<>&\d])\d?>>?\|?\s*(?:"([^"]+)"|'([^']+)'|([^\s;&|<>()]+))""", strip_heredocs(cmd)):
        if is_secret(next(g for g in m.groups() if g)):
            hit = next(g for g in m.groups() if g)
    for seg in segments(cmd):
        name = os.path.basename(seg[0])
        args = [t for t in seg[1:] if not t.startswith("-")]
        if name in ("cp", "mv", "install", "ln") and args:
            targets = args[-1:]
        elif name in ("tee", "truncate", "shred", "touch", "chmod_none") or (name == "sed" and any(
                re.fullmatch(r"-[a-zA-Z]*i\S*|--in-place\S*", t) for t in seg[1:])):
            targets = args
        elif name == "dd":
            targets = [t[3:] for t in seg[1:] if t.startswith("of=")]
        else:
            continue
        for t in targets:
            if is_secret(t):
                hit = t
    if hit:
        return (f"this writes to `{hit}`, a file that holds secrets. Edit it yourself outside the session, or ask the "
                "owner. Templates (`.env.example`) stay writable.")
    return None


GUARDS = {"github_poll": github_poll, "pgrep_self_match": pgrep_self_match, "secret_file_write": secret_file_write}


def handler(event, env):
    cfg = config.load(event, env)
    ti = event.get("tool_input")
    if not cfg["found"] or event.get("tool_name") != "Bash" or not isinstance(ti, dict):
        return 0, "", ""
    cmd = ti.get("command")
    if not isinstance(cmd, str) or not cmd:
        return 0, "", ""
    for name, check in GUARDS.items():
        if cfg["bash_guards"].get(name):
            why = check(cmd)
            if why:
                return 0, config.deny(f"Refused (Conductor plugin, bash_guards.{name}): {why} "
                                      f"Switch it off with settings key `bash_guards`."), ""
    if cfg["bash_guards"].get("background_timeout") and ti.get("run_in_background") is True and ti.get("timeout") is None:
        ms = int(cfg["background_timeout_minutes"] * 60000)
        return 0, json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                     "updatedInput": {**ti, "timeout": ms}}}), ""
    return 0, "", ""


if __name__ == "__main__":
    config.run_hook(handler)
