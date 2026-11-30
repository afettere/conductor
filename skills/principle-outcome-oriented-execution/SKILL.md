---
name: principle-outcome-oriented-execution
description: "Apply during a planned rewrite or move with clear stages. Head for the target design; don't keep every step in between smooth with throw-away compatibility code."
---

# Aim at the end state

*A principle from pstack's core group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

Aim at the end state you can check, rather than keeping every step on the way perfectly smooth.

Keeping each intermediate step fully working often means temporary compatibility code, and temporary code tends to
stay. Head for the target design and prove it is right at clear checkpoints.

- The end state's correctness matters more than a smooth path to it.
- Breakage between checkpoints is acceptable when it is planned, limited in scope and can be undone.
- Use this only for planned rewrites and moves with stages written down. Say where breakage is acceptable.
- Keep the checks that matter running on the parts being changed, and run every check at the end.

## Where it meets the project's rules

- Every pull request still passes the project's checks before it is pushed, and the main branch should always be
  deployable. "Breakage between checkpoints" means inside a branch or behind a stage of a plan, never on the main
  branch.
- Where saved state can simply be reset, a change of saved state needs no carry-over code unless the owner asks for one.
- Shared storage that a running server still reads is different from resettable test data. Where old and new servers
  overlap during a deploy, change stored data in two steps: add the new shape first, remove the old one in a later pull
  request. Breaking a live server mid-deploy is not allowed.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
