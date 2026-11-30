"""PreToolUse hook: before filing an issue or opening a pull request, show what already looks the same (settings key
`dedup`).

- `near_duplicates`: an issue whose title shares most of its words with an open issue is refused once, listing the
  open issues it resembles. Say in the body how this one differs (or add to the old one) and file again: the same
  title goes through the second time.
- `pr_file_overlap`: a pull request that changes files an open pull request already changes is refused once, naming
  the pull requests and files, so the two are ordered or merged on purpose. Opening it again goes through.

`similarity` (0 to 1, default 0.6) is the share of words two titles must have in common. Reads GitHub through
`gh api`; with no repo setting, no `gh`, or any error it lets the call through. Idle without a settings file.
"""
import hashlib, json, os, re, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import config  # noqa: E402
import issue_search_first as isf  # noqa: E402

STOP = {"the", "and", "for", "with", "when", "from", "into", "that", "this", "not", "are", "was", "has", "have", "add", "fix"}
MAX_PRS = 30


def words(title):
    return {w for w in re.findall(r"[a-z0-9]{3,}", title.lower()) if w not in STOP}


def similarity(a, b):
    wa, wb = words(a), words(b)
    if not wa or not wb:
        return 0.0
    both = len(wa & wb)
    return max(both / len(wa | wb), both / min(len(wa), len(wb)) if min(len(wa), len(wb)) >= 4 else 0.0)


def gh(path):
    return json.loads(subprocess.check_output(["gh", "api", path], text=True, stderr=subprocess.DEVNULL, timeout=15))


def title_of(call):
    if call["name"] != "Bash":
        t = call["input"].get("title")
        return t if isinstance(t, str) else ""
    cmd = isf.command(call)
    m = re.search(r"""(?:--title|-t)[ =]\s*(?:"([^"]*)"|'([^']*)'|(\S+))""", cmd) or \
        re.search(r"""(?:-f|-F|--field|--raw-field)\s+['"]?title=(?:"([^"]*)"|'([^']*)'|([^'"\s]+))""", cmd)
    return next((g for g in m.groups() if g), "") if m else ""


def opens_pr(call):
    if call["name"] == "mcp__github__create_pull_request":
        return True
    cmd = isf.command(call)
    return bool(re.search(r"\bgh\s+pr\s+create\b", cmd) or
                (re.search(r"\bgh\s+api\b", cmd) and re.search(r"repos/[^\s'\"]+/pulls(?=[\s'\"?]|$)", cmd)
                 and re.search(r"(-X\s*POST|--method\s+POST|(-f|-F|--field|--raw-field)\s+['\"]?title=)", cmd)))


def seen_before(key, tmp):
    """True when this refusal was already given (so the repeat goes through); records it otherwise."""
    path = os.path.join(tmp, "conductor-dedup-" + hashlib.sha1(key.encode()).hexdigest()[:20])
    if os.path.exists(path):
        return True
    try:
        open(path, "w").close()
    except OSError:
        return True
    return False


def similar_issues(repo, title, threshold):
    out = []
    for i in gh(f"repos/{repo}/issues?state=open&per_page=100"):
        if "pull_request" not in i and similarity(title, i.get("title") or "") >= threshold:
            out.append(f"#{i['number']} {i['title']}")
    return out[:5]


def changed_files(root, call):
    cmd = isf.command(call)
    m = re.search(r"(?:--base|-B)[ =]\s*(\S+)", cmd)
    git = lambda *a: subprocess.run(["git", "-C", root, *a], capture_output=True, text=True, timeout=20).stdout.strip()
    base = "origin/" + m.group(1) if m else (git("symbolic-ref", "-q", "refs/remotes/origin/HEAD").replace("refs/remotes/", "", 1) or "origin/main")
    return set(git("diff", "--name-only", f"{base}...HEAD").splitlines()), git("branch", "--show-current")


def overlapping_prs(repo, files, own_branch):
    out = []
    for pr in gh(f"repos/{repo}/pulls?state=open&per_page=100")[:MAX_PRS]:
        if (pr.get("head") or {}).get("ref") == own_branch:
            continue
        both = sorted(files & {f["filename"] for f in gh(f"repos/{repo}/pulls/{pr['number']}/files?per_page=100")})
        if both:
            out.append(f"#{pr['number']} {pr.get('title', '')}: {', '.join(both[:5])}" + (" …" if len(both) > 5 else ""))
    return out


def handler(event, env):
    cfg = config.load(event, env)
    call = {"name": event.get("tool_name") or "", "input": event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}}
    repo, opts = cfg["repo"], cfg["dedup"]
    if not cfg["found"] or not repo:
        return 0, "", ""
    tmp = env.get("TMPDIR") or tempfile.gettempdir()
    try:
        if opts["near_duplicates"] and isf.files_issue(call):
            title = title_of(call)
            near = similar_issues(repo, title, opts["similarity"]) if title else []
            if near and not seen_before(f"{repo}|issue|{title.lower()}", tmp):
                return 0, config.deny("Open issues that look like this one:\n- " + "\n- ".join(near) +
                                      "\nIf one covers it, add to it instead of filing. If this is a different problem, "
                                      "say how under Notes in the body and file again: the same title goes through now."), ""
        elif opts["pr_file_overlap"] and opens_pr(call):
            files, branch = changed_files(config.project_dir(event, env), call)
            hit = overlapping_prs(repo, files, branch) if files else []
            if hit and not seen_before(f"{repo}|pr|{branch}", tmp):
                return 0, config.deny("Open pull requests that change the same files:\n- " + "\n- ".join(hit) +
                                      "\nDecide the order (merge one first, or fold them together) and say it at the top of "
                                      "the description, then open yours: opening it again goes through."), ""
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        pass
    return 0, "", ""


if __name__ == "__main__":
    config.run_hook(handler)
