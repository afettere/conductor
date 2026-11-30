---
name: show-me-your-work
description: "Keep a decision trail a reviewer can read for long or unattended work: a tab-separated log with one row per decision (what, why, evidence, result), checked against what really happened before handing back. Use for /show-me-your-work, long runs, or work the owner reviews after stepping away."
---

# show-me-your-work

Keep one log of the decisions made during a piece of work, so the owner or a reviewer can follow it afterwards.

## The format

One tab-separated file, one row per decision, each cell on one line. Evidence is a pointer, not prose. Columns:

- **ts:** the time, in the time zone of settings key `time_zone`, with its offset (`2026-11-23T14:02-07:00`), as the
  owner reads it; read from `TZ=<that zone> date`, never estimated.
- **phase:** the stage or strand of the work.
- **decision:** what was chosen or done, in one line.
- **why:** the reason, in plain words. If a principle drove it, say the principle in words, not as a tag.
- **evidence:** a link or path that proves it: a commit, a pull request number, a `file:line`, a screenshot or a
  log. Never a paragraph.
- **result:** what came of it: `tests green`, `reverted`, `screenshots match`, `not known`, `open`.

For example:

```
ts	phase	decision	why	evidence	result
2026-11-23T14:02-07:00	frame	counted the work first: 26 modules, about 3 hours	wanted the size before starting a long run	commit 3a9f1c2	found 2 things to settle first
2026-11-23T14:40-07:00	check	ran the docs test with one credit line removed	to see the new check go red before trusting it	tests/docs.test.js:41	red as expected, then green
2026-11-23T15:15-07:00	helper	threw out a helper's summary because its screenshots were blank	checked the real files instead of trusting its report	worktree reset	redone; brief tightened
```

## Logging a row

Write each row the way you'd tell a colleague what you did. Use the helper:

```
${CLAUDE_PLUGIN_ROOT}/skills/show-me-your-work/scripts/log.sh <logfile> <phase> <decision> <why> <evidence> <result>
```

It stamps the time (in the zone of settings key `time_zone`, read from `.claude/conductor.json`), writes the header on first use, strips stray tabs and line breaks, and puts a single quote before a
cell that starts with `=`, `+`, `-` or `@`, so a spreadsheet won't run it as a formula.

Log decisions and checkpoints, not every action: a fork chosen, a step finished with its check's result, a change of
course or a revert and what caused it, a blocker found, a check fixed. Skip the obvious.

When a session picks up a log another session wrote, its first row has phase `start` and names the session (its
link), so the reader can tell who wrote what.

## Where it lives

By default the log is a working file, not committed: `decisions.tsv` in the scratchpad, or one file per piece of work
when several run at once. Commit it (beside the work, never in the folder of settings key `decisions_dir`, which holds only the owner's
decisions) only when the work is big enough that a reviewer needs the trail to trust the result.

## Rules

- Only add rows. A wrong call gets a new row that replaces it; never edit or delete a row.
- Prefer evidence a committed script produced over a one-off (`principle-encode-lessons-in-structure`).

## Check the log against what happened

Before handing back, read back through this session and walk the log's rows against it: every row matches a real
decision or action, each row's evidence opens and shows what the row claims, and a fork or change of course that shaped
the work but isn't logged is added. Correct the log by adding rows, never by editing them.

## A second model reads the trail

Before handing back, have a helper on a different model from the one that did the work read the log and the session,
and flag what the owner should look at: decisions with weak or no evidence, checks claimed but not shown, choices that
look risky in hindsight, gaps a quick read would miss. It is a scan, not a redo. Today that is another Claude model
(for example `sonnet` or `fable` when `opus` did the work); another vendor's model joins once a review key for such a
model exists (see the `interrogate` skill).

Every reply for work that kept a trail ends with an **Attention** section: `reviewed by <model>` on its own line, then
each flag, pointing at its row. "No flags" is a fine answer; the model's name is not optional.

## Where it meets the project's rules

- The pull request's description is still where the work is explained; the trail backs it up and is linked from it
  when committed.
- The owner's decisions go in the folder of settings key `decisions_dir`, never in a trail.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
