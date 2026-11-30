"""The one reader of the project's settings file, `.claude/conductor.json` (ARCHITECTURE.md, "The settings file").

Every hook reads settings through `load()` and nothing else. A missing file gives the defaults and `found=False`;
`missing_notice()` then says once per project how to run `/conductor-setup`. A bad value is reported in `problems`
and replaced by its default, so a typo in the file never stops a hook.
"""
import json, os, re, tempfile

DEFAULTS = {
    "owner_name": "the owner",
    "owners": [],
    "time_zone": "UTC",
    "repo": None,
    "coordination_issue": None,
    "inbox_url": None,
    "decisions_dir": "docs/decisions",
    "conductor_session": None,
    "desk_session": None,
    "orchestrator_sessions": [],
    "handover": {"restart_prompt_at": 0.5, "fresh_session_at": 0.7},
    "claim_live_hours": 2,
    "overnight_pause": {"enabled": True},
    "merge": {"auto_merge": True, "codeowners_wait": True, "no_review": False, "draft_prs": True},
    "claim_branch_pattern": None,
    "dedup": {"near_duplicates": True, "pr_file_overlap": True, "similarity": 0.6},
    "label_vocabulary": None,
    "ranking": {"command": None, "file": None},
    "stop_check": {"fetch": True, "signature_check": False},
    "time_label": None,
    "reply_format": {"check_time_label": True, "check_issue_links": False},
    "decision_records": {"formatter": None, "inbox_check": None},
    "bash_guards": {"github_poll": True, "pgrep_self_match": True, "background_timeout": True, "secret_file_write": True},
    "background_timeout_minutes": 60,
    "agent_git_identity": None,
    "session_start_lines": [],
    "disabled_hooks": [],
}


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _owners_ok(v):
    """A list of {name, label?, page?}: each name a non-empty string and unique, label and page strings or null."""
    if not isinstance(v, list):
        return False
    names = []
    for o in v:
        if not (isinstance(o, dict) and set(o) <= {"name", "label", "page"}):
            return False
        if not (isinstance(o.get("name"), str) and o["name"]):
            return False
        if not all(o.get(k) is None or (isinstance(o[k], str) and o[k]) for k in ("label", "page")):
            return False
        names.append(o["name"])
    return len(set(names)) == len(names)


