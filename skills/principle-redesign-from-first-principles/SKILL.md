---
name: principle-redesign-from-first-principles
description: "Apply when fitting a new requirement into an existing design. Redesign as if the requirement had been there from the start, instead of bolting it on."
---

# Redesign from first principles

*A principle from pstack's core group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

When a new requirement arrives, don't bolt it onto the design you have. Ask what you would build if the requirement had
been known from the first day, and move the design there.

- Read every file the change touches and understand the design as it is.
- Ask: "if we were writing this from scratch, knowing this, what would we build?"
- Carry the change through everything that mentions it: types, tests, the design documents, the user's help, the
  examples and the reasons written beside them.
  Code comments count: a comment that still names the old path or the old function is the old story left in place.
- If the new requirement adds a second mechanism beside an existing one that does nearly the same job (a second kind
  of queue, a second start-up path), ask whether one mechanism would serve both.
- Think through the whole redesign, then deliver it in steps that each work.

Example: a billing system that charged per month gains per-day charging. Don't add a "days" setting to the monthly
code; redesign the charge around a period of any length, and update the invoices, the help text and the tests.

## Where it meets the project's rules

- Every document a change touches is brought in line in the same pull request. This principle is the reason: a
  requirement that is bolted on leaves the old story in place elsewhere.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
