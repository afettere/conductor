---
name: principle-separate-before-serializing-shared-state
description: "Apply when two actors might write the same file, branch, key or state. First remove the sharing; add a lock or a single writer only when one shared target is truly needed."
---

# Separate before you lock

*A principle from pstack's architecture group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

When two actors might write the same file, branch, key or object, first ask whether they need one shared thing or are
each publishing facts of their own. By default, give each actor its own file, key, branch or folder, and combine them
only where they are read. Two workers writing their own field into one shared file is still shared writing.

Only when one shared target is a real requirement, control access in the structure itself: a lock file, a single
writer, steps one after another, or a write that succeeds only if nothing changed since it read. An instruction is not a
lock, and "we need a lock" is a sign to check this first.

The classic case: when every pull request adds a row to one table of decisions, they keep conflicting; each decision
as a file of its own does not. Release-note lines kept as files of their own are the same idea.

A single writer that only the hosting or a comment guarantees ("one machine has the volume", "never share this
folder") is also an instruction. Name it, and add a cheap guard in the code, such as a lock file holding the writer's
process number, refused while that process is alive.

## Where it meets the project's rules

- Several sessions work at once. Before two sessions edit the same document, give each its own file or section.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
