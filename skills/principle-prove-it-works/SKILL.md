---
name: principle-prove-it-works
description: "Apply after finishing a task, before saying it is done. Check the real thing (run the program, read the actual value, look at the diff), not a stand-in such as \"the tests pass\" or \"it compiles\"."
---

# Prove it works

*A principle from pstack's verification group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

Check every result against the real thing: run the program and use the feature, read the actual value, look at the diff.
Stand-ins don't count: a file's date, a report from a helper, a cached result, "it compiles", "the tests pass". When a
check fails, suspect the way you looked before you suspect the system.

- **For a running service,** that means starting it from your checkout with a client talking to it, and saying in the
  pull request what you saw. Screenshots go to the owner as files, not paths.
- **Check the claim as it is written, under the conditions it names.** If a pull request's title says "stops failing on
  busy machines", a green run on a quiet machine checks something else. Make the condition happen (run the test while the
  machine is loaded, or under a slower setting), or say plainly that it wasn't made. A pull request that measured one
  limit on a fast machine and said it had fixed failures on busy ones saw the next merge-queue runs fail the same tests
  on the other limit.
- **"The checks are green" is a report, not a check.** Point to the run that shows it (the CI run on the head
  commit), or say it was run locally and on which commit.
- **Script the check when you can.** A script that repeats the comparison beats a one-off look. Keep its output where
  the owner can see it, and commit the script when the trail must be checked later.
- A project that has verify skills (recipes that launch the program for real) should use them: they are the scripted
  way to do this.

## Where it meets the project's rules

- Try a fix the way the owner runs it: the real thing is the owner's version and set-up.
- The project's checks are needed but not enough: they are the tests, not the running product.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
