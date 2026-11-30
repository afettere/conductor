"""PreToolUse hook on Bash: the conductor runs no commands, the desk does (ARCHITECTURE.md, lesson 2). Refuses Bash in
the session whose id is `conductor_session`. Any other session, or no setting, runs freely."""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import config  # noqa: E402

REASON = ("Refused (Conductor plugin): the conductor runs no commands. Hand this to the desk session "
          "(send_message to the `desk_session` in .claude/conductor.json) or to an orchestrator.")


def handler(event, env):
    if event.get("tool_name") != "Bash":
        return 0, "", ""
    cfg = config.load(event, env)
    me, conductor = config.session_id(event, env), config.norm(cfg["conductor_session"])
    if me and conductor and me == conductor:
        return 0, config.deny(REASON), ""
    return 0, "", ""


if __name__ == "__main__":
    config.run_hook(handler)
