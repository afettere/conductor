"""PreToolUse hook: a pull request closes only the issues it means to close (a port of a TypeScript check).

GitHub closes an issue when a pull request's title, description or commit messages put a closing word just before its
number and it merges into the default branch; it reads no further, so "does not close #404" closes #404. This refuses
a call that creates or edits a pull request with a closing word after a negation in the same sentence, or inside code
or a quoted line, and says how to write "leaves #404 open" or "part of #404" instead.
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import config  # noqa: E402

CLOSING = re.compile(r"\b(close[sd]?|fix(?:e[sd])?|resolve[sd]?):?\s+((?:[\w.-]+/[\w.-]+)?#\d+)", re.I)
NEGATION = re.compile(r"\bnot\b|\bnever\b|n['’]t\b|\bwithout\b|\bno longer\b|\bcannot\b|\bnor\b", re.I)


def quoted_ranges(text):
    """The [start, end) ranges of a text that are code (fenced blocks, code spans) or quoted lines."""
    ranges = []
    for m in re.finditer(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n[\s\S]*?(?:^ {0,3}\1[^\n]*$|\Z)", text, re.M):
        ranges.append((m.start(), m.end()))
    in_fence = lambda i: any(a <= i < b for a, b in ranges)
    for m in re.finditer(r"(`+)(?!`)[\s\S]*?(?<!`)\1(?!`)", text):
        if not in_fence(m.start()):
            ranges.append((m.start(), m.end()))
    for m in re.finditer(r"^ {0,3}>[^\n]*", text, re.M):
        ranges.append((m.start(), m.end()))
    return ranges


def closings(text):
    out, quoted = [], quoted_ranges(text)
    for m in CLOSING.finditer(text):
        at = m.start()
        before = text[:at]
        start = max(before.rfind(ch) for ch in ".!?\n;") + 1
        lead = text[start:at]
        out.append({"issue": m.group(2), "word": m.group(1), "sentence": (lead + m.group(0)).strip(),
                    "negated": bool(NEGATION.search(lead)), "quoted": any(a <= at < b for a, b in quoted)})
    return out


def closing_problems(texts):
    """What is wrong, one line each. `texts` is a list of (where, text)."""
    problems = []
    for where, text in texts:
        for c in closings(text):
            if c["negated"]:
                problems.append(f"{where}: \"{c['sentence']}\". GitHub reads \"{c['word']} {c['issue']}\" as closing {c['issue']} "
                                f"when this merges, whatever comes before it. To leave it open, write \"leaves {c['issue']} open\" "
                                f"or \"part of {c['issue']}\".")
            elif c["quoted"]:
                problems.append(f"{where}: \"{c['word']} {c['issue']}\" is in code or a quote. GitHub still reads it as closing "
                                f"{c['issue']} when this merges. To leave it open, write \"part of {c['issue']}\", or put no "
                                "closing word before the number.")
    return problems


def writes_pull_via_api(cmd):
    """`gh api` creating (POST repos/o/r/pulls) or editing (PATCH repos/o/r/pulls/N) a pull request: the REST path."""
    return bool(re.search(r"\bgh\s+api\b", cmd) and re.search(r"repos/[^\s'\"/]+/[^\s'\"/]+/pulls(?:/\d+)?(?=[\s'\"?]|$)", cmd)
                and re.search(r"(-X\s*(?:POST|PATCH)|--method\s+(?:POST|PATCH)|(?:-f|-F|--field|--raw-field)\s+['\"]?(?:title|body)=)", cmd))


def description_of(name, tool_input):
    """The title and description a tool call gives a pull request, or None if it doesn't create or edit one."""
    if name in ("mcp__github__create_pull_request", "mcp__github__update_pull_request"):
        parts = [tool_input[k] for k in ("title", "body") if isinstance(tool_input.get(k), str)]
        return "\n\n".join(parts) if parts else None
    cmd = tool_input.get("command") if name == "Bash" and isinstance(tool_input.get("command"), str) else ""
    if re.search(r"\bgh\s+pr\s+(create|edit)\b", cmd) or writes_pull_via_api(cmd):
        return cmd  # the description is somewhere in the command; reading all of it errs toward refusing
    return None


def handler(event, env):
    tool_input = event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}
    text = description_of(event.get("tool_name") or "", tool_input)
    problems = closing_problems([("the pull request", text)]) if text is not None else []
    if not problems:
        return 0, "", ""
    return 0, config.deny("Words that close an issue:\n" + "\n".join(f"- {p}" for p in problems)), ""


if __name__ == "__main__":
    config.run_hook(handler)
