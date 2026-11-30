"""SessionStart hook: the project's own lines (`session_start_lines`), a settings-file problem report, and, when
there is no settings file, the one-time pointer to /conductor-setup. Stdout becomes session context."""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import config  # noqa: E402


def handler(event, env):
    cfg = config.load(event, env)
    lines = []
    notice = config.missing_notice(event, env)
    if notice:
        lines.append(notice)
    if cfg["problems"]:
        lines.append("Conductor: .claude/conductor.json has problems (the defaults are used for them): "
                     + "; ".join(cfg["problems"]))
    lines += cfg["session_start_lines"]
    return 0, "\n".join(lines), ""


if __name__ == "__main__":
    config.run_hook(handler)
