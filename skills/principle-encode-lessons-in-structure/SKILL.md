---
name: principle-encode-lessons-in-structure
description: "Apply when you catch yourself writing the same instruction a second time, or see the same correction again. Turn the rule into a check, a lint rule, a test, a type or a script instead of more text."
---

# Put lessons into checks

*A principle from pstack's meta group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

When the same instruction is written twice, or the same mistake is corrected twice, turn the rule into structure: a
test, a lint rule, a type, a check in CI or a script. A rule that a machine holds can't be forgotten.

- If the lesson needs judgment and can't be checked by a machine, make the instruction more prominent and add an example
  of the mistake it prevents.
- **If the fix is structural, use only the structural fix.** The instruction was the symptom; don't keep both.

## Where it goes

Use the lowest layer that would have caught it:

1. **A type or a lint rule,** when the code itself can rule the mistake out.
2. **A test,** when it is about the repository's files (for example, a test that every document states times in the
   owner's time zone).
3. **A hook,** when it is about what a session does (for example, search for an existing issue before filing one;
   check a pull request's closing words).
4. **A script,** when it is a step a session must run, kept in the project's tools folder.
5. **Text,** only when it needs judgment. Keep it in one place, point to it from elsewhere, and add an example of
   the mistake.

Once a check holds the rule, take the instruction out of prompts and briefs, leaving at most a one-line pointer.

## What a trial found

Restart prompts and briefs sent to orchestrators and their sub-sessions were compared. Eighteen instructions appeared
in two or more of eight texts. Thirteen could become a hook, test or script: for example the list of commands never to
run (force-push, squash-merge, deleting a worktree, piping a download into a shell) as a hook; "run the project's
checks before pushing" as one command that a push hook checks; the epic claim comment as a script. Some needed no
structure at all, only deleting: "read `CLAUDE.md` first" is repeated in every brief, though `CLAUDE.md` loads by
itself.

## Where it meets the project's rules

An incident becomes a test, type or lint rule at the lowest layer that would have caught it; the project's
instructions file gains a rule only when no check can hold it, and stays short. A skill that mines a session's
repeated corrections for exactly this is a good companion.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
