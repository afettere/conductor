"""Who holds an issue or a pull request: the claim system, generalised from a project-specific script.

A session that starts building an issue, or starts work on a pull request or branch it didn't open, first posts a
comment on it holding

    <!-- pr-owner session=<its session id> -->

The holder is the session named by the newest such comment; with none, the session that opened the work (the
`Claude-Session:` trailer of the pull request's first commit that has one). A holder is live while it has claimed,
committed or commented in the last `claim_live_hours` (settings file). A session that is not the live holder may not
push to the pull request's branch, change its auto-merge, nor claim what a live session holds: it messages the holder.

Run as `pr_owner.py` it is the PreToolUse hook; `prompt_hook` is the UserPromptSubmit half, called by prompt.py.
Settings only through lib/config.py. GitHub is read through the one function `gh(path)`, which tests replace. When it
can't tell (no session id, no repo setting, GitHub unreachable) it lets the call run and says nothing.
"""
import json, os, re, shlex, subprocess, sys
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import config  # noqa: E402

REPO = None  # "owner/name", set by configure() from the settings file
LIVE = timedelta(hours=2)  # set by configure() from claim_live_hours


def configure(cfg):
    """Take `repo` and `claim_live_hours` from the settings (lib/config.py)."""
    global REPO, LIVE
    REPO = cfg.get("repo")
    LIVE = timedelta(hours=cfg.get("claim_live_hours") or 2)
CLAIM = re.compile(r"<!--\s*pr-owner\s+session=([A-Za-z0-9_]+)\s*-->")
TRAILER = re.compile(r"Claude-Session:\s*\S*?((?:session|cse)_[A-Za-z0-9]+|\b01[A-Za-z0-9]{20,})")
# A comment counts as the holder's own only when it carries the holder's session *link*: a bare id is also what a
# refusal, a warning or a person quoting either prints, and those are not the holder being active.
SESSION_REF = re.compile(r"claude\.ai/code/(?:session|cse)_(01[A-Za-z0-9]{20,})")


def norm(session):
    """'session_01X', 'cse_01X' and '01X' are the same session (the cloud's two prefixes for one id)."""
    if not session:
        return None
    m = re.search(r"(01[A-Za-z0-9]{20,})", session)
    return m.group(1) if m else session


