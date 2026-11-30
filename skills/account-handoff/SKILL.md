---
name: account-handoff
description: "Move all work to a new Claude account cleanly: inventory every epic, sub-session, pull request and scheduled task; have each orchestrator pause and post its restart prompt; disable the tasks; list the pages to remake; write the conductor's restart document. Run from the conductor session. Use for /account-handoff or \"we're moving accounts\"."
---

# account-handoff

When the owner moves to a new Claude account, the new account sees **nothing** of the old one: not its sessions, not
their chats, not its scheduled tasks, not its Claude Docs or Artifacts. It sees GitHub. This skill winds every piece
of work down at a safe point and leaves on GitHub everything a new conductor session needs to start it all again, so
the owner pastes one document and the work carries on.

It is run by the **conductor**: the session that oversees the epic orchestrators (an epic's orchestrator is the session
named by the newest `<!-- epic-orchestrator session=... -->` comment on it; `epic-tree` says how that works). Each
orchestrator does its own epic's part (step 2). Nothing is deleted: scheduled tasks are disabled, pull requests are
left or turned into drafts, sessions are left for the owner to archive.

Project facts come from the settings file `.claude/conductor.json`: settings key `owner_name`, settings key
`time_zone`, settings key `repo`, settings key `coordination_issue` (where the "who runs what" comments live),
settings key `inbox_url` (the decisions inbox) and settings key `decisions_dir`. Read the file first.

**The conductor's rules** are in `${CLAUDE_PLUGIN_ROOT}/rules/conductor.md`, four of them: it delegates and does no
work itself; times are read from the clock, never estimated; its memory is never compressed (it hands over at the
share in settings key `handover`); and it is the root of the session tree. The conductor starts the hand-off, decides
what is the conductor's to decide (which unclaimed issues are epics, what goes in its own prompt), sends the briefs
and relays to the owner. Gathering the state, writing and committing the documents and making the Claude Doc go to
the desk sub-session (settings key `desk_session`), with this skill as the brief. Every time written, in a comment, a
document or a message, is read from the clock in the time zone of settings key `time_zone` at that moment, never
estimated.

## The "needs the owner" rule

Every session in a hand-off follows `${CLAUDE_PLUGIN_ROOT}/rules/asking-the-owner.md` (the `⏸ NEEDS YOU` title
marker, the closing block, the decisions-inbox record, sub-sessions sending needs to their orchestrator). The
conductor's restart prompt copies that file's rule block unchanged, word for word, with the inbox link taken from
settings key `inbox_url`.

## Keep a state file

The hand-off is driven by one JSON file in the scratchpad, `state.json`, that the desk builds from live sources and
re-reads at every step, so a hand-off cut short resumes where it stopped. It holds:

- `"epics"`: every open epic (an open issue an orchestrator has claimed, titled "Epic: ...", or at the top of a tree
  of open sub-issues), its newest orchestrator claim and its newest restart prompt;
- `"pull_requests"`: every open pull request with its draft state, auto-merge and whether it is in the merge queue
  (read from the timeline, see "Traps");
- `"sessions"`: for each orchestrator, its open sub-sessions (`list_sessions` with `children: true`, every page,
  archived left out), each `{"id", "title", "orchestrator", "status_bucket"}`; and the conductor's own;
- `"triggers"`: every scheduled task (`list_triggers`, every page), each `{"id", "name", "cron_expression" or
  "run_once_at", "prompt", "enabled"}`, the conductor's own included. `"enabled"` is what `list_triggers` returns,
  never what a session said it did (step 3);
- `"environments"`: every environment (`list_environments`, then `get_environment` on each), each `{"name",
  "network_secrets": [{"name", "host", "header"}], "allowed_hosts"}`. Names and hosts only: a secret's value is
  never read. Network secrets belong to the account's environments and none moves, so the owner remakes each one
  first;
- `"pages"`: every claude.ai page the project's documents link to (Claude Docs, dashboards, the decisions inbox),
  each with the source file it is made from;
