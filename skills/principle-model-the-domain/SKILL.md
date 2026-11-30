---
name: principle-model-the-domain
description: "Apply when writing logic that keeps state, or when code branches a lot or repeats an assumption about a shape across files. Put the rules of the domain in a data structure instead of scattered conditions."
---

# Model the domain

*A principle from pstack's architecture group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

Put the domain's rules in a data structure instead of spreading them across conditions. The right structure makes
impossible states impossible to write down and removes branches.

Reach for a state machine instead of scattered true/false flags or stage checks; a typed model instead of loose
parameters; a map, a registry or a union of kinds instead of branches spread across files; one function that applies
each change instead of changes made here and there; and an index, a queue or a normalised collection where the way the
data is read calls for it.

Don't force it. Keep plain code when the shape is clear, local and unlikely to grow, and distrust an abstraction that
adds a layer without removing branches or impossible states.

The sign it was skipped: a feature that adds one more branch to an if/else chain, or a second flag that has to stay in
step with the first. Products, plans and their versions are better as data than as code paths.

A start-up or a life cycle spread across a stored flag, a row count and several fields in memory is this sign too.
Name the stages (new, claimed, stored, ready) and write each change of stage at once.

## Where it meets the project's rules

- A better version of a thing is a new entry in the data, never an edit of the old one in place, where the project
  says so.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
