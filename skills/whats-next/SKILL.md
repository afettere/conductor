---
name: whats-next
description: "Derive the ordered list of what to work on next from live GitHub state (and the project's roadmap ranking, if it keeps one), with work already in flight taken out. Use when the owner asks \"what should I work on next\", \"what's next\", \"what's the queue\", or invokes /whats-next, and when a session needs to pick its next piece of work."
---

# whats-next

Answers **in what order should the open work be done?** The order is worked out at the moment of asking from live
GitHub state. **When the owner names a focus, that wins. A broken default branch or a failed deploy comes before
everything.** The list informs the pick; it does not make it.

Settings this skill reads (the project's `.claude/conductor.json`): settings key `repo` (where issues and pull
requests are read), settings key `coordination_issue` (the epic and who-runs-what comments), settings key
`claim_live_hours` (how long a claim counts as live), settings key `ranking` (the project's own ranking input),
settings key `time_zone` and settings key `time_label` (every time written).

## Run it

Read the open issues and pull requests of settings key `repo` with the GitHub tools (fields only, not whole JSON).
If settings key `ranking` has a `command`, run it from the repository root; else if it has a `file`, read that file.
Either gives one line per issue, best first, as `#<number> <reason>`: that is the ranking, and the reason is the
row's "why here". A command that fails or prints no such line means the list is unavailable (say why), never a
guess. If the project keeps a roadmap with a ranking some other way (a page), use its rows as the ranking; otherwise order by label priority, then by the coordination issue's list, then oldest first. Do not invent a
ranking the project doesn't have.

1. **First: is anything broken?** Read the latest deploy run (if the project deploys) and the latest checks run on
   the default branch. If either is red, that is the top item, above the table.
2. **Take out work in flight.** An issue is held when an open pull request closes it, a branch named for it was
   pushed in the last day (`git ls-remote --heads origin`), or a session has claimed it and is live: a
   `<!-- pr-owner session=<id> -->` comment on the issue, active within settings key `claim_live_hours` hours (the
   plugin's claim hook and helper list each such issue as taken, with the session and since when). Held rows go in their
   own section, not in the order.
3. **Take out what cannot start.** Issues that wait on a decision, a mock-up, more information or the owner's word to
   start wait on a person (see `needs-owner`); ones marked on hold are never picked up; deferred ones are decisions
   already made. Issues that wait on a prerequisite that is still open (a "blocked by" or "depends on" link to an
   open issue) go in their own section naming the open prerequisites; an open prerequisite that is itself ready may
   be the better pick. An issue whose prerequisites are all done is in the order as usual.
4. **Only issues the project's triage marks ready can be built.** Order those: the roadmap's recommended ones by
   their rank, then the rest by area or label in the order the project lists them, oldest first within one.
5. **Spec first.** Issues with no goal and examples yet go in the same order in their own section. Taking one up
   means writing its goal and examples, not building it.

## Presenting it

```
**Next up** · 7:10 AM · default branch green, deploy green

| # | Work | Area | Why here |
|---|---|---|---|
| 1 | #401 Sign-in by email link | Accounts | Recommended, rank 1: blocks the invite flow |
| 2 | #400 Invite flow | Accounts | Recommended, rank 2 |
| 3 | #161 Export to CSV | Reports | Open, oldest in its area |

**Spec first** (no examples yet; taking one up means writing them) · #152, #149, #121

**In flight** · #297 (PR #305, checks running) · #287 (PR #288, ready to merge)
**Blocked by prerequisites** · #329 (waits on #476, #212, #99)
**Waiting on the owner** · #262, #259 · run /needs-owner
**Deferred** · 2 issues
```

The time is read from `TZ=<time_zone> date` and written with settings key `time_label` when it is set, else with its zone abbreviation.

- **Every ordered row says why it is where it is.** Without the reason the order is an assertion the owner must
  take on trust. A top-ten slice is fine; a list of bare titles is not.
- The sections taken out of the order carry no rank.
- One line after the table may name the pick and why. It does not replace the table.

## What this skill never does

- It never claims work, opens a branch or edits an issue. Picking the top row up is a separate step.
- It never stores the order. A hand-kept ranking lives where the project keeps it; if the order looks wrong, say so
  and propose the change there.
- It never ranks around a row it cannot read. If a source fails, say that the list is unavailable and why.
