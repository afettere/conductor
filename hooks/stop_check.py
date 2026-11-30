"""Stop hook: unpushed work, and a `⏸ NEEDS YOU` block in a session that must not ask the owner.

1. A session's container can be reclaimed at any time, so work that is not pushed can be lost. Ending a turn is
   blocked (exit 2, message to the session) while the checkout has uncommitted changes, untracked files, or commits on
   no remote branch. With no remote there is nowhere to push: nothing said.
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


def unpushed_problems(root):
    try:
        if git(root, "rev-parse", "--is-inside-work-tree") != "true":
            return ""
        problems = ""
        dirty = "\n".join(git(root, "status", "--porcelain").splitlines()[:20])
        if dirty:
            problems += f"Uncommitted or untracked files:\n{dirty}\n"
        if git(root, "remote"):
            ahead = "\n".join(git(root, "log", "--oneline", "HEAD", "--not", "--remotes").splitlines()[:10])
            if ahead:
                problems += f"Commits not on any remote branch:\n{ahead}\n"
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
    problems = unpushed_problems(config.project_dir(event, env))
    if not problems:
        return 0, "", ""
    return 2, "", ("This checkout has work that would be lost if the container stopped:\n" + problems +
                   "Commit and push it (or, for a scratch file, delete it or add it to .gitignore). If it must stay "
                   "unpushed for now, say why in the reply and stop again.")


if __name__ == "__main__":
    config.run_hook(handler)
