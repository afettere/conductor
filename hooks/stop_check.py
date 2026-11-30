"""Stop hook: unpushed work, and a `⏸ NEEDS YOU` block in a session that must not ask the owner.

1. A session's container can be reclaimed at any time, so work that is not pushed can be lost. Ending a turn is
   blocked (exit 2, message to the session) while the checkout has uncommitted changes, untracked files, or commits on
   no remote branch. With no remote there is nowhere to push: nothing said. It fetches first (`stop_check.fetch`), says
   so when git can't tell, names a branch whose work was already merged ("do not push; delete it") and a history that
   shares no ancestor with the remote ("do not push; look first"), and, when `stop_check.signature_check` is on, tells
   once per commit about pushed commits with no signature where signing is set up.
2. Only the conductor, the desk and orchestrators ask the owner (lesson 1). When the session's last message holds a
   `⏸ NEEDS YOU` block and the session is none of those, it is told to send the need to its orchestrator instead.
Neither blocks twice in a row (`stop_hook_active`), which would loop.
"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import config  # noqa: E402

MARK = "⏸ NEEDS YOU"


def git(root, *args):
    return subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, timeout=20).stdout.strip()


def git_ok(root, *args):
    return subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, timeout=20)


def default_ref(root):
    """The remote's default branch as `origin/<name>`, or "" when it can't be told."""
    head = git(root, "symbolic-ref", "-q", "refs/remotes/origin/HEAD")
    if head:
        return head.replace("refs/remotes/", "", 1)
    for name in ("origin/main", "origin/master"):
        if git_ok(root, "rev-parse", "--verify", "-q", "refs/remotes/" + name).returncode == 0:
            return name
    return ""


def shipped_and_pruned(root, branch, base):
    """True when the branch has no remote counterpart and every commit on it is already on the default branch (the
    pull request was squash-merged and its branch deleted), so pushing would only recreate merged history."""
    if not branch or not base or git_ok(root, "rev-parse", "--verify", "-q", f"refs/remotes/origin/{branch}").returncode == 0:
        return False
    cherry = git(root, "cherry", base, "HEAD")
    return bool(cherry) and not any(line.startswith("+") for line in cherry.splitlines())


def unsigned_published(root, base, git_dir):
    """Commits on the branch, already pushed, with no signature, not told about before; recorded so each is told once."""
    signing = git(root, "config", "--type=bool", "commit.gpgsign") == "true" or git(root, "config", "user.signingkey")
    if not signing or not base:
        return []
    ack = os.path.join(git_dir, "claude-published-unsigned-seen")
    try:
        seen = set(open(ack, encoding="utf-8").read().split())
    except OSError:
        seen = set()
    out = [sha for sha in git(root, "rev-list", f"{base}..HEAD").split()
           if sha not in seen and "\ngpgsig " not in "\n" + git(root, "cat-file", "commit", sha)]
    if out:
        try:
            with open(ack, "a", encoding="utf-8") as f:
                f.write("\n".join(out) + "\n")
        except OSError:
            return []  # can't record it, so it would repeat forever: say nothing
    return out


def unpushed_problems(root, opts=None):
    opts = {"fetch": True, "signature_check": False, **(opts or {})}
    try:
        if git(root, "rev-parse", "--is-inside-work-tree") != "true":
            return ""
        problems = ""
        dirty = "\n".join(git(root, "status", "--porcelain").splitlines()[:20])
        if dirty:
            problems += f"Uncommitted or untracked files:\n{dirty}\n"
        if not git(root, "remote"):
            return problems
        if opts["fetch"] and "origin" in git(root, "remote").split():
            git_ok(root, "fetch", "--quiet", "--prune", "origin")
        if git_ok(root, "rev-parse", "--verify", "-q", "HEAD").returncode != 0:
            return problems
        r = git_ok(root, "log", "--oneline", "HEAD", "--not", "--remotes")
        if r.returncode != 0:
            return problems + ("Could not tell which commits are unpublished (git log failed: "
                               f"{r.stderr.strip()[:200]}). Check by hand with: git log --oneline HEAD --not --remotes\n")
        ahead = "\n".join(r.stdout.strip().splitlines()[:10])
        branch, base = git(root, "branch", "--show-current"), default_ref(root)
        if ahead:
            refs = git(root, "for-each-ref", "--format=%(refname)", "refs/remotes").split()
            shallow = git(root, "rev-parse", "--is-shallow-repository") == "true"
            if refs and not shallow and not any(git_ok(root, "merge-base", "HEAD", ref).returncode == 0 for ref in refs):
                problems += ("HEAD shares no common ancestor with any remote branch, so the commits below are an "
                             "unrelated history, not a count of unpushed work. Do not push them and do not delete "
                             "them: pushing publishes an unrelated history, and deleting assumes work shipped that "
                             "was never compared. Look at who wrote them (git log --format='%h %an %s' HEAD "
                             "--not --remotes) and report what you see.\n" + ahead + "\n")
            elif shipped_and_pruned(root, branch, base):
                problems += (f"The commits below are already on {base}, and branch {branch} has no remote copy: its pull "
                             f"request was merged and the branch deleted. Do not push it, that would recreate merged "
                             f"history. If you are done with it: git branch -D {branch}\n" + ahead + "\n")
            else:
                problems += f"Commits not on any remote branch:\n{ahead}\n"
                if branch:
                    problems += f"Push them with: git push -u origin {branch}\n"
        elif opts["signature_check"]:
            git_dir = os.path.join(root, git(root, "rev-parse", "--git-dir"))
            bad = unsigned_published(root, base, git_dir)
            if bad:
                problems += ("Pushed commits on this branch carry no signature, so the host may show them as unverified:\n"
                             + "\n".join(b[:10] for b in bad) + "\nSigning is set up here; stop passing "
                             "--no-gpg-sign or -c commit.gpgsign=false. Do not rewrite pushed commits. Shown once per commit.\n")
        return problems
    except (OSError, subprocess.SubprocessError):
        return ""


def last_assistant_text(path):
    """The text of the transcript's last assistant message, or ""."""
    last = ""
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                m = d.get("message") if isinstance(d, dict) else None
                if isinstance(m, dict) and m.get("role") == "assistant" and isinstance(m.get("content"), list):
                    text = "\n".join(p.get("text", "") for p in m["content"] if isinstance(p, dict) and p.get("type") == "text")
                    if text:
                        last = text
    except OSError:
        return ""
    return last


def handler(event, env):
    if event.get("stop_hook_active") is True:
        return 0, "", ""
    cfg = config.load(event, env)
    me = config.session_id(event, env)
    if cfg["found"] and me and MARK in last_assistant_text(event.get("transcript_path") or ""):
        allowed = {config.norm(s) for s in [cfg["conductor_session"], cfg["desk_session"], *cfg["orchestrator_sessions"]] if s}
        if me not in allowed:
            return 2, "", (f"Your last message holds a {MARK} block, but only the conductor, the desk and orchestrators "
                           "ask the owner. Send the need to your orchestrator with send_message instead, and leave the block out.")
    problems = unpushed_problems(config.project_dir(event, env), cfg["stop_check"])
    if not problems:
        return 0, "", ""
    return 2, "", ("This checkout has work that would be lost if the container stopped:\n" + problems +
                   "Commit and push it (or, for a scratch file, delete it or add it to .gitignore). If it must stay "
                   "unpushed for now, say why in the reply and stop again.")


if __name__ == "__main__":
    config.run_hook(handler)
