---
name: principle-sequence-verifiable-units
description: "Apply to work in several steps (sweeps, moves, runs of similar edits) and to how commits and pull requests are ordered. Break the work into small steps that each end in a state you can check."
---

# Work in checkable steps

*A principle from pstack's verification group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

Order the work as small steps that each end in a state you can check, and don't go on until the current one is green.

In a sweep, a move or a run of similar edits, each step is a bracket: a known-good state, one change, run the check, go
on. Run the check for each step even when a tool makes the edits.

Deliver in the order that proves the work: the failing test first, then the fix; the removal before the reshaping; the
baseline measurement before the change. Each commit stands on its own, and each pull request does one thing.

## Where it meets the project's rules

- Pull requests are separate by design: a pull request that carries another's commits is a condition to resolve before
  merging (see the `merging` rule).

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
