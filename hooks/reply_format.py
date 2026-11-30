"""Stop hook: checks the format of the turn's last message (settings keys `time_label` and `reply_format`).

- Time label: when `time_label` is set (for example `MT`) and `reply_format.check_time_label` is on (default), every
  clock time in the message ("2:44 PM", "14:05") carries the label right after it ("2:44 PM MT").
- Issue links: when `reply_format.check_issue_links` is on (default off), every `#123` in the message is a link
  (`[#123](https://github.com/<repo>/issues/123)`), so the reader can open it.

Code blocks, code spans, URLs and link text are not read. It blocks once (`stop_hook_active`) and fails open.
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import config  # noqa: E402
from stop_check import last_assistant_text  # noqa: E402

TIME = re.compile(r"(?<![\w:.\-/])(\d{1,2}:\d{2}(?::\d{2})?(?:\s?[AaPp][Mm])?)(?![\w:])")
ISSUE = re.compile(r"(?<![\w/&#\[])#(\d{1,6})\b")


def prose(text):
    """The message without code, URLs and markdown link text."""
    text = re.sub(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n[\s\S]*?(?:^ {0,3}\1[^\n]*$|\Z)", " ", text, flags=re.M)
    text = re.sub(r"(`+)(?!`)[\s\S]*?(?<!`)\1(?!`)", " ", text)
    text = re.sub(r"\[[^\]]*\]\([^)]*\)", " ", text)
    return re.sub(r"https?://\S+", " ", text)


def unlabelled_times(text, label):
    out = []
    for m in TIME.finditer(text):
        if not re.match(r"\s?" + re.escape(label) + r"\b", text[m.end():m.end() + len(label) + 2]):
            out.append(m.group(1))
    return out


def unlinked_refs(text):
    return ["#" + n for n in ISSUE.findall(text)]


def handler(event, env):
    if event.get("stop_hook_active") is True:
        return 0, "", ""
    cfg = config.load(event, env)
    if not cfg["found"]:
        return 0, "", ""
    text = last_assistant_text(event.get("transcript_path") or "")
    if not text:
        return 0, "", ""
    body, rf, problems = prose(text), cfg["reply_format"], []
    if cfg["time_label"] and rf["check_time_label"]:
        bad = unlabelled_times(body, cfg["time_label"])
        if bad:
            problems.append(f"time without its label: {', '.join(sorted(set(bad)))}. Write each time as "
                            f"\"<time> {cfg['time_label']}\", read from the clock line, not estimated.")
    if rf["check_issue_links"]:
        bad = unlinked_refs(body)
        if bad:
            base = f"https://github.com/{cfg['repo']}/issues/" if cfg["repo"] else "<issue url>"
            problems.append(f"issue references that are not links: {', '.join(sorted(set(bad)))}. Write each as "
                            f"[#N]({base}N).")
    if not problems:
        return 0, "", ""
    return 2, "", "Fix the format of your last message and send it again:\n- " + "\n- ".join(problems)


if __name__ == "__main__":
    config.run_hook(handler)