def when(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def holder(comments, commits, now):
    """The holder of a pull request, from its comments ({body, created_at}) and commits ({message, date}), oldest first.

    Returns None when no session holds it, else {session, since, last_active, minutes_idle, live}.
    """
    claims = [(when(c["created_at"]), norm(m.group(1))) for c in comments for m in [CLAIM.search(c.get("body") or "")] if m]
    if claims:
        since, session = max(claims, key=lambda x: x[0])
    else:
        firsts = [(when(c["date"]), norm(m.group(1))) for c in commits for m in [TRAILER.search(c.get("message") or "")] if m]
        if not firsts:
            return None
        since, session = min(firsts, key=lambda x: x[0])
    seen = [since]
    seen += [when(c["date"]) for c in commits for m in [TRAILER.search(c.get("message") or "")] if m and norm(m.group(1)) == session]
    seen += [when(c["created_at"]) for c in comments if session in {norm(s) for s in SESSION_REF.findall(c.get("body") or "")}
             or (CLAIM.search(c.get("body") or "") and norm(CLAIM.search(c["body"]).group(1)) == session)]
    last = max(t for t in seen if t <= now) if any(t <= now for t in seen) else since
    idle = now - last
    return {"session": session, "since": since, "last_active": last, "minutes_idle": int(idle.total_seconds() // 60),
            "live": idle < LIVE}


def describe(h):
    if not h:
        return "no session holds it"
    if not h["live"]:
        return f"no live holder (session_{h['session']} last active {h['minutes_idle']} min ago)"
    return f"held by session_{h['session']} (live, last active {h['minutes_idle']} min ago)"


def refusal(number, h, me, kind="pull request"):
    """The refusal text when `me` may not touch (or claim) the pull request or issue `number`, else None.

    The live holder itself passes: it may push, refresh its claim, or hand the work over by posting the claim for
    another session.
    """
    me = norm(me)
    if not me or not h or not h["live"] or h["session"] == me:
        return None
    return (f"Refused (Conductor plugin, claims): {kind} #{number} is held by "
            f"session_{h['session']}, active {h['minutes_idle']} min ago. Send it a message instead "
            f"(send_message to session_{h['session']}). It can hand the {kind} over by posting "
            f"<!-- pr-owner session=<your id> --> on it; if it has not been active for {LIVE.total_seconds() / 3600:g} hours, post the claim yourself.")


def stamp(t):
    return t.strftime("%Y-%m-%d %H:%M UTC")


def issue_line(number, title, h, state="open"):
    """One line of `--issues`: whether the issue is taken (a live holder) or free, and by whom since when (E1, E3)."""
    if state != "open":
        return f"#{number} closed · {title}"
    if h and h["live"]:
        state = f"taken: held by session_{h['session']} since {stamp(h['since'])} (last active {h['minutes_idle']} min ago)"
    else:
        state = "free: " + describe(h)
    return f"#{number} {state} · {title}"


# ---- A prompt that names held work -------------------------------------------------------------------

REF = re.compile(r"(?<![\w/&#])#(\d{1,6})\b")
MAX_REFS = 40  # every number a real prompt names (an orchestrator's brief names a dozen); read ten at a time
DEADLINE = 15  # seconds; what isn't read by then says nothing, so the hook ends within its 30-second limit


def prompt_notes(prompt, me, look, now):
    """Lines warning that work the prompt names (#n) is held by another live session; [] when none is.

    `look(n)` gives ({state, title, pull_request?}, comments, commits) for an issue or pull request, or None when
    it can't be read. Closed items and items nobody holds say nothing.
    """
    numbers = list(dict.fromkeys(int(n) for n in REF.findall(prompt or "")))[:MAX_REFS]
    if not numbers:
        return []
    pool = ThreadPoolExecutor(max_workers=min(10, len(numbers)))
    futures = [pool.submit(look, n) for n in numbers]
    wait(futures, timeout=DEADLINE)
    pool.shutdown(wait=False, cancel_futures=True)
    found = [f.result() if f.done() and not f.exception() else None for f in futures]
    me, out = norm(me), []
    for number, got in zip(numbers, found):
        if not got or got[0].get("state") != "open":
            continue
        h = holder(got[1], got[2], now)
        if h and h["live"] and h["session"] != me:
            kind = "pull request" if got[0].get("pull_request") else "issue"
            out.append(f"- {kind} #{number} ({got[0].get('title', '')}) is held by session_{h['session']}, claimed "
                       f"{stamp(h['since'])}, last active {h['minutes_idle']} min ago.")
    if not out:
        return []
    return (["Another session already has work this prompt names (Conductor plugin, claims):"] + out +
            ["Before writing any code or asking the owner anything, send that session a message (send_message) and "
             "agree who goes on; it hands the work over by posting <!-- pr-owner session=<your id> --> on it. If it "
             f"has not been active for {LIVE.total_seconds() / 3600:g} hours, the work is free: post that claim yourself."])


# ---- Which pull request a tool call touches ---------------------------------------------------------------------

PUSH_TOOLS = {"mcp__github__push_files", "mcp__github__create_or_update_file", "mcp__github__delete_file"}
CLAIM_TOOLS = {"mcp__github__add_issue_comment"}
PR_TOOLS = {"mcp__github__enable_pr_auto_merge", "mcp__github__disable_pr_auto_merge", "mcp__github__update_pull_request_branch"}


HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?\n\s*\2[ \t]*(?=\n|$)", re.S)
SEPARATORS = {";", "&&", "||", "|", "&", "(", ")", "\n", ";;"}
GIT_VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
PUSH_VALUE_OPTIONS = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}


def commands(cmd):
    """The simple commands of a shell line, each a list of words; quoted text and here-document bodies stay data."""
    cmd = HEREDOC.sub(lambda m: m.group(0).split("\n", 1)[0], cmd)
    lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|()\n")
    lex.whitespace = " \t\r"
    lex.whitespace_split = True
    out, words = [], []
    try:
        for tok in lex:
            if tok in SEPARATORS or (tok and set(tok) <= set(";&|()\n")):
                if words:
                    out.append(words)
                words = []
            else:
                words.append(tok)
    except ValueError:
        return out
    if words:
        out.append(words)
    return out


def git_push(words):
    """(directory given with -C, the words after `push`) when `words` run `git … push`, else None."""
    if not words or os.path.basename(words[0]) != "git":
        return None
    i, where = 1, None
    while i < len(words) and words[i].startswith("-"):
        if words[i] in GIT_VALUE_OPTIONS:
            if words[i] == "-C" and i + 1 < len(words):
                where = os.path.join(where or "", words[i + 1])
            i += 2
        else:
            i += 1
    return (where, words[i + 1:]) if i < len(words) and words[i] == "push" else None


def push_branch(args, current_branch):
    """The branch `git push <args>` writes to; None when it can't be told."""
    rest, i = [], 0
    while i < len(args):
        if args[i] in PUSH_VALUE_OPTIONS:
            i += 2
            continue
        if not args[i].startswith("-"):
            rest.append(args[i])
        i += 1
    if len(rest) < 2:
        return current_branch
    ref = rest[1].lstrip("+")
    dst = ref.split(":", 1)[1] if ":" in ref else ref
    if dst in ("HEAD", ""):
        return current_branch
    return re.sub(r"^refs/heads/", "", dst)


def target(tool, args, branch_of):
    """('branch', name) or ('pr', number) for a call that pushes or changes auto-merge, ('claim', number) for a call
    that posts a pr-owner claim on an issue or pull request, else None.

    `branch_of(directory)` gives the branch checked out in a directory (relative to the call's own), or None.
    """
    if tool in PUSH_TOOLS:
        return ("branch", args.get("branch")) if args.get("branch") else None
    if tool in CLAIM_TOOLS:
        if f"{args.get('owner') or REPO.split('/')[0]}/{args.get('repo') or REPO.split('/')[1]}".lower() != REPO.lower():
            return None  # a claim in another repository is none of this one's business
        n = args.get("issue_number")
        return ("claim", int(n)) if CLAIM.search(args.get("body") or "") and str(n).isdigit() else None
    if tool in PR_TOOLS:
        n = args.get("pullNumber")
        return ("pr", int(n)) if str(n).isdigit() else None
    if tool != "Bash":
        return None
    cmd = args.get("command") or ""
    where = None
    for words in commands(cmd):
        text = " ".join(words)
        m = re.search(r"repos/[^/\s]+/[^/\s]+/pulls/(\d+)/(?:\S*auto_merge|update-branch)", text)
        if words[0] == "gh" and m:
            return ("pr", int(m.group(1)))
        if words[:3] in (["gh", "pr", "merge"], ["gh", "pr", "ready"]) and {"--auto", "--disable-auto"} & set(words):
            n = next((w for w in words[3:] if w.isdigit()), None)
            if n:
                return ("pr", int(n))
        if words[0] == "cd" and len(words) > 1:
            where = os.path.join(where or "", words[1])
        push = git_push(words)
        if push:
            directory = os.path.join(where or "", push[0]) if push[0] else where
            branch = push_branch(push[1], branch_of(directory or "."))
            return ("branch", branch) if branch else None
    return None


# ---- GitHub, read only ------------------------------------------------------------------------------------------

def gh(path):
    return json.loads(subprocess.check_output(["gh", "api", path], text=True, stderr=subprocess.DEVNULL, timeout=10))


def gh_all(path):
    out, page = [], 1
    while True:
        sep = "&" if "?" in path else "?"
        batch = gh(f"{path}{sep}per_page=100&page={page}")
        out += batch
        if len(batch) < 100:
            return out
        page += 1


def look(number):
    """({state, title, pull_request?}, comments, commits) for an issue or pull request; commits only for a pull request."""
    item = gh(f"repos/{REPO}/issues/{number}")
    comments = [{"body": c.get("body"), "created_at": c["created_at"]} for c in gh_all(f"repos/{REPO}/issues/{number}/comments")]
    commits = []
    if item.get("pull_request"):
        commits = [{"message": c["commit"]["message"], "date": c["commit"]["committer"]["date"]}
                   for c in gh_all(f"repos/{REPO}/pulls/{number}/commits")]
    return {"state": item.get("state"), "title": item.get("title"), "pull_request": bool(item.get("pull_request"))}, comments, commits


def look_quietly(number):
    try:
        return look(number)
    except Exception:  # a prompt hook fails open: what it can't read, it says nothing about
        return None


def pr_for_branch(branch):
    owner = REPO.split("/")[0]
    prs = gh(f"repos/{REPO}/pulls?state=open&head={owner}:{branch}")
    return prs[0]["number"] if prs else None


def hook(call, env, now):
    """(exit code, stdout, stderr) for a PreToolUse call: 2 with the refusal on stderr, or 0."""
    me = config.session_id(call, env)
    if not me or not REPO:
        return 0, "", ""
    def branch_of(directory):
        try:
            return subprocess.check_output(
                ["git", "-C", os.path.join(call.get("cwd") or ".", directory), "rev-parse", "--abbrev-ref", "HEAD"],
                text=True, stderr=subprocess.DEVNULL, timeout=10).strip() or None
        except (OSError, subprocess.SubprocessError):
            return None

    try:
        t = target(call.get("tool_name"), call.get("tool_input") or {}, branch_of)
        if not t:
            return 0, "", ""
        number = pr_for_branch(t[1]) if t[0] == "branch" else t[1]
        if not number:
            return 0, "", ""
        item, comments, commits = look(number)
        h = holder(comments, commits, now)
    except Exception:  # the hook fails open: anything it can't read lets the call run
        return 0, "", ""
    text = refusal(number, h, me, "pull request" if item.get("pull_request") else "issue")
    return (2, "", text) if text else (0, "", "")


def prompt_hook(event, env, now, look=look_quietly):
    """The context a UserPromptSubmit hook adds: the warning lines, or "" (it never blocks the prompt)."""
    prompt = event.get("prompt")
    if not isinstance(prompt, str) or not REPO:
        return ""
    return "\n".join(prompt_notes(prompt, config.session_id(event, env), look, now))


def handler(event, env):
    configure(config.load(event, env))
    return hook(event, env, datetime.now(timezone.utc))


if __name__ == "__main__":
    config.run_hook(handler)
