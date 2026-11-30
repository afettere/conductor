---
name: session-status
description: "Print a status dashboard for this session: the issue or pull request it's on, the plan with the current step marked, what it needs from the owner (asked in the owner's decisions inbox), background work and anything it filed. Use for \"where are we\", \"what's the status\", or /session-status."
---

# session-status

Answers **"where is this session right now, and what does it need from me?"** in one dashboard that can be read at
a glance. A one-line `#<number> - <title>` names the work; this prints the whole picture.

Lead with the work in flight, read every fact from live state, and show only the sections that carry information.
Never invent a plan step, a blocker or a check result.

## Output format

```
**#401 - Sign-in by email link**
Session status · updated 7:10 AM

**PR** · #420 (draft): Sign-in by email link · checks 🟢 · mergeable

**Plan**
✅ Write the issue's example tests
✅ Send the link by email
🔄 Verify the link and start the session  ◀ current
⬜ Update the docs and the help text
⬜ Checks, then mark the pull request ready

**Needs you**
- 🔴 Blocking: does an expired link ask for a new email or show an error page? · on a card
- 🟡 Optional: require the main check on the default branch (Settings → Branches). · action, no decision

**Background work** · 1 test run, 1 pull request watched
Next check about 7:40 AM.

**Filed this session**
- #421: Links expire before the email arrives · open

**Notes**
- The default branch moved twice during this work; merged in both times.
```

Rules for the shape:

- **The first line is the work in flight**, as `#<number> - <title>`. Nothing claimed yet: `No issue claimed yet`.
- **Times are in the time zone of settings key `time_zone` and say so** (read from `TZ=<zone> date`), never UTC .
- **Say each thing once.** The issue is on the top line, so it is not repeated in the plan or the notes.
- **Leave out an empty section.** No pull request: the line reads `none yet`. Nothing needed: no **Needs you**.
  Leaving out **Filed this session** says "filed nothing", so leave it out only when that is known.
- **The PR line carries what decides "done" here:** the required checks and whether it merges cleanly.
  Add the red job's name when a check is red.
- Link issue and pull request numbers where the surface renders links.

| Icon | Means |
|---|---|
| ✅ | done |
| 🔄 | in progress: the one current step, also tagged `◀ current` (none once all the work is done) |
| ⬜ | not started |
| ⏸️ | waiting on the owner (only the owner's decisions, approvals or steps) |
| ❌ | failed or needs rework |

While work is under way there is exactly one `🔄 … ◀ current` line. If work is blocked on the owner, the current step is
`⏸️` and **Needs you** says what unblocks it.

When all of the session's work is done (its pull requests merged or closed, its reports sent, nothing running), every step
is `✅`, no line is marked `◀ current`, and a line under the plan says `All done: nothing in progress.`.
A finished step is never shown as `🔄`.

A blocker the session can fix is never `⏸️`: a red check, a merge conflict or another pull request the work
waits on is the current step, `🔄`, and the session is fixing it. The dashboard reports; it is never the reason to stop.

## Needs you: the cards open in the same turn

Each **Needs you** bullet is one action, marked 🔴 Blocking (the work stops without it) or 🟡 Optional, and says
what it unblocks. Each also says where it stands: `· on a card`, `· action, no decision` or `· not in this round`.

**If any item is a choice, put it in the owner's decisions inbox in the same turn** (the `decision-card` skill,
"Asking the owner: decision cards": 3 to 5 real options that fit the earlier decisions, the recommended one first, advantages and
disadvantages for each, any option that breaks an earlier decision saying so, and a question that stands on its own;
the page is at settings key `inbox_url`; add a record without a duplicate). Print the dashboard with
the page's link; a blocking choice is also asked on a card. A decision left as a bullet gets missed.

- A step only the owner can do, whose path is already settled (a setting to click, a secret to add), is not a
  choice. It stays a bullet marked `· action, no decision`, with its exact click path or command.
- Every option must be viable. A "choice" with one live option is a recommendation: carry it out and drop the bullet.
- The card tool takes 4 questions. Ask blocking ones first; mark the rest `· not in this round`.
- Never ask again what was answered. Carry the answer into the dashboard, and record it (the `decision-card`
  skill, rule 6).
- Nothing needed: no section and no cards. Never make up a question.

**Mark every request where the owner will see it** (`${CLAUDE_PLUGIN_ROOT}/rules/asking-the-owner.md`). While anything waits on the owner, this session's title starts with `⏸ NEEDS YOU · ` (an orchestrator's starts with `(orch) ` and the marker follows it) (`set_session_title` on its
own id from `get_session`), each request has a decisions-inbox record of its kind, and the turn's last message ends
with one block per request, as the very last thing:

```
⏸ NEEDS YOU — <Decide | Review | Do | Answer>
What: <one line>
Where: decisions inbox <record id + link> · or reply here
Blocks: <what waits on it>
Since: <time read from TZ=<time_zone> date>
```

When a request needs something looked at first, the link is the first words of the question and of the `What:` line, and the session opens the page for the owner (Artifact `open`) when it asks.
A request is shown to the owner once, when it is new or has changed: an unchanged request is not repeated, and a message to the owner carries only what is new.

Decide is a card, Review gives the link, Do gives steps safe to run now (commands start with `cd`), Answer asks a fact
only the owner knows. A sub-session sends its needs to its orchestrator instead and sets no marker. When the owner answers, remove
the marker and mark the record done.

## Where each section comes from

Every line is a claim about the world. Re-derive it every run.

1. **Issue and PR.** Resolve the issue or pull request this session works on from its branch and claims, then read the issue and the pull request live. Read the check
   runs and mergeability **last**, right before printing: "green" and "no conflicts" go stale fastest.
2. **Plan.** The session's real steps in order, with honest status. Mirror the task list if there is one. A
   one-step task is one line.
3. **Needs you.** Real decisions and approvals: an open question (in its issue, under its needs-decision label), an approval, a merge. An item that came from another session may be stale: read the pull
   request or issue it is about before listing it. **An item derived from the state of the repository** (for example
   an empty review field in a file the project keeps) is checked against the decisions inbox first (through the
   desk): when a recorded record covers the same thing, drop the item or mark it done instead of asking again.
4. **Background work.** Only when something is running: background commands or agents, a watched pull request, a
   scheduled check-in, a refresh job. Give the count and the next check time.
5. **Filed this session.** Issues and pull requests this session opened, with their current title and state. After
   a long session, rebuild the list from the branches it pushed and say "the ones I can account for", not a count.
6. **Notes.** What matters and fits nowhere else, one line each. A red `main` or a failed deploy goes first.

Every claim that something passes, works or is done carries its label: **measured** (with the command), **inferred**
(with the file) or **guess**.

## Scope

It reports and asks. It writes nothing to GitHub and starts no work. Three exceptions, all part of reporting:
setting its own next check when background work is running, adding its decisions to the owner's decisions inbox (with
a card for a blocking one), and marking its own title while a request waits (above). Acting on an answer is
the session's normal work, after the dashboard.
