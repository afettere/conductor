---
name: principle-fix-root-causes
description: "Apply when debugging. Follow each symptom back to the first place the system went wrong and fix it there. A guard is a fix only when the state it handles is a legitimate one."
---

# Fix the root cause

*A principle from pstack's verification group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

Fix the fault, not the place where it showed up. The root cause is the first place the system did something it should
not, or failed to handle a state it should handle.

- **Reproduce it first.** Ask "why?" until the answer is a wrong decision in the code. When stuck, add logging and read
  the actual state.
- **Ask whether the state that caused the symptom is legitimate.** If it is, handle it where the code broke. If it
  should never exist, a check there hides the bug, so find what produced it. Guards, retries, swallowed errors, clamped
  values and discarded state are the usual ways a bug gets hidden.
- **Fix the pattern, not the one case.** Find every place with the same fault.
- **When a test's fix adds a path only tests use, ask whether users hit the original.** An async copy of a function, a
  smaller data set or a cache can fix the test while the real program still runs the slow or broken path. Find where
  the real program (the server, the client) calls the same code. If it does, the test found a user-facing bug, and
  the test's fix is a guard.
- **Check the fix moved the failure out, not along.** A slow test can fail on more than one limit (say a 20-second
  stretch limit and a 30-second test timeout). A fix that meets one and not the other moves the failure to the next
  limit. Name every limit the symptom can hit, and check each.
- **If finding the deciding fact took a long dig,** propose the cheap, always-on signal (a log line, a check, a test)
  that would have shown it at once.

## Where it meets the project's rules

- An incident becomes a test, a type or a lint rule at the lowest layer that would have caught it. That is the last
  step of fixing a root cause.
- Never weaken a check to get green: raising a time limit to quiet a slow test is a guard, not a fix, unless the time
  is legitimate and measured.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
