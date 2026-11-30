---
name: needs-owner
description: "List everything that is waiting on the owner across the whole project, from live GitHub state and the decisions log, and put the open decisions in the owner's decisions inbox. Use when the owner asks \"what do you need from me\", \"what's waiting on me\", \"what's on my plate\", or invokes /needs-owner."
---

# needs-owner

The list of **things only the owner can do**: decide, approve, merge, or change a setting. `session-status` covers
one session; this covers the project. It is worked out when asked and stored nowhere, so it cannot go stale.

Settings this skill reads (the project's `.claude/conductor.json`): settings key `repo` (where issues and pull
requests are read), settings key `inbox_url` (the decisions inbox), settings key `decisions_dir` (answered
decisions), settings key `time_zone` (every time written), settings key `merge` (whether a green pull request waits
on the owner or merges itself).

## Gather (live, every run)

1. **Issues that wait on the owner.** Search the open issues of settings key `repo` for those labelled as needing a
   decision (the project's label for it, for example `needs-decision`) or carrying a "Waiting on the owner" note at
   the top. If the project keeps a roadmap, also take its rows marked as waiting on a decision or ready to merge.
   Read the issue itself for the full question before writing a card.
2. **Open questions.** Each lives in its issue: the note says what is asked, the options and the recommendation.
3. **Pull requests.** Open pull requests that are not drafts, whose required checks are green and that will not merge
   themselves wait on a merge (with settings key `merge` having `auto_merge` on, a green pull request merges by
   itself and does not wait on the owner, unless it waits on a code owner's review). A draft with green checks waits
   on its session, not on the owner; leave it out.
4. **Test lists and routine approvals a session can give are not the owner's.** Leave out anything the project's own
   rules let a session do. A change to something the owner already approved is theirs: list it.
5. **Settings only the owner can change**, when a document or pull request names one that is still not done (a
   required check, a secret, a label to create). Check the live state first where a tool can, and drop a setting
   that the folder at settings key `decisions_dir` or the issue records as done. A command for the owner is run by
   this session first, and listed only if it was refused for lack of permission, with the refusal quoted (the
   `decision-card` skill, rule 8).

Read each issue or pull request enough to write an honest line. Do not guess from the title. Drop anything already
done: a decision that has a file in the folder at settings key `decisions_dir` is no longer open, whatever an older
note says.

## Output

```
**Waiting on you** · 7:10 AM · 2 quick, 3 to read, 1 optional

**Quick yes** (about 2 minutes each)
1. Merge #340, Mechanical checks behind the repo's rules. Required checks green. Unblocks: every later pull request
   is held to the checks.
2. Create the `needs-decision` label (Issues → Labels → New label). Unblocks: filing open questions.

**Read and decide**
3. #262, Which stabiliser comes first. · card below
…

**Optional**
6. Require the main check on the default branch (Settings → Branches → Add rule).
```

The time is read from `TZ=<time_zone> date` and written with its zone abbreviation.

- Each line is an action, verb first, with its link, **what it unblocks**, and a rough time for the owner (the
  decision, not the build).
- Three groups, most unblocking first within each: **Quick yes**, **Read and decide**, **Optional**. An empty group
  is left out.
- A step with more than one move gives every move: the click path, or the machine and the command.
- A step that takes more than about 30 seconds says how long it takes and how the owner sees it moving (what it
  prints, or which page to refresh), and when it counts as stuck, with the safe recovery.
- Never copy a secret into the list. Name where it goes.

Then **put the "Read and decide" items in the owner's decisions inbox in the same turn** (the page at settings key
`inbox_url`): one record per decision, following the `decision-card` skill ("Asking the owner: decision cards"), each
added only after a query shows the same question isn't there already. Write its text as a short `question` and a
`context` with headings, numbered steps and each command in its own fenced block, starting with `cd`. Link the page
in the list instead of asking in chat. Record each answer from the page as the `decision-card` skill's rule 6 says. A
question that blocks work now is also asked on a card while the owner is at the keyboard.

Also list the open requests other sessions marked (`${CLAUDE_PLUGIN_ROOT}/rules/asking-the-owner.md`): the decisions
inbox's open records (Decide, Review, Do and Answer), and any session whose title starts with `⏸ NEEDS YOU · `, or
`(orch) ⏸ NEEDS YOU · ` for an orchestrator (`list_sessions`). A marker with no record, or a record with no marker,
is listed and named as such. End the turn with one block per item still waiting on the owner, as the very last thing:

```
⏸ NEEDS YOU — <Decide | Review | Do | Answer>
What: <one line>
Where: decisions inbox <record id + link> · or reply here
Blocks: <what waits on it>
Since: <time read from TZ=<time_zone> date>
```

When a request needs something looked at first, the link is the first words of the question and of the `What:` line,
and the session opens the page for the owner (Artifact `open`) when it asks. A request is shown to the owner once,
when it is new or has changed: an unchanged request is not repeated, and a message to them carries only what is new.

Every number and every "done" or "passes" in the list, and on its cards, carries its label: **measured** (with the
command), **inferred** (with the file) or **guess**.

## Keeping the list true

Something new that only the owner can do goes where the next run will find it: an answered question in the folder at
settings key `decisions_dir` (a decision), an open question in its issue (a `> **Waiting on the owner.**` note at the
top, the options with the recommended one, and the project's needs-decision label), or an issue for anything else. A
session with a question with no issue files an issue for it first. Never leave it only in chat. When the owner
answers, record the decision file, then remove the issue's Waiting-on-the-owner note and the label; nothing else
lists the question.
