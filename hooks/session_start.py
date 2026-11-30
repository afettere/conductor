"""SessionStart hook: the project's own lines (`session_start_lines`), a settings-file problem report, and, when
there is no settings file, the one-time pointer to /conductor-setup. Stdout becomes session context."""
import os, shlex, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import config  # noqa: E402


def git_identity(ident, env):
    """Make this session's commits carry `ident` through the session environment file; one line saying what happened."""
    name, email = ident["name"], ident["email"]
    envfile = env.get("CLAUDE_ENV_FILE")
    if not envfile:
        return (f"Conductor: commit as {name} <{email}> (settings key `agent_git_identity`); this session has no "
                f"environment file, so set GIT_AUTHOR_NAME, GIT_AUTHOR_EMAIL, GIT_COMMITTER_NAME and GIT_COMMITTER_EMAIL "
                f"on each commit.")
    try:
        with open(envfile, "a", encoding="utf-8") as f:
            for key, value in (("AUTHOR_NAME", name), ("AUTHOR_EMAIL", email), ("COMMITTER_NAME", name), ("COMMITTER_EMAIL", email)):
                f.write(f"export GIT_{key}={shlex.quote(value)}\n")
    except OSError:
        return f"Conductor: could not write {envfile}; commits will not carry {name} <{email}> unless you set it."
    return f"Conductor: commits in this session are authored and committed as {name} <{email}> (settings key `agent_git_identity`)."


def handler(event, env):
    cfg = config.load(event, env)
    lines = []
    notice = config.missing_notice(event, env)
    if notice:
        lines.append(notice)
    if cfg["problems"]:
        lines.append("Conductor: .claude/conductor.json has problems (the defaults are used for them): "
                     + "; ".join(cfg["problems"]))
    vocab = cfg["label_vocabulary"]
    if vocab and not os.path.isfile(os.path.join(config.project_dir(event, env), vocab)):
        lines.append(f"Conductor: settings key `label_vocabulary` names {vocab}, which does not exist, so labels are not checked.")
    ident = cfg["agent_git_identity"]
    if ident:
        lines.append(git_identity(ident, env))
    lines += cfg["session_start_lines"]
    return 0, "\n".join(lines), ""


if __name__ == "__main__":
    config.run_hook(handler)
