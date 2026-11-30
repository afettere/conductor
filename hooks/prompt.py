"""UserPromptSubmit hook: the clock line on every prompt, then the claim note for any `#n` the prompt names.

The clock line is `Now: Sun 29 Nov 2026, 2:44 PM MST (America/Denver)` in the settings' `time_zone` (with `time_label` set, that label, for example `MT`, replaces `MST`), so a session
never estimates a time it reports. KIT_NOW_EPOCH (seconds) stands in for the clock in tests only. The claim note is
pr_owner.prompt_hook; it never blocks the prompt.
"""
import os, re, sys, time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import config  # noqa: E402
import pr_owner  # noqa: E402


def clock_line(tz_name, epoch, label=None):
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz, tz_name = ZoneInfo("UTC"), "UTC"
    t = datetime.fromtimestamp(epoch, tz)
    return f"Now: {t:%a} {t.day} {t:%b %Y}, {t.hour % 12 or 12}:{t:%M %p} {label or t.tzname()} ({tz_name})"


def handler(event, env):
    cfg = config.load(event, env)
    lines = [clock_line(cfg["time_zone"], float(env.get("KIT_NOW_EPOCH") or time.time()), cfg["time_label"])]
    if re.search(r"#\d", event.get("prompt") if isinstance(event.get("prompt"), str) else ""):
        pr_owner.configure(cfg)
        note = pr_owner.prompt_hook(event, env, datetime.now(timezone.utc))
        if note:
            lines.append(note)
    return 0, "\n".join(lines), ""


if __name__ == "__main__":
    config.run_hook(handler)
