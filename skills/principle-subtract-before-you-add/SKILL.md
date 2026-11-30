---
name: principle-subtract-before-you-add
description: "Apply when ordering an addition, a refactor or a rewrite. Remove dead code, checks nothing needs and leftover references first, then build on the simpler base."
---

# Subtract before you add

*A principle from pstack's core group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

When changing a system, remove complexity first, then build. Leave the design a little simpler and more capable than
you found it, behind the same or a smaller surface.

- Removal comes before construction, in the commits and in the pull requests.
- Cut before you polish: reach the minimum first, then improve it.
- Design for how the product is actually used and run, not for edge cases nobody has seen.
- No checks, parsers or guards beyond what the design asks for.
- Keep prompts and skills short: remove instructions that repeat others.
- When a reference adds nothing new, delete it instead of leaving a stub.
- When a change leaves a field nobody reads, or a function only tests still call, delete it in the same pull request,
  or say in its comment why it stays. State that is filled and saved for a feature not built yet either waits for that
  feature or says it is waiting.

## Where it meets the project's rules

- Never subtract a test or a check to make the work easier: weakening a check to get green is forbidden, and an
  example test the owner approved changes only with its behaviour.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
