---
name: principle-laziness-protocol
description: "Apply when refactoring, judging how big a diff is, or tempted to add a layer, an abstraction or a new setting. Prefer deleting code and the smallest change that solves the problem."
---

# Laziness protocol

*A principle from pstack's core group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

Make the smallest change that solves the problem. Fewer lines beat tidy-looking boilerplate.

- **Make each choice once.** When the same decision shows up in several places (a limit, a price, a rule about who may
  do what), put it in one place and pass the answer along; a second copy in code is a second place to forget.
  Text one file writes and another file looks for (a message a counter matches, a label a test finds) is a choice
  too: export it once and import it, or a rewording silently breaks the reader.
- **Prefer deleting to adding.** Before writing a helper, look for one that already exists. Before adding an option,
  ask whether anyone will ever set it.
- **Keep the diff small.** A reviewer, and the owner, read every line. A pull request that does one thing is easier to
  check, to merge and to undo.

## Where it meets the project's rules

- "One home for each fact" is the same idea applied to the documents.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
