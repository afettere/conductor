---
name: blast-radius
description: "Find what a change could break elsewhere before it ships, beyond the diff, and prove the one fact that makes it safe by running real code instead of writing it up. Use for \"blast radius of X\", \"what could this break\", \"is this safe to merge\", a small change you don't trust, a change to a version number or format other code reads, a change to a stored format, or a data reset."
---

# blast-radius

Find what a change breaks somewhere else, before it ships. It goes with `how` (what the code does) and `why` (why it
is shaped that way); this one says what it breaks elsewhere.

Listing the callers is not the job: a search finds those in a second. The job is the breakage a search won't show.

## Don't trust your own write-up

A write-up that sounds right reads as convincing whether or not it is true. So find the one or two facts the change's
safety depends on, and prove them by running code.

**How sure are you?** For each such fact, get as far down this list as is cheap, and say where you stopped:

1. You said so. Worth nothing on its own.
2. You pointed at the line: a real `file:line`, or the library's own source.
3. You showed the bad case can't happen: you walked the failure step by step and it doesn't get there.
4. You ran it: a script or test that calls the real code and fails loudly if you are wrong.
5. You reproduced it in the running program.

Step 4 is usually one small test file that opens the real thing (a real store in a temporary folder, the real
module) and calls the exact function you are worried about. Put it where the project's test runner looks, run it,
paste the output, then move the file to your scratchpad. A trial test is not committed unless it is worth keeping as a
real test, and then it goes in its own pull request. To prove something about another pull request's code, check its
head out in a separate worktree (`git worktree add`, removed afterwards with `git worktree remove`) and link the
installed dependencies from your own checkout.

If a fact is false, that is the finding. Say so first.

## Steps

1. **Read the change:** the diff, what it adds, changes and deletes, and what it now does differently, including what
   the diff doesn't spell out. Read the description and the tests it changes too: a fixture that sets something by
   hand is often where an assumption hides. In one trial, a pull request's tests gave each new account three records by
   hand, and the real server gave it none.
2. **Find the one fact it is safe because of.** Most changes that look risky are safe because of a single fact, such as
   "this only drops cache entries that are already dead". If that fact holds, most risky cases clear at once. Spend your
   time here, not on a long list of maybes.
3. **Look where a search stops.** Read the source of the library you call, at its pinned version. Work out when things
   run (promise callbacks, a server's tick, a reconnect). Follow what a symbol search misses: the JSON a message
   carries between a client and a server, a database column, a stored or saved format, another program reading the same
   message, a setting in a config file, code three steps downstream. These are the places a search misses most
   often:
   - **Stored data and its version.** A stored row is usually never rewritten, so a version bump reaches only new data;
     anything computed from old data at run time follows the new version while the stored data keeps the old one.
   - **One-time set-up.** A step that "does nothing once it has run" keeps its old result whatever the version.
   - **Caches** keyed by a version or a path, and what deletes them.
   - **Backups and restores.** A start-up that restores a missing store from a backup brings back what you deleted;
     a reset has to change the backup location too.
   - **Rows that ride along in the same store.** Accounts, ledgers and claims in one file are lost or kept together.
   - **Old save formats and clients** that rebuild state with their own code, not the code you changed.
   - **Background jobs reading the same state:** schedulers, workers, retries and anything started on a timer.
   - **Values that mean "none":** a level, count or id of `0` read as missing (`!x.level`, `x.level || 1`,
     `TABLE[level - 1]`).
4. **Be honest about each risk:** a real chance of it happening and a real cost if it does. Keep the risks you
   confirmed; list the ones you checked and cleared separately. Cite real `file:line` places. A search that finds
   nothing is still an answer. Never make up a caller or an interface.
5. **Prove the one fact:** write a script or test that runs the real code, run it, and paste what happened.
6. **For a big or wide change,** ask more than one model the same question and merge the answers (`arena`, or
   `interrogate` for a risky change, once they exist), or give a helper from the Agent tool the question and the code,
   not your conclusion. Different models catch different real bugs. A helper's report is a claim: re-open its key
   `file:line` yourself before you post it.

**Read the hosted CI before running anything.** List the check runs for the change's head commit
(`gh api repos/<repo>/commits/<head sha>/check-runs --jq '.check_runs[] | "\(.name) \(.status) \(.conclusion)"'`,
with `<repo>` from settings key `repo`). When CI is green there, don't rerun the suite: run only the one script or
test that proves the safety fact, or the one real command for a fact CI doesn't hold (a deploy step, a start-up with
an old store). When a check is red, read that failure first. When CI hasn't run on that head, run what you need
yourself and say so in the hand-back. Nothing here weakens a check; it saves the repeat run.

## What to hand back

- **What it does:** what changed, including the part that isn't obvious.
- **The one fact it is safe because of:** state it, say which step of the list you got it to, and show the proof. If
  you couldn't prove it, say unproven.
- **Risks:** for each, how it breaks, the `file:line`, how likely and how bad, and how to check. Paste the proof for
  the ones that matter.
- **Cleared:** what you checked and why it's fine.
- **Before you merge:** the cheapest test or reproduction that catches the real bug, including the script you wrote.

Post it as a comment on the pull request or issue, ending with the footer `---` /
`_Generated by [Claude Code](https://claude.ai/code)_`. It only reads: never push to the branch you checked, and a fix
it finds becomes its own issue or a comment. A pull request that looks unsafe to merge says so at the top of the
comment, and to whoever is merging it.

## Where it meets the project's rules

- A change to a server, a message format, accounts, storage, security or CI is a risky change: its review uses
  `interrogate`. Use `blast-radius` first, for the one fact.
- The merge rules ask what the merge will carry; this skill asks what it will break.
- A proven defect found outside the change under review, or kept for later, is filed as an issue with a severity, after
  searching for an existing one.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
