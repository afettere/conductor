---
name: principle-explain-the-number
description: "Apply before trusting, reporting or acting on a number you measured: a speed-up, a slowdown, a frame rate, a start-up time, memory, a test's run time. Find what limits it, and rule out that it measured something else."
---

# Explain the number

*A principle from pstack's verification group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

- **Write down the decision before you run.** Name the result that would change it, and how much the number varies
  between runs anyway. Stop when that variation is larger than the effect.
- **Ask "why not twice as fast?"** Name the resource or the code that limits the result, from a profile or counters
  taken during a run. A guess from reading the code is not a limit.
- **List what else the number could be measuring** (errors, skipped or cached work, code that never ran, one side not
  set up as it runs for real, noise, a part too small to matter) and rule each out with evidence.
- **Keep the run count, the spread and the limit with the number,** in the pull request or the document.
- **Check a stored number's label against its contents.** A file of timings that says "measured on one date, from one
  run" but lists tests written after it holds numbers from several runs. Trust its numbers only as far as you can trace
  each one. When you store new numbers, store the machine's pace beside them (the reference work's reading), or they
  can't be compared with numbers from other machines later.
- **Fetch short-lived records first.** CI's artifacts last a few days and job logs longer: read the oldest first, and
  keep the run numbers you used so someone can check them.

For a speed number, run the `benchmark-checklist` skill if the project has one. CI's build machines are often shared
and busy: a test's time on CI varies with the load, so a time measured there says so.

## Where it meets the project's rules

- A number kept with its limit is the model: a test's time limit is written beside the measurement it came from.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
