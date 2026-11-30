---
name: principle-build-the-lever
description: "Apply to any work that is more than trivial: edits, moves, analyses, checks. Build the tool that does it or proves it (a script, a generator, a check, a skill the helpers follow) instead of working by hand."
---

# Build the lever

*A principle from pstack's core group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

When the work is more than trivial, build the tool that does it (a script, a code change made by a program, a
generator, a check that can be run again) instead of doing it by hand. The bar is triviality, not repetition: skip the
tool only for a couple of obvious edits.

- Do the first piece by hand, then build the tool and prove it by running it again on that piece. Make it safe to run
  twice.
- A tool that always gives the same result beats sending many helpers. When you do send helpers, write the recipe, the
  way each result is checked and the limits as one brief they all read.
- This principle produces a file. No script, generator, check or brief in the pull request means it wasn't applied.
  Commit it when the work outlives the session, in the project's tools or checks folder.
- Build the smallest script that does or proves the job, never a framework.
- A measurement worth keeping becomes a test anyone can run (a time limit, the same result from two paths), and an
  incident becomes a check at the lowest layer that would have caught it.

## Where it meets the project's rules

- "Run it yourself first: automate before asking" (see the `decision-card` skill) is this principle applied to the
  owner's time.
- The tool is also what a reviewer can run again; say in the pull request how to run it.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
