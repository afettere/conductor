---
name: principle-attack-the-premise
description: "Apply when two or more fixes that rest on the same assumption have failed the same check. Write the assumption down and test it directly before writing another fix that relies on it."
---

# Attack the premise

*A principle from pstack's core group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

When two or more fixes that share one assumption have failed the same check, suspect the assumption, not the fixes.

- **Write the assumption down:** the one sentence every failed fix took for granted. For example: "the test times out
  because building the fixtures is slow".
- **Test it before the next fix.** Find an observation that would come out differently if the assumption were false,
  and make it. Look at how the failures are spread (which test, which machine, which seed, what time of day), not only
  at how large they are.
- **If the evidence goes against it,** look for what the failures have in common that the assumption did not predict.
  If one part always ends up on the losing side, change what puts it there instead of adding something that cleans up
  after it.

Do not start the next fix until the assumption is written down and tested. Put both in the pull request or the issue,
so the next session does not try the same idea a third time.

## A worked example: tests hitting their time limits on CI

Tests kept hitting their time limits on CI. Fix after fix made single tests "give way" or wait longer, all resting on
"the tests are slow". The rival was "the build machines are oversubscribed" (more processors promised to jobs than the
machine has). The two disagree on where failures land, so the trial read the CI provider's job records (no re-runs) and
grouped the test jobs by machine:

- The two dedicated servers, with 1.5 times their processors promised, failed about one test job in four. The cloud
  machines, with exactly their processors promised, failed 4 of 690, none of them on a time limit.
- The same tests on the same commit failed in 8 to 11 minutes on a dedicated server and passed in about 3 minutes on a
  cloud machine.
- Failures rose with the number of jobs already running on the same machine (14% with 0 to 2 others, about a third
  with 3 to 6).
- In a failed job every test file was slower by the same factor (about 2.3 to 2.6 times its usual time), not just a few
  files.

The premise did not hold: the machines were. Fixing single tests cleaned up after the cause instead of changing it,
which here meant fewer jobs per machine.

The method to copy: name the rival, pick the observation the two disagree on (here: which machine, how busy), and read
it from records that already exist before writing another fix.

## Where it meets the project's rules

- Try a fix the way the owner runs it: that is one test of a premise, that the failure you see is the one the owner
  sees.
- An intermittent test failure on CI may be the build machines, not your change. That too is a premise to test, not to
  assume.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