def _join(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


CHECKS = {
    "owner_name": lambda v: isinstance(v, str) and v,
    "owners": _owners_ok,
    "time_zone": lambda v: isinstance(v, str) and v,
    "repo": lambda v: v is None or (isinstance(v, str) and re.fullmatch(r"[\w.-]+/[\w.-]+", v)),
    "coordination_issue": lambda v: v is None or (isinstance(v, int) and not isinstance(v, bool) and v > 0),
    "inbox_url": lambda v: v is None or isinstance(v, str),
    "decisions_dir": lambda v: isinstance(v, str) and v,
    "conductor_session": lambda v: v is None or (isinstance(v, str) and v),
    "desk_session": lambda v: v is None or (isinstance(v, str) and v),
    "orchestrator_sessions": lambda v: isinstance(v, list) and all(isinstance(s, str) for s in v),
    "handover": lambda v: isinstance(v, dict) and all(_is_num(x) and 0 < x <= 1 for x in v.values()),
    "claim_live_hours": lambda v: _is_num(v) and v > 0,
    "overnight_pause": lambda v: isinstance(v, dict) and isinstance(v.get("enabled", True), bool),
    "merge": lambda v: isinstance(v, dict) and all(isinstance(x, bool) for x in v.values()),
    "bash_guards": lambda v: isinstance(v, dict) and all(isinstance(x, bool) for x in v.values()),
    "background_timeout_minutes": lambda v: _is_num(v) and v > 0,
    "agent_git_identity": lambda v: v is None or (isinstance(v, dict) and set(v) == {"name", "email"}
                                                  and all(isinstance(x, str) and x for x in v.values())),
    "decision_records": lambda v: isinstance(v, dict) and set(v) <= {"formatter", "inbox_check"}
                                  and all(x is None or (isinstance(x, str) and x) for x in v.values()),
    "time_label": lambda v: v is None or (isinstance(v, str) and re.fullmatch(r"[A-Za-z]{1,8}", v)),
    "reply_format": lambda v: isinstance(v, dict) and set(v) <= {"check_time_label", "check_issue_links"}
                              and all(isinstance(x, bool) for x in v.values()),
    "stop_check": lambda v: isinstance(v, dict) and set(v) <= {"fetch", "signature_check"} and all(isinstance(x, bool) for x in v.values()),
    "ranking": lambda v: isinstance(v, dict) and set(v) <= {"command", "file"}
                         and all(x is None or (isinstance(x, str) and x) for x in v.values()),
    "label_vocabulary": lambda v: v is None or (isinstance(v, str) and v),
    "dedup": lambda v: isinstance(v, dict) and set(v) <= {"near_duplicates", "pr_file_overlap", "similarity"}
                       and all(isinstance(v[k], bool) for k in ("near_duplicates", "pr_file_overlap") if k in v)
                       and (("similarity" not in v) or (_is_num(v["similarity"]) and 0 < v["similarity"] <= 1)),
    "claim_branch_pattern": lambda v: v is None or (isinstance(v, str) and v.count("{n}") == 1),
    "session_start_lines": lambda v: isinstance(v, list) and all(isinstance(s, str) for s in v),
    "disabled_hooks": lambda v: isinstance(v, list) and all(isinstance(s, str) for s in v),
}


def project_dir(event=None, env=None):
    env = os.environ if env is None else env
    return env.get("CLAUDE_PROJECT_DIR") or (event or {}).get("cwd") or os.getcwd()


def path(event=None, env=None):
    return os.path.join(project_dir(event, env), ".claude", "conductor.json")


def load(event=None, env=None):
    """Settings as a dict: the defaults with the file's valid values over them, plus `found` and `problems`."""
    out = json.loads(json.dumps(DEFAULTS))
    out["found"], out["problems"] = False, []
    try:
        with open(path(event, env), encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        return out
    except (OSError, ValueError) as e:
        out["found"] = True
        out["problems"].append(f"cannot read {path(event, env)}: {e.__class__.__name__}")
        return out
    out["found"] = True
    if not isinstance(raw, dict):
        out["problems"].append("the settings file must hold a JSON object")
        return out
    for key, value in raw.items():
        if key not in DEFAULTS:
            if not key.startswith("$") and key != "comment":
                out["problems"].append(f"unknown key {key!r}")
        elif not CHECKS[key](value):
            out["problems"].append(f"bad value for {key!r}: {value!r}")
        elif isinstance(DEFAULTS[key], dict):
            out[key] = {**DEFAULTS[key], **value}
        else:
            out[key] = value
    _normalise_owners(out, raw)
    if out["merge"].get("no_review"):
        out["merge"]["codeowners_wait"] = False  # no review of any kind, so no code-owner wait either
    return out


def _normalise_owners(out, raw):
    """`owners` is the list of record; `owner_name` is how the owners are named in one phrase.

    One owner may be given as just `owner_name` (the old form): it becomes a one-item `owners` list. With `owners`
    set, `owner_name` is built from the names unless the file sets it itself.
    """
    if out["owners"]:
        out["owners"] = [{"name": o["name"], "label": o.get("label"), "page": o.get("page")} for o in out["owners"]]
        if "owner_name" not in raw or "owner_name" in " ".join(out["problems"]):
            out["owner_name"] = _join([o["name"] for o in out["owners"]])
    else:
        out["owners"] = [{"name": out["owner_name"], "label": None, "page": None}]


def owners(cfg):
    """The owners as a list of {name, label, page}; always at least one."""
    return cfg["owners"]


def missing_notice(event=None, env=None):
    """The one-time line saying how to set the plugin up, or "" when the file exists or it was already said here."""
    if load(event, env)["found"]:
        return ""
    marker = os.path.join(tempfile.gettempdir(), "conductor-notice-" + re.sub(r"\W", "_", project_dir(event, env)))
    if os.path.exists(marker):
        return ""
    try:
        open(marker, "w").close()
    except OSError:
        pass
    return "Conductor: no .claude/conductor.json here, so its hooks are idle. Run /conductor-setup to create it."


def session_id(event=None, env=None):
    """This session's id, normalised so `session_01X`, `cse_01X` and `01X` compare equal; None when unknown."""
    env = os.environ if env is None else env
    return norm(env.get("CLAUDE_CODE_REMOTE_SESSION_ID") or (event or {}).get("session_id"))


def norm(session):
    if not session:
        return None
    m = re.search(r"(01[A-Za-z0-9]{20,})", session)
    return m.group(1) if m else session


def run_hook(handler):
    """Run a hook's `handler(event, env) -> (exit_code, stdout, stderr)` as Claude Code does: JSON on stdin.

    A hook fails open: an event it cannot read, or an error inside it, lets the call through.
    """
    import sys
    try:
        event = json.loads(sys.stdin.read() or "{}")
        if not isinstance(event, dict):
            event = {}
    except ValueError:
        event = {}
    name = os.path.splitext(os.path.basename(sys.argv[0]))[0]
    if name in load(event, os.environ)["disabled_hooks"]:
        sys.exit(0)  # the project runs its own hook for this (settings key `disabled_hooks`)
    try:
        code, out, err = handler(event, os.environ)
    except Exception:
        code, out, err = 0, "", ""
    if out:
        sys.stdout.write(out if out.endswith("\n") else out + "\n")
    if err:
        sys.stderr.write(err if err.endswith("\n") else err + "\n")
    sys.exit(code)


def deny(reason):
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                              "permissionDecisionReason": reason}})