- `"decisions"`: the decisions inbox's open records, each `{"title", "issue", "question", "options": [{"label",
  "description", "recommended"}]}`, read with `ArtifactData` from the inbox (settings key `inbox_url`);
- `"not_epics"`: `{"<number>": "<why>"}` for issues that look like epics and were checked;
- `"conductor"`: the conductor's restart document (step 5).

Steps below say what each part is for. After each step, re-read live state and mark every item done, to do or left
as it is, so nothing is trusted from memory.

## Dry run

On "dry run" (or `/account-handoff --dry-run`), do steps 1 and 5 only: build `state.json`, draft the documents, and
show the plan. Post no comment, change no pull request, disable no task, message no session. Say at the end that
nothing was changed.

## Step 1: inventory, from live state

1. Build `state.json` from GitHub and the session tools as above.
2. **Compare the epics against the claims, not against old prompts** (an old session that covered five epics was
   once restarted from a prompt naming one, and an open epic was left with no owner). List each orchestrator with
   every epic it owns, and each open epic with no claim. Read each unclaimed one: a real epic gets its restart
   prompt from the conductor; a tracking issue or an old plan that only looks like one goes into `"not_epics"`, and
   the document lists it as ruled out, so the new conductor sees it was checked.
3. Note what costs money while nobody watches: a rented machine, a paid service or a workflow still running.

## Step 2: each orchestrator winds its epic down

Send each orchestrator one `send_message` (each epic once, even when one session owns several):

> From the conductor: the owner is moving to a new Claude account (<date>). Wind down epic #N now, and every other
> epic you orchestrate:
> 1. Archive your finished sub-sessions first (`close-out`, "ready to archive"). Tell each of your other sub-sessions to stop at a safe point: push every branch, even unfinished; leave queued pull
>    requests and those ready with auto-merge exactly as they are; turn an unfinished ready one into a draft; disable
>    (never delete) its scheduled tasks; post a pause note on its issue; start nothing new; reply when done.
> 2. A pause note's first line is exactly `**Paused <date> (account change).**`, then **Branch:**, **PR:**,
>    **What's left:** (numbered, with the conflicts to expect) and **How to resume:** (commands starting with
>    `git fetch`). An issue with no branch says so and points to the restart prompt.
> 3. Post your restart prompt on the epic as one comment whose first line is exactly `<!-- restart-prompt -->`: a
>    bold "Paused <date> (account change)" lead saying every state is a snapshot to check live; then `### Restart
>    prompt`, written for a new session that has never seen this account: who it is and what it carries, what is
>    done, each sub-issue with its state and pause note, the pull requests left in the queue, the standing rules
>    passed on word for word with their source, the owner's answers not yet written down, the scheduled tasks you
>    disabled (name, schedule, prompt), and "What to check first". Post it only once your sub-sessions have replied,
>    so it carries their figures and not a guess; a correction goes in the same comment, edited.
>    Your restart prompt carries no claude.ai page link and no session id: both are dead on the new account. Write a
>    page as `page to remake: <name>, made from <source>` and a session as a pointer to the newest "who runs what"
>    comment on the coordination issue.
>    Your restart prompt also tells your successor its session title: it starts with `(orch) ` followed by a quick
>    English name for the epic, and while it waits on the owner the marker goes after it, `(orch) ⏸ NEEDS YOU · <name>`.
>    A successor that isn't an orchestrator keeps `⏸ NEEDS YOU · ` at the start. Your successor is started by the
>    conductor, never by you: an orchestrator creates no session for its own successor.
> 4. Disable your own scheduled tasks, then reply to me with the restart prompt's link, and stop.

Then re-read until every epic shows a restart prompt dated that day, a pause note for each issue in flight, and its
tasks disabled. While the orchestrators wind down, send the owner a short status update about every 10 minutes: how
many epics are paused (for example `3/5 epics paused`), which are still going, and what comes next. Chase an
orchestrator that hasn't answered once; if it still hasn't, write its epic's pause notes and restart prompt yourself
from GitHub, and say so in the cross-epic facts.

The desk checks every restart prompt before the documents are written: none holds a claude.ai page link or a
session id (write the text to use instead), and every epic has one dated that day.

## Step 3: scheduled tasks

Every task in `"triggers"` that is still enabled: record its name, schedule and full prompt (they go into the
document), then `update_trigger` with `enabled: false`. Never `delete_trigger`: a deleted task loses its history, and
the old account may yet be needed. Disable the conductor's own last, after step 5.

Then read every task again with `list_triggers`, write each one's `"enabled"` as it reads now, and write the clock's
time as `"triggers_read_at"`. A task an orchestrator reported disabled may not be: flag each one a restart prompt
calls disabled that still reads enabled; the document lists each still-enabled task as a Do item for the owner.

A task the project's code calls (a scheduled-task id written in a file, however its fire address is built) that is
not in the live list belongs to some other account, or to nobody: find it before the move. If the code that calls it
is no longer used, record it in `state.json` as `"code_tasks_retired": {"<trigger id>": "<why>"}`; likewise a host a
document tells the owner to save a network secret for that no environment needs any more goes in
`"hosts_not_needed": {"<host>": "<why>"}`. Both are listed in the plan with the reason. Never edit another epic's
file to quiet a check: tell the epic that owns it.

## Step 4: owner-facing pages

**The decisions inbox comes first** (and any other page the owner reads daily): on the new account the desk remakes
it before any other page, from the source the project keeps for it (the decisions-inbox template in
`${CLAUDE_PLUGIN_ROOT}/templates/`, seeded with the open records), pins it to the owner's claude.ai sidebar (Artifact
`pin`, or `pin: true` on the publish), and confirms it shows in the owner's pinned list by asking them to reload
claude.ai and look, since no tool shows it: a pin call can report success on a page that is not pinned. Pin again any
page the owner doesn't see, and put the new links in every file that names the old ones and in the conductor's
restart prompt (and update settings key `inbox_url`).

**Then every other Claude doc and page the project's documents link to**, from the `"pages"` list: publish each from
the source file it is made from, then put the new link in every file that names the old one. A page nobody needs is
retired (say so in the document), not remade; which ones is the owner's call.

The pages list is taken from the documents, never from memory. None of the old pages opens from the new account, and
remaking some needs the owner's OK: put that in the open decisions. The decisions inbox's open records go out as a
file `<date>-open-decisions.md` with their options and recommendations, so the new inbox can be seeded from them;
every page link in it is written as `page to remake: <name>, made from <source>` and every session id as a pointer to
the coordination issue.

## Step 5: the conductor's restart document

Write into `state.json` under `"conductor"`, for a session that has never seen this account (no "we", no "as
discussed", no old session links):

- `"live_state"`: what is running, paused and queued, as of a time read from the clock (the written document is
  stamped with the clock's time too);
- `"standing_rules"`: the conductor's other rules in force, word for word with their source. The four conductor
  rules are copied in word for word from `${CLAUDE_PLUGIN_ROOT}/rules/conductor.md`; stop if that file is missing;
- `"open_decisions"`: the owner's questions still open, each with its options and recommendation;
- `"cross_epic_facts"`: what crosses epics (an epic restarted by the conductor, a pull request one epic waits on).

The document opens with the owner's Do items: each environment with its network secrets and hosts, each scheduled
task the code calls (recreate it, set its API token, update the variable in its file and the token secret, redeploy
the app), and each task still enabled on the old account. Then the page list (step 4), the restart prompts, and the
open decisions.

The desk writes both files into the project's handoff folder (named `<date>-account-handoff.md` and
`<date>-open-decisions.md`), reads what it wrote, commits both on a branch, opens a pull request and takes it through
the usual way (`${CLAUDE_PLUGIN_ROOT}/rules/merging.md`); and makes a Claude Doc of the handoff document for the
conductor to give the owner: it must be made from this account, so it is made now, and the conductor says that its
link dies with the account, while the file on the default branch doesn't.

## Traps

- **Is a pull request still queued? Never read REST `auto_merge`:** it reads null once a pull request is in the
  merge queue. Restarted sessions read that as "auto-merge was switched off" and began re-enabling it on queued pull
  requests, which can pull a pull request out of the queue. Read the timeline's last `added_to_merge_queue` or
  `removed_from_merge_queue` event, or GraphQL `isInMergeQueue`. Never switch auto-merge off and on for a queued
  pull request.
- **A restart prompt posted before the sub-sessions reported carried a guessed figure** and needed an addendum. Post
  it last.
- **Pages to remake went beyond the hand-off list:** a dashboard was an old-account page too. Take the list from the
  documents, not from memory.
- **A rented machine or a long workflow:** a failed job can skip its own "stop the machine" step and the machine
  keeps costing money. Check it is stopped, and dispatch a stop if not.
- **Dead links and ids in the restart prompts:** inbox records and restart prompts that carry old-account page links
  404 on the new account, and session ids name nothing there. Refuse them.
- **Secrets the owner had to find out:** which environments, which keys, which hosts. They are the document's first
  section, from `"environments"`.
- **Tasks reported disabled that weren't:** each task's state is read live, never taken from a report.
- **Old sessions:** archive them only after every new orchestrator has claimed its epic and found its work on GitHub.
  Archiving keeps transcripts but releases containers. Archiving is the owner's call.

## A pause that holds the merge queue

When the owner wants nothing to merge while the work is paused (an overnight pause, not only an account move), the
pause notes are not enough. Turning auto-merge off and making pull requests drafts may **not** take them out of the
queue. Pause the queue itself with whatever the project provides for holding the merge queue: a repository variable
a workflow checks, a `hold` label or a hold file. If the project has none, say so to the owner as a need, and do not
invent one.

1. **Who:** setting a repository variable needs admin on the repository, so the owner sets it, or a session does on
   the owner's typed words with a token that has admin (a session's own token usually doesn't).
2. **Say why in the value:** it is what every dropped pull request shows: say why and who lifts it.
3. **What it does:** depends on the project's mechanism; check by watching one queued pull request.
4. **Lift it:** remove the variable or label, then re-queue the pull requests it dropped (each one's session turns
   auto-merge back on).

## The close

```
**Account hand-off** · <time from the clock>, <date>
Epics paused: <n>, each with a restart prompt (<n> written by the conductor). Pause notes: <n>.
Pull requests: <n> left queued (may merge before the restart), <n> turned into drafts.
Scheduled tasks disabled: <n> (none deleted). Pages to remake: <n>. Open decisions exported: <n>.
Handoff: <file> (PR #<number>); Claude Doc: <link>.

⏸ NEEDS YOU — Do
What: paste the handoff document into a new conductor session in the new account
Where: decisions inbox <record id + link> · or reply here
Blocks: every epic's restart
Since: <time from the clock>
```

## Further reading

- `${CLAUDE_PLUGIN_ROOT}/skills/session-handoff/SKILL.md`: one session's close; its handoff item on what does not
  move.
- `${CLAUDE_PLUGIN_ROOT}/skills/epic-tree/SKILL.md`: orchestrators, claims and sub-sessions.
- `${CLAUDE_PLUGIN_ROOT}/rules/conductor.md`, `handover.md` and `asking-the-owner.md`: the rules copied into the
  conductor's restart document.
