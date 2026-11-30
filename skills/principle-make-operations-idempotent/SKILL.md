---
name: principle-make-operations-idempotent
description: "Apply when designing commands, start-up steps or processing loops that may crash, restart or be retried. Reach the same end state however many times they run and wherever the last run stopped."
---

# Safe to run twice

*A principle from pstack's architecture group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

Design every step that changes state so it reaches the right state however many times it runs and wherever the
previous run stopped.

Work each step out from the state that exists, not from what the last run meant to do: read the current state, compare
it with the goal, and apply only the difference.

Anything a run leaves behind (a lock, a temporary file, a half-written record, a claimed job) must be recognisable as
stale by the next run, by evidence that holds wherever the last run stopped. Write to a temporary path and rename it into
place.

The test: what happens if this runs twice? What if the last run crashed at every possible point? If the answer depends
on what was left behind, add a step that reconciles it.

Three places it hides, found in a server's start-up:

- **A first run that writes several things.** Marking something as made (a store's seed, its version, its layout)
  in several separate writes leaves a half-made thing that the next run takes for a finished one. Write them in one
  transaction, or decide "already made" by the key written last.
- **A choice made from "is this the first run?".** If a step keeps its work in a cache only when it started from
  nothing, a run that stopped part-way and started again never keeps it. Decide from evidence that holds wherever
  the last run stopped, not from "nothing was here when I began".
- **Leftovers in your own folder.** Write-then-rename keeps a reader from seeing half a file, but a run killed between
  the two steps leaves the temporary file. If only one process writes the folder, delete its temporary files when it
  opens.

Prove it the cheap way: kill the step part-way in a test against the real code (stop the worker, close the store),
run it again, and compare the end state with an uninterrupted run, row for row.

Typical second runs: a server restarts on every deploy, a client reconnects and resends, and a scheduled job can fire
twice.

## Where it meets the project's rules

- Scripts that rebuild a report or a decision record follow this already: running them again changes nothing when
  nothing changed.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
