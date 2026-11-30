"""PreToolUse hook: search before filing an issue (a port of a TypeScript check, with its examples).

A call that files a new issue is refused unless an issue search ran after the last issue this session filed (one
search per new issue). The hook is handed the call and the session's transcript (JSON lines). When the transcript
can't be read it says the check was skipped and lets the call run, so filing is never stuck.
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import config  # noqa: E402


def command(c):
    return c["input"].get("command") if c["name"] == "Bash" and isinstance(c["input"].get("command"), str) else ""


def files_issue(c):
    if c["name"] == "mcp__github__issue_write":
        return c["input"].get("method") == "create"
    if c["name"] == "mcp__github__create_issue":
        return True
    cmd = command(c)
    if re.search(r"\bgh\s+issue\s+create\b", cmd):
        return True
    return bool(re.search(r"\bgh\s+api\b", cmd) and re.search(r"repos/[^\s'\"]+/issues(?=[\s'\"?]|$)", cmd)
                and re.search(r"(-X\s*POST|--method\s+POST|(-f|-F|--field|--raw-field)\s+['\"]?title=)", cmd))


def filed_issue(c):
    """Whether a filing call really filed an issue; one with no result to pair counts as filed."""
    if not files_issue(c):
        return False
    r = c.get("result")
    if not r:
        return True
    if r["error"]:
        return False
    if c["name"] != "Bash":
        return True
    return bool(re.search(r"/issues/\d+", r["text"]) or re.search(r'"number"\s*:\s*\d+', r["text"]))


def searches_issues(c):
    if c["name"] in ("mcp__github__list_issues", "mcp__github__search_issues"):
        return True
    cmd = command(c)
    return bool(re.search(r"\bgh\s+(issue\s+list|search\s+issues)\b", cmd) or
                (re.search(r"\bgh\s+api\b", cmd) and re.search(r"search/issues\b", cmd)))


def _text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(p.get("text") if isinstance(p, dict) and isinstance(p.get("text"), str) else "" for p in content)
    return ""


def tool_calls(transcript):
    """The tool calls in a transcript (JSON lines), in order, each with its result when one has the same id."""
    out, results = [], {}
    for line in transcript.split("\n"):
        if not line.strip():
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        content = (d.get("message") or {}).get("content") if isinstance(d, dict) and isinstance(d.get("message"), dict) else None
        if not isinstance(content, list):
            continue
        for x in content:
            if not isinstance(x, dict):
                continue
            if x.get("type") == "tool_use" and isinstance(x.get("name"), str):
                c = {"name": x["name"], "input": x.get("input") if isinstance(x.get("input"), dict) else {}}
                if isinstance(x.get("id"), str):
                    c["id"] = x["id"]
                out.append(c)
            elif x.get("type") == "tool_result" and isinstance(x.get("tool_use_id"), str):
                results[x["tool_use_id"]] = {"error": x.get("is_error") is True, "text": _text(x.get("content"))}
    for c in out:
        if "id" in c and c["id"] in results:
            c["result"] = results[c["id"]]
    return out


def refusal(repo):
    where = f"repo:{repo} " if repo else ""
    return ("Search before filing: search the existing issues, open and closed, for this one first, with two or three "
            f"of its key words, for example: gh api -X GET search/issues -f q='{where}is:issue night permit'. If one "
            "already covers it, add to that issue (a comment, or new examples) instead of filing; if a closed one does, "
            "reopen it or file a new one that links it. Then file, saying under Notes what you searched.")


def calls_before(calls, pending_id):
    """The calls before the one about to run: the transcript may already hold it, dropped by its tool_use id."""
    if not pending_id:
        return calls
    for i, c in enumerate(calls):
        if c.get("id") == pending_id:
            return calls[:i]
    return calls


def verdict(call, before, repo=None):
    """None to let the call run, or why it is refused."""
    if not files_issue(call):
        return None
    searched = False
    for c in before:
        if searches_issues(c):
            searched = True
        elif filed_issue(c):
            searched = False
    return None if searched else refusal(repo)


def handler(event, env):
    call = {"name": event.get("tool_name") or "", "input": event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}}
    if not files_issue(call):
        return 0, "", ""
    repo = config.load(event, env)["repo"]
    try:
        with open(event.get("transcript_path") or "", encoding="utf-8") as f:
            before = calls_before(tool_calls(f.read()), event.get("tool_use_id"))
    except OSError:
        return 0, json.dumps({"systemMessage": "Search-before-filing check skipped: could not read the transcript. " + refusal(repo)}), ""
    why = verdict(call, before, repo)
    return (0, config.deny(why), "") if why else (0, "", "")


if __name__ == "__main__":
    config.run_hook(handler)
