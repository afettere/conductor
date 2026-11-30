---
name: principles
description: "The index of the working principles adapted from pstack: one line per principle saying when it applies. Read it when sizing, ordering or shaping a piece of work, when reviewing a pull request, or when fixes keep failing; then open the principle that fits."
---

# Principles: when each applies

Each principle is a short skill of its own, `principle-<name>`. Open the one that fits the moment; don't read them all
every time. Where a principle and the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the
project's rule wins. The principles come in pstack's groups: core, architecture, verification, delegation and meta.

## Core

| Principle | Apply when |
|---|---|
| `principle-laziness-protocol` | Refactoring, judging how big a change should be, or tempted to add a layer: the smallest change, each choice made in one place. |
| `principle-foundational-thinking` | Before writing logic: the core types and data shapes first, wrong states impossible to write, who owns shared state. |
| `principle-redesign-from-first-principles` | Fitting a new requirement into a design: build as if it had been there from day one, and update every reference, comments included. |
| `principle-attack-the-premise` | Two or more fixes resting on one assumption have failed the same check: write the assumption and its rival down, and test them against records first. |
| `principle-subtract-before-you-add` | Ordering an addition or rewrite: remove dead code, unused fields and stale comments first. |
| `principle-minimize-reader-load` | Code is hard to follow: count the layers and the hidden state, fold one-caller wrappers, keep names honest. |
| `principle-outcome-oriented-execution` | A planned migration or rewrite: head for the checked end state, no throw-away in-between code (live shared storage in two steps). |
| `principle-experience-first` | A product or scope trade-off: the user's delight over convenience, judged by the project's vision; promise only what the product delivers. |
| `principle-exhaust-the-design-space` | A decision with no precedent or decision yet: two or three small attempts compared side by side before choosing. |
| `principle-build-the-lever` | Any non-trivial work: build the script, test or generator that does or proves it, so it can be run again. |

## Architecture

| Principle | Apply when |
|---|---|
| `principle-boundary-discipline` | Wiring up validation, error handling or adapters: check data where it enters, trust the types inside. |
| `principle-model-the-domain` | Logic that keeps state, or code that branches a lot: put the rules in a data structure. |
| `principle-type-system-discipline` | Designing types or a signature: impossible states unwritable, look-alike values with their own types. |
| `principle-make-operations-idempotent` | Commands, start-up steps or loops that may crash, restart or be retried: the same end state however often they run. |
| `principle-migrate-callers-then-delete-legacy-apis` | A new internal interface replaces an old one: move every caller and delete the old one in the same change. |
| `principle-separate-before-serializing-shared-state` | Two actors might write the same file, branch or key: remove the sharing before adding a lock. |

## Verification

| Principle | Apply when |
|---|---|
| `principle-prove-it-works` | Before saying a task is done: check the real thing, not a stand-in. |
| `principle-fix-root-causes` | Debugging: follow the symptom back to the first wrong decision; a guard is a fix only for a legitimate state. |
| `principle-explain-the-number` | Before trusting a measured number: find what limits it and what else it could be measuring. |
| `principle-test-behavior-not-implementation` | Writing or keeping a test: it must fail when behaviour breaks and survive an internal change. |
| `principle-sequence-verifiable-units` | Work in several steps: small steps that each end in a checkable state. |

## Delegation and meta

| Principle | Apply when |
|---|---|
| `principle-guard-the-context-window` | The context is filling: large outputs, long files, other sessions' events, many peer messages, a fan-out to plan. Send bulk reading to helpers, ask tools narrow questions, don't poll, ask for short reports. |
| `principle-never-block-on-the-human` | Tempted to ask the owner "should I?": sort the question first. A choice a later pull request can undo is decided and recorded as provisional; only the owner's own decisions go on cards, after the ready work is started, never in plain text. |
| `principle-encode-lessons-in-structure` | The same instruction or correction appears a second time: hold it with a type, lint rule, test, hook or script, then take the text out of briefs. |

## Using them in a review

For each principle that applies, name it, the change it would have made, and a `file:line`; say "none" where none
would have changed anything. In the trial on three merged pull requests (a server change, a client change and a CI
change), the principles about the shape of code (laziness, foundations, redesign, subtract, reader
load) and experience-first found things to fix; the principles about how work is run (attack the premise, outcome,
design space, lever) mostly showed what the pull requests had already done well, and matter most while doing the work.

## Adding a row

A new principle gets one row here, under its pstack group.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
