---
name: principle-guard-the-context-window
description: "Apply when the context is filling up: large outputs, long files, repeated reads, planning many helpers. Send bulk work to helpers and keep summaries, not raw output, in the main session."
---

# Guard the context window

*A principle from pstack's delegation group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

A session's context window (what it can hold in mind at once) is limited. When it overflows, reasoning gets worse,
earlier detail is summarised away, and work stalls.

- **Send bulk to helpers.** A wide search, a long log or a large file goes to a helper agent that returns the answer,
  not the raw text.
- **Keep summaries in the main session,** not raw payloads: the line that failed, not the whole test log.
- **Size each stage and cap its scope.** Limit the files per stage, set a budget of turns, and count what each tool
  costs (a test run's full output can be thousands of lines; read its tail).
- **Read only the part of a file you need** when you know where it is. Read a file once; read it again only if it
  changed.
- **Ask big tools narrow questions.** `list_events` with `kinds` (for example `["result"]`) and a small `limit`;
  GitHub reads with `minimal_output` or a small `perPage`; `gh ... --jq` to pick the fields you need; `tail` on a CI
  log; `git diff --stat` before a full diff. Never paste a tool's output (a task tree, a diff) back into a reply.
- **Another session's events, a pull request's diff, a CI log or a long issue thread go to a helper** with a narrow
  question, a word limit and a request for evidence (event ids, `file:line`), so its summary can be checked.
- **Don't poll.** A pull request's activity arrives through `subscribe_pr_activity`; a helper or sub-session reports
  when it is done; a check-in is a `send_later`. Waiting is not a reason to read.
- **Ask for short reports.** Sub-sessions and helpers report in at most five lines with a link, and only when
  something changes (pull request ready, merged, blocked, a decision needed, a verdict), never "started" or
  "understood"; the detail goes on GitHub.
  Every message sent or received stays in the context, and each wake-up adds to it.
- **Hand off before it fills.** `get_session` shows a session's context use. Past about three quarters full with work
  left, write the state down (an issue comment, the `session-handoff` skill) so a fresh session can carry on.

## What a trial found

Five orchestrators (the sessions that each run an epic and start sub-sessions) were read for this principle. By early
afternoon four were 50 to 68% full; one was about three wake-ups from compacting (replacing its older conversation
with a summary). The causes, largest first:

1. **Reading every peer message in full.** One orchestrator's notification reads alone came to 340,000 characters,
   a third of it the same safety preamble repeated on each read.
2. **About 35,000 tokens added on each wake-up** that the session's events don't account for. A brief can't change
   that, but fewer wake-ups (short, batched reports; no polling) do.
3. **Raw reads in the main session:** whole issue threads at 100 comments a page, 40,000-character CI logs, full
   diffs, other sessions' events, and the epic tree printed four or five times.

What worked: document copies and web research sent to background helpers, `| tail` on checks, and
`subscribe_pr_activity` instead of polling.

## Where it meets the project's rules

- An orchestrator's sub-session brief (the `epic-tree` skill) asks for the same habits.
- Briefs for helpers ask for the same rules, and they list the decisions they need rather than asking the owner (see
  the `decision-card` skill).

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
