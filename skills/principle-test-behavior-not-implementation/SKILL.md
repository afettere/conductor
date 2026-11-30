---
name: principle-test-behavior-not-implementation
description: "Apply when writing, changing or keeping a test. Check what users of the code can observe, so the test fails when that breaks and keeps passing when only the internals change."
---

# Test behaviour, not internals

*A principle from pstack's verification group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

A test is a claim about what users of the code can observe through its interface: values returned, errors raised,
state they can read back, and effects on outside systems. Private helpers, the order of internal calls and data in
between are internals.

Judge each test against two imagined edits:

- **Break the behaviour** (a wrong value, an effect skipped or done twice). If the test still passes, it proves
  nothing. The usual causes are a loose assertion, an expected value worked out by the code under test, and an
  assertion on data the test built itself.
- **Change the internals** and keep every observable result. If the test fails, it is tied to the internals.

Keep a test that catches the first edit and survives the second; rewrite or delete the rest. Drive the code through its
public interface with a concrete input, and take the expected value from the requirement (the design document or the
issue's examples). What an outside service receives is behaviour; a call to an internal helper is not.
Pair "this never happens" with a case where it does. Check the kind of error callers act on, not its message.

**Make the two edits for real when you audit a test, don't imagine them.** In a scratch copy of the main branch (a
second worktree), make one small break in the code the behaviour depends on, run only that test with the project's
test runner, note red or green, then undo it with `git checkout -- <file>` and check `git status` is clean. Do the
same with a change to internals alone. Run it green first, so a red is the break's doing. Commit none of it. Reading
the test is not enough: an approved example can look right and still pass with a range check broken a hundredfold.

Three ways a test goes wrong:

- **"Refused" checked too soon.** A test that says an action was refused, and checks only that nothing changed a few
  steps later, also passes when the action was accepted and isn't finished yet. Wait as long as the action would take
  if it had been accepted, then check nothing changed.
- **Reaching in by name.** A cast such as `module as unknown as { someFunction }`, raw SQL on a column, or a counter
  of internal work ties the test to a name the user never sees. The type checker can't see a cast either, so a
  rename breaks the test while every check stays green. Import what the test needs, or test through the public way in.
- **Paying for a run another test already makes.** When a slow test is audited, look for a faster test that goes red
  on the same break. If one exists, the slow one's cost is buying only what it checks beyond that, and that is what to
  weigh.

How long a test takes for an approved example is the owner's to trade against what it covers; list the trade, don't
make it.

## Where it meets the project's rules

- Approved example tests are the owner's examples turned into tests; they change only with their behaviour, or are
  retired by an owner decision.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
