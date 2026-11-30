---
name: principle-foundational-thinking
description: "Apply before writing logic: choosing the core types and data structures, ordering set-up work before features, and asking what two actors share. Get the data's shape right so the code after it is obvious."
---

# Foundational thinking

*A principle from pstack's core group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

Get the shape of the data right before writing logic. Define the core types early, follow every way the data is read
and written, and pick structures that fit the common paths. Remove repetition in the structure, not in every line.

- **Make wrong states impossible to write.** Two optional fields that can both be set, or both be missing, push every
  reader to guess; a tagged union (`kind: 'refund' | 'charge'`) says it once. A cast (`as`) that turns one shape into
  another to reuse a function usually means the function's type should be widened instead.

- **Before two actors share state, ask what happens if the other one changes it at the same moment.** Two actors are
  often a user's browser and the server, two users of one account, or two sessions editing the same file. If the
  answer is not "nothing", keep them apart (see the principle `principle-separate-before-serializing-shared-state`).
- **Set-up work comes first.** What helps every later step (a check, a test harness, a shared type) goes in before the
  feature, after dead code is removed. Keep each commit small and about one thing.

## Where it meets the project's rules

- A message format between a client and a server that other versions of the client still use is a risky change: review
  it as one (see the `interrogate` skill).

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
