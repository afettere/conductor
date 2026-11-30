"""PreToolUse hook: a label written to an issue or pull request must be in the project's vocabulary (settings key
`label_vocabulary`, the path of a JSON file).

GitHub creates any label it is handed, so a typo makes a new label nobody reads. The file holds
`{"labels": ["bug", "needs-owner"], "patterns": ["^area:[a-z-]+$"]}`: a label is allowed when it is listed or matches
a pattern (a full-match regular expression). Read: `gh issue|pr create|edit` with `--label`/`-l`/`--add-label`,
`gh label create`, `gh api` with `labels[]=` or `labels=` fields or a `name=` field on a labels path, and the GitHub
tools' `labels`. Removing a label is never refused. Idle with no `label_vocabulary`; fails open.
"""
import json, os, re, shlex, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import config  # noqa: E402

LABEL_TOOLS = {"mcp__github__issue_write", "mcp__github__create_issue", "mcp__github__update_issue",
               "mcp__github__create_pull_request", "mcp__github__update_pull_request"}


def load_vocabulary(rel, event, env):
    """(labels set, compiled patterns) from the vocabulary file, or None when it can't be read."""
    try:
        with open(os.path.join(config.project_dir(event, env), rel), encoding="utf-8") as f:
            data = json.load(f)
        labels = set(data.get("labels", []))
        patterns = [re.compile(p) for p in data.get("patterns", [])]
        if not all(isinstance(x, str) for x in labels):
            return None
        return labels, patterns
    except (OSError, ValueError, AttributeError, TypeError, re.error):
        return None


def labels_in_command(cmd):
    """The labels a shell command writes."""
    try:
        toks = shlex.split(cmd, comments=False)
    except ValueError:
        return []
    out, i = [], 0
    # a label flag writes only on create/edit (`gh issue list --label x` is a filter)
    is_gh = any(toks[j:j + 1] == ["gh"] and toks[j + 1:j + 2] in (["issue"], ["pr"]) and toks[j + 2:j + 3] in (["create"], ["edit"])
                for j in range(len(toks)))
    while i < len(toks):
        t, nxt = toks[i], toks[i + 1] if i + 1 < len(toks) else ""
        for flag in ("--label", "--add-label", "-l"):
            if is_gh and t == flag:
                out += [x for x in nxt.split(",") if x]
            elif is_gh and t.startswith(flag + "=") and flag != "-l":
                out += [x for x in t.split("=", 1)[1].split(",") if x]
        if t in ("-f", "-F", "--field", "--raw-field") or t.startswith(("-f", "-F")) and len(t) > 2 and "=" in t:
            field = nxt if t in ("-f", "-F", "--field", "--raw-field") else t[2:]
            m = re.match(r"labels(?:\[\])?=(.*)$", field)
            if m:
                out += [x for x in re.split(r",", m.group(1).strip("[]\"'")) if x]
        if t == "label" and i > 0 and toks[i - 1] == "gh" and nxt == "create" and i + 2 < len(toks):
            out.append(toks[i + 2])
        i += 1
    if re.search(r"\bgh\s+api\b[^|;&]*repos/[^\s/]+/[^\s/]+/labels(?:\s|$)", cmd):
        for m in re.finditer(r"(?:-f|-F|--field|--raw-field)\s+['\"]?name=([^'\"\s]+)", cmd):
            out.append(m.group(1))
    return out


def labels_of(event):
    name, ti = event.get("tool_name"), event.get("tool_input")
    if not isinstance(ti, dict):
        return []
    if name == "Bash" and isinstance(ti.get("command"), str):
        return labels_in_command(ti["command"])
    if name in LABEL_TOOLS and isinstance(ti.get("labels"), list):
        return [x for x in ti["labels"] if isinstance(x, str)]
    return []


def handler(event, env):
    cfg = config.load(event, env)
    if not cfg["label_vocabulary"]:
        return 0, "", ""
    labels = labels_of(event)
    if not labels:
        return 0, "", ""
    vocab = load_vocabulary(cfg["label_vocabulary"], event, env)
    if vocab is None:
        return 0, "", ""
    known, patterns = vocab
    bad = sorted({x for x in labels if x not in known and not any(p.fullmatch(x) for p in patterns)})
    if not bad:
        return 0, "", ""
    return 0, config.deny(f"Refused (Conductor plugin): not in the label vocabulary ({cfg['label_vocabulary']}): "
                          f"{', '.join(bad)}. GitHub would create each as a new label. Use a listed label, or add it "
                          "to the vocabulary file in its own change."), ""


if __name__ == "__main__":
    config.run_hook(handler)
