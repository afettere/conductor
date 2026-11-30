---
name: principle-minimize-reader-load
description: "Apply when reviewing or shaping code that is hard to follow. Count the layers between a question and its answer and the hidden state a reader must hold; fold away one-caller wrappers and shrink what can change."
---

# Minimise reader load

*A principle from pstack's core group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

Reader load is the work a reader does to understand code. It has two parts: the layers to follow between a question and
its answer, and the hidden or changing state to keep in mind. Keep both small.

- **Fold layers that only pass things along:** a wrapper with one caller, an adapter with no second version, a method
  that only calls another. Inline them.
- **Shrink what can change:** a returned value over a changed one, a local over a field, a field over module state,
  module state over a global. Work a value out where it is needed instead of keeping two copies in step.
- **State a rule once, where data comes in,** not again in every place that uses it.
- **Keep names honest.** One word, one meaning: don't give a word the code already uses a second meaning, and rename a
  function when its job changes (a `loadFromCache` that now loads from somewhere else first misleads).
- **Put constants where a reader looks:** beside the others of their kind, not in the middle of the imports.

The test: can a new employee answer "where does this value come from?" and "what can change it?" in under 30 seconds?
If not, cut layers or cut state.

## Where it meets the project's rules

- This is "write for a new employee" applied to code.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
