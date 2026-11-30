---
name: epic-tree
description: "Draw an epic as a tree of its GitHub issues by stage, with state and dependencies; roll in strays; put the owner's open decisions in the decisions inbox; start ready issues as sub-sessions. Runs only in the epic's orchestrating session. Use for \"the tree\", \"progress on the epic\", or /epic-tree."
---

# epic-tree

Answers **how far along is this epic, what does each piece wait on, and what has been left out of it?** in one tree
drawn from live GitHub state. It is run by **one session per epic, its orchestrator**, so the owner never sees two
versions of the same plan from an orchestrator and a session it started.

Project facts come from the settings file `.claude/conductor.json`: settings key `repo` (the repository),
settings key `owner_name`, settings key `time_zone`, settings key `inbox_url`, settings key `decisions_dir` and
settings key `coordination_issue`. Read the file first.

## Run it

```bash
python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/epic-tree/tree.py <epic number>
```

The script reads the repository from settings key `repo` (`--repo owner/name` overrides it). With no epic number
given by the owner, ask the orchestrator's brief for it; never guess. The script prints five things:

1. **`ORCHESTRATOR:`** who orchestrates the epic: the newest `<!-- epic-orchestrator session=... -->` comment on the
   epic issue, compared with this session's own id, or **paused** when a newer resume note
   (`<!-- epic-paused issues=N -->`, step 8) says its orchestrator stopped. A cloud session's id comes from its
   URL, a session on a person's own computer from `CLAUDE_CODE_SESSION_ID` (`session_local_<id without hyphens>`).
2. **The tree.** It walks the epic's sub-issues to any depth. Each issue is marked from its state, its `phase:` label
   and any open pull request that will close it. Each issue lists what it waits on:
   - "Needs #n" in its text;
   - GitHub's "blocked by" links;
   - the project's implied-dependencies file, `.claude/epic-tree-implied.json` (`--implied FILE` overrides it),
     marked "(implied)". It is optional: `{"<issue>": [<issue it waits on>], "_leave_out": {"<epic>": [<strays
     already sorted>]}}`.

   A tracking issue whose title names a stage is drawn as **Stage N** with its count done. The epic's own line lists
   what the epic itself is blocked by: work it needs that already sits under another parent, since GitHub allows one
   parent per issue.
3. **`READY TO START`:** `🟢` issues with no pull request open and nothing open that they, or the stage above
   them, wait on.
4. **`WAITING ON THE OWNER`:** the `❓` issues.
5. **`MAY BELONG IN`:** open issues that are not in the tree but look as if they belong. Either they name the epic or
   one of its tracking issues in their text, or their title starts the way the epic's issues do. Each is listed with
   its reason.

## Step 1: is this the orchestrator? Settle it before showing anything

Read the `ORCHESTRATOR:` line, then:

- **"this session"**: go on to step 2.
- **"another session"**: look that session up (`get_session` with its id).
  - **It is still active, and handed the epic to this session** (this session's prompt says "Read the newest
    `<!-- epic-restart`", and that comment's `from=` is the active session's id): the successor takes over without a
    card, because the conductor started it from that restart prompt to do exactly this ("Restarting at half
    context"). Post the claim (below) and go on to step 2.
  - **It is still active (not archived), and nothing handed the epic over:** don't draw the tree or act on the epic
    here. Say in one line that session X orchestrates #N, with its link, and that the tree lives there. This includes
    a session that the orchestrator started for one issue: sub-sessions never run this skill. Stop.
  - **It is archived or can't be found:** if the owner's own prompt for this session (or the conductor's brief
    carrying it) names this session the orchestrator of the epic, that is the owner's answer: post the claim without a
    card. A session from an account the owner no longer uses counts as can't be found. Otherwise ask the owner on a
    decision card whether this session takes over. Options:
    - take over here (Recommended when the owner is talking to this session about the epic);
    - leave the epic with no orchestrator for now;
    - name another session.
- **"paused"**: the epic's orchestrator handed off and stopped (step 8). The session the epic's scheduled task
  started takes it over without a card: that task was set up by the epic's own orchestrator to do exactly this.
  Read the resume note it links, post a new claim (below), and go on to step 2. Any other session asks the owner as
  for "none claimed".
- **"none claimed"**: this session may be the orchestrator, but nobody has said so. Confirm before claiming. If the
  owner asked for the tree in this session and this session started or manages the epic's work, ask on a card
  "Make this session the orchestrator for #N?" Options:
  - yes, here (Recommended);
  - no, just show it this once;
  - another session.

  Never claim without the owner's yes.
- **On a yes**, post the claim as a comment on the epic issue. Its first line is exactly
  `<!-- epic-orchestrator session=<this session's id> -->`, followed by a plain sentence: "This session orchestrates
  this epic: <session link>. Other sessions working on its issues report here and don't run the epic tree." A newer
  claim replaces an older one, so a hand-over is one new comment. Then set this session's title (`set_session_title`
  on its own id) to `(orch) ` followed by a quick English name for the epic, for example `(orch) Checkout and
  billing`; a session that takes an epic over does the same.
  Then add this session's id to `orchestrator_sessions` in `.claude/conductor.json` (and remove the
  predecessor's on a hand-over), so the stop-check hook allows its `⏸ NEEDS YOU` blocks; commit that with the next push.
- **A session on the owner's own computer** (desktop or CLI) has an id too: the script reads it from
  `CLAUDE_CODE_SESSION_ID` and prints it as `session_local_<id without hyphens>`. It claims like a cloud session (same
  cards, same rules above), with that printed id in the claim line. The script recognises the claim afterwards.
- **"unknown (no session id in the environment)"**: the script found no id. Show the tree read-only if asked, say
  which session orchestrates, and don't claim: a claim needs an id the script will recognise.

## Step 2: show the tree

Present the tree and its count line exactly as printed, in a code block so the lines stay aligned. Don't retype
it, reorder it or draw it from memory. Under it, add at most four lines, each read from the output:

1. **Where it stands:** which stage is under way, and which are complete.
2. **Waiting on the owner:** the `❓` issues and what they block. If one blocks the next stage, ask it on a decision
   card in the same turn (`${CLAUDE_PLUGIN_ROOT}/rules/asking-the-owner.md`).
3. **Ready to build:** the `🟢` issues that nothing open blocks.
4. **Gaps:** work the epic needs that no issue covers. If you notice one, say so; file it only on the owner's word.

## Step 2b: the epic's bugs, worst first, in batches

Every run, list the epic's open bugs, if the project labels bugs:

```bash
gh api -X GET search/issues -f q='repo:<settings key repo> is:issue is:open label:bug' -f per_page=100 --jq .items
```

Order them by severity (a severity label if the project has one) and then by the part of the code each touches, and
take them in this order:

- **Blocker:** drop other work. Start its fix at once as a sub-session of its own (step 5's brief); it ships alone,
  never in a batch.
- **High:** the next ready slot, within a day. It rides with the next batch in its part of the code if that batch
  starts today; otherwise it goes alone.
- **Normal and low:** alongside feature work. Start one batch at a time as a sub-session: one branch, one pull
  request, one CI run, a test for each bug, and "Closes #a, #b, #c" in the description. Keep it near 400 changed
  lines, at most 6 bugs. A bug that turns out to need an owner decision or a big change is split out of the batch,
  not held in it. Bugs on hold are never scheduled.

A blocker or high bug with no activity for longer than its target is overdue: start it now, before any other
sub-session. Merge two small batches, or move a bug to another batch, when you can see they touch the same files.

## Step 3: roll in what belongs

For each issue under `MAY BELONG IN`, read it and decide:

- **Clearly part of it:** its text says it is part of the epic or of one of its stages, or it is a step whose
  stage is plain from its text. Add it as a sub-issue of that stage, or of the epic itself (`sub_issue_write`).
  This can be undone by moving it back, so it is the orchestrator's call. Say in one line what you moved.
- **Belongs elsewhere:** it is part of another epic or tracking issue. Leave it, and say once where it belongs. An
  issue that names this epic but is really another epic's scope goes under that epic; move it if it isn't already.
- **Unclear:** put the unclear ones to the owner together on one decision card. Each gets its stage, "leave out" or
  "a new stage", with the recommended choice first.

Add every issue you leave out, whether you sorted it yourself or the owner did, to `_leave_out` in the implied file
under the epic's number, so later runs don't list it again. Then redraw the tree if anything moved.

## Step 4: ask the owner's decisions, at once

After the tree and the roll-ins, put the decisions for the issues under `WAITING ON THE OWNER` to the owner, in the
same turn, without waiting to be asked. They go into the **decisions inbox** (settings key `inbox_url`), the private
page where the owner answers every open question at their own pace. A record follows the card rules
(`${CLAUDE_PLUGIN_ROOT}/skills/decision-card/SKILL.md`), so everything below about a card holds for it.

- **Sort first.** Ask only what is truly the owner's: product direction, money, privacy, anything outside the
  repository, or what an owner rule reserves. A choice a later pull request can undo, even one a prompt lists as the
  owner's, is decided, recorded as provisional on its issue and reported (`principle-never-block-on-the-human`).
- **Before asking, start the ready work.** Start every ready sub-session (step 5) and send every reply first.
  Never ask in plain text inside a report.
- **For each issue,** read it and its comments to find the open question. Make one record per decision, following
  the `decision-card` skill: the question standing on its own (name the issue and its stage), 3 to 5 real
  options, the recommended one first, and advantages and disadvantages for each.
- **No duplicates.** Before adding a record, query the inbox's `questions` collection for the same issue
  (`ArtifactData` `query`, `where: [["issue", "==", N]]`) and read the open records of the same area. If the same
  question is there, in any status, add nothing and use what is there. The same goes for a question a sub-session
  sends up: check, then add it once, with the sub-session's id as `askedBy`.
- **Urgent only:** when a stage cannot move until the answer comes, set `urgent: true`, send the owner a push
  notification that names the question and links the page, and, if they are at the keyboard, ask it on a card as
  well. The card's answer is recorded the same way as the page's.
- **Skip** an issue whose question was already answered: its answer recorded in a comment or a decision file and only
  its label left behind. Fix the issue's text instead, never the label: triage works the `phase:` label out from the
  text and puts a hand-set label back.
- **Read the answers** at every check-in: `query` the inbox on `status == "answered"` and `epic == <this epic>`. The
  conductor records each answer as a decision on its issue (`D<issue>`, in settings key `decisions_dir`) and marks
  the record recorded; if this session gets there first, it does the same: a comment on the issue with the
  decision's name, the same text changes, so triage moves it to `ready` if it can now be built, otherwise to what it
  waits on, and an `update` of the record to `status: "recorded"` with `recordedAs`, `recordedIn` and `recordedAt`.
  Then start one sub-session (step 5's brief) to write the decision files and update the documents they touch, in
  one pull request.

## Step 5: start the ready work as sub-sessions

For each issue under `READY TO START`, start a cloud session as a sub-session of this one (`create_session`, with
`source_url` the repository), unless one is already working on it. Check first: a session whose title names the
issue (`list_sessions`), a branch named for it (`git ls-remote --heads origin`), the issue's own comments, and the
plugin's claim hook (`${CLAUDE_PLUGIN_ROOT}/hooks/pr_owner.py`), which says `taken` when a session claimed the issue
(its `<!-- pr-owner session=<id> -->` comment) and was active on it within settings key `claim_live_hours`. Started
work is never duplicated: if the owner or another session has it, leave it. A free issue's sub-session claims it
first thing.

**Pick its model from the work:** pass `model` on every `create_session`, never leave it to the default, and tag the
session `model:sonnet` or `model:opus`.

- **`sonnet`** for routine work: merging the default branch and plain conflicts, recording the owner's decisions,
  labels and triage, watching a pull request through CI, documents only, a bug batch's mechanical fixes.
- **`opus`** for design, architecture, security, review (`interrogate`, `blast-radius`), hard debugging, and writing
  rules or skills.
- **Raise it once:** a Sonnet sub-session that reports a fix failing the same check twice gets its piece handed to a
  new Opus sub-session, with the premise it wrote down.

Give each one a brief that stands on its own, and keep it short. The standing rules every sub-session keeps go once
in `create_session`'s `append_system_prompt`, never in the brief: pass the block between the `---` lines of
`${CLAUDE_PLUGIN_ROOT}/rules/sub-session.md` word for word, with the epic's number, this session's id and the model
filled in. It is part of the system prompt, which is cached, so the sub-session doesn't pay for it again on every
turn. It holds: the task's reporting (to this session, by `send_message`, only at milestones, at most five lines);
never asking the owner, and sending the owner's decisions up with 3 to 5 options; deciding reversible choices as
provisional; the project's checks before every push and never weakening a check; a draft pull request (or a ready one when `merge` has `draft_prs` false), then ready
with auto-merge once the checks pass locally, never switching auto-merge off and on, and watching with
`subscribe_pr_activity`; owner steps only once they are safe to run; the owner's time zone; Claude Docs or Artifacts
for anything the owner reads; the model it runs on; and keeping its context lean with helper agents. Don't repeat
what the project's `CLAUDE.md` already says: it loads by itself.

The brief then says only:

- **Its task:** the issue to build ("Work on issue #N"), its stage and the epic, and to read the issue first. The
  issue's examples become tests, with the test list posted on the issue.
- **What it may not touch:** work another session has, which it leaves alone.
- **Anything that differs for it** from the standing rules, quoted with its source.

Tag each session with the epic, its stage and its model. Say in one line which sessions were started, then watch
them: answer what they send, apply what they need that only this session can do, and redraw the tree as their pull
requests merge. Step 6 closes each one out once its work is done.

- **Check in with a scheduled task** (`send_later`, or `create_trigger` bound to this session), never a session-only
  cron job: those vanish without notice when the container restarts. How often is set in "Keeping this session's own
  context flat" below.
- **Pass on a rule word for word.** A rule from the conductor or another orchestrator goes to a sub-session quoted,
  with its source named; add only what differs for that sub-session. Reworded, it becomes a different rule.
- **End every report to the owner that asks something with one block per request,** as the very last thing, and mark
  this session's title `(orch) ⏸ NEEDS YOU · <name>` while it waits (the marker after the `(orch) ` prefix), with a
  decisions-inbox record for each (`${CLAUDE_PLUGIN_ROOT}/rules/asking-the-owner.md`). A sub-session's need is filed
  here, under this session. A report that asks nothing has no block.

  ```
  ⏸ NEEDS YOU — <Decide | Review | Do | Answer>
  What: <one line>
  Where: decisions inbox <record id + link> · or reply here
  Blocks: <what waits on it>
  Since: <time read from the clock in the settings key `time_zone`>
  ```

  When a request needs something looked at first, the link is the first words of the question and of the `What:`
  line, and the session opens the page for the owner (Artifact `open`) when it asks. A request is shown to the owner
  once, when it is new or has changed: an unchanged request is not repeated, and a message to them carries only what
  is new.

## Step 6: review the open sub-sessions, and hand off the finished ones

Every run, after starting the ready work, review every session this one has open. Do it even when the tree hasn't
changed.

1. **List them:** `list_sessions` with `children: true`, every page, leaving out the archived ones. Also include any
   session the owner handed to this one.
2. **Read each one's state from live sources**, not from its last message:
   - `get_session`: its `status_bucket` and post-turn summary;
   - `list_events` with kinds `["result"]` and a small `limit`: how its last turn ended. Reading more of a
     sub-session's events goes to a helper agent, never into this session's own context;
   - its pull requests and branches on GitHub.
3. **Decide whether it is ready for `session-handoff`.** It is ready when all of these hold:
   - every pull request it opened has merged or been closed;
   - its issues are closed, or it has said that what is left belongs to another session;
   - nothing it started is still running: no background work, no helpers, no scheduled check-in;
   - it isn't waiting on an answer from this session or from the owner.

   A session that is still building, waiting on CI, or waiting on a card isn't ready. Note what it waits on and
   leave it.
4. **For each ready session,** send it one `send_message`: "From the orchestrator of #N: your work is done. Run the
   `close-out` skill now, which runs `session-handoff`, push or file anything it finds, and reply with its result."
   Read the reply.
   - Anything its audit finds that this session must act on (an unpushed branch it can't push, a finding to file,
     a follow-up) is this session's next job.
   - A session that replies that the handoff is clean has run `close-out` and says `ready to archive`: read
     `get_session` for it, and when `unpushed_work` is false and it isn't working, call `archive_session`.
     Archiving a finished sub-session needs no word from the owner.
5. **Say it in at most two lines under the tree:** which sessions were handed off, and which are still working and
   on what. Name each session by its title.

## Step 7: keep the decision log, and publish it at every check-in

The orchestrator keeps one decision log for its run: a table with the columns `ts` (the time, in the time zone of
settings key `time_zone`, read from the clock), `phase`, `decision`, `why`, `evidence` and `result`, one row for each
choice it makes on its own (a session's choice, a provisional decision, what it started or held back, and why). Add
the row when the choice is made, and fill in `result` when the outcome is known. At every check-in (each run of this
skill and each scheduled check-in) that added or changed a row, republish the whole log as a private page with the
Artifact tool, to the same link each time (a check-in that changed no row republishes nothing), and give the owner
the link in the first such reply. The owner can then read back through what was decided while nobody was watching.

## Step 8: pause when nothing is in flight

An orchestrator that stays awake with nothing to do still costs tokens every time something wakes it (tens of
thousands per wake-up). So at the end of every run, check whether the epic has anything in flight:

- no pull request open for any issue in the tree (no `🔄` in the tree);
- no sub-session of this one still working (step 6's list: every one handed off or waiting on nothing);
- no decision card of this session's waiting for the owner's answer. A question already recorded on its issue (a
  `❓` with its card asked) doesn't count: the wake check below sees the answer when it arrives.

When all three hold, pause:

1. **Run `session-handoff`** and fix what it finds.
2. **Set up the wake-up:** a scheduled task with `create_trigger`, `create_new_session_on_fire: true`, a daily
   `cron_expression`, `initiation: "own_followup"`, named "Wake #N if it changed". Its prompt:
   "Run `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/epic-tree/tree.py N --wake-check` in the repository. If it prints
   `WAKE: no`, stop at once: say nothing and change nothing. If it prints `WAKE: yes`, you orchestrate epic #N: read
   its newest resume note (`<!-- epic-paused`), then run the epic-tree skill for #N; when its step 1 says paused,
   take the epic over." The task runs on the model the work needs.
3. **Post the resume note** on the epic as a comment. Its first line is exactly
   `<!-- epic-paused issues=<the count on the tree's summary line, "39 issues: …"> -->`, then, in plain words and
   dated in the owner's time zone: where the epic stands, what is left and what each piece waits on, what will wake
   it (an owner's answer, a new issue in the epic, a pull request merged that it waits on, or the conductor's daily
   check-in), the scheduled task's id, and the decision log's link (step 7).
4. **Stop:** delete this session's own check-ins (`send_later`, triggers bound to it), unsubscribe from any pull
   request, tell whoever started this session in one line, and end the turn. Archiving it stays the owner's call.

The conductor's daily check-in also wakes a paused epic when it sees a reason to (it can fire the epic's scheduled
task at once with `fire_trigger`). When a fresh orchestrator takes over, it deletes the wake-up task once its own
claim is posted, and makes a new one the next time it pauses.

## Restarting at half context

A long-lived orchestrator gets slower and dearer with every turn: each wake-up adds context that the event log can't
account for. So once this session's context passes the share in settings key `handover` (`restart_prompt_at`,
default one half of its window), it hands the epic to a fresh session (`${CLAUDE_PLUGIN_ROOT}/rules/handover.md`):

1. **Read the share** at every check-in: `get_session` with no id, `external_metadata.context_usage.used_tokens` over
   `max_tokens`. Under the line, carry on.
2. **Over the line:** finish the turn's work in hand (reply to what is waiting, start nothing new), archive the
   finished sub-sessions (step 6, `close-out`), run `session-handoff`, and post the restart prompt on the epic as a
   comment whose first line is exactly `<!-- epic-restart from=<this session's id> -->`: the handoff, written for a
   session that has never seen this one, with the decision log's link (step 7) and the sub-sessions still open, each
   with its id and what it waits on.
3. **Ask the conductor to start the successor.** The conductor is the root of the session tree, and every new or
   successor orchestrator is created by the conductor, never by an orchestrator. Send the conductor one
   `send_message` with the restart comment's link. The conductor starts the successor (`create_session` on `opus`,
   with the `append_system_prompt` this session was started with, if any, and the prompt "You orchestrate epic #N.
   Read the newest `<!-- epic-restart` comment on #N, post your claim, then run the epic-tree skill for #N."). Its
   claim replaces this one (step 1).
4. **Wait for the claim, then hand over.** Read the epic's comments again (`issue_read`, comments) at the end of this
   turn and again at the next check-in until a `<!-- epic-orchestrator session=<successor's id> -->` comment is
   there. If it isn't there after two hours, ask the conductor again; never stop with no claim.
   Only then send each open sub-session one `send_message` naming the successor's id, so its reports go there;
   delete this session's check-ins, tell the conductor in one line, and stop.
5. **Pause wins.** If step 8's three conditions hold (nothing in flight), pause instead of restarting: a pause needs
   no successor until the epic wakes, and the wake-up starts a fresh session anyway.

The conductor's check-in reads every orchestrator's share the same way and flags any over the line.

## Keeping this session's own context flat

An orchestrator lasts a working day only if each check-in adds little. A check-in that finds nothing adds a few
thousand tokens on a warm worker and many more when the worker had restarted, and the restart block (the runtime
announcing the connectors' tools and instructions again) is not this session's to cut. What it can cut is how often
it wakes and what it reads.

1. **The budget: a check-in that finds nothing adds under 4k tokens of its own** (the prompt, one `ReadNotifications`,
   one state read, a reply of a few lines). Over that, something below was skipped.
2. **Check in every 2 hours, not hourly, while the only thing outstanding is the merge queue** (every pull request
   queued or waiting on a rerun, no card unanswered, nothing ready to start). A sub-session's merge, drop or block
   reaches this session at once by its own message, so the timed check-in only catches what no message announces. Go
   back to hourly when a sub-session is building or an answer is due. When nothing at all is in flight, step 8 pauses
   the epic instead. Each wake after the container slept costs a restart block, so fewer wakes is the saving. Set
   the next check-in when this one ends, with `send_later` (`delay_minutes: 120`).
3. **Do not `subscribe_pr_activity` to a sub-session's pull request.** Each CI and review event arrives as a
   notification, and `ReadNotifications` is the biggest read an orchestrator can see. The sub-session subscribes to
   its own pull request and sends a milestone. Subscribe only to a pull request this session itself opened.
4. **One line per pull request.** Read each pull request's state (merged, closed, draft, ready, queued), its checks
   and its title in one call per pull request with `gh pr view <n> --json state,isDraft,mergeStateStatus,title,statusCheckRollup`
   or the plugin's helper if the project has one, not `list_pull_requests` over the whole repository. A queued pull
   request is read from the timeline, never from `auto_merge`, which reads null once queued. Name the session
   holding each pull request (its newest `<!-- pr-owner session=<id> -->` comment, or the session that opened it)
   and how long ago it was active: hand a pull request to a sub-session only when no other live session holds it,
   and post the claim for the sub-session (`<!-- pr-owner session=<its id> -->`) when you hand it over.
5. **A helper does every read over a few hundred characters**: CI job logs, the decision log or any page, long issue
   threads, other sessions' events, lists of pull requests. Only its summary comes back.
6. **Load the fewest tools, once.** Each `ToolSearch select:` loads every schema asked for, and they stay in the
   context. Ask for the tools the next steps need, not a list "in case".
7. **Count it.** `get_session` shows `external_metadata.context_usage.used_tokens`; read it at the start and end of an
   idle check-in. A check-in that added over 4k says what added it in the decision log. Past the handover line,
   hand over (`session-handoff`, a restart prompt on the epic).

## At every check-in: ready issues nobody has claimed

Every orchestrator check-in and the conductor's hourly check-in list the open issues that are ready to build and
carry no live claim (no `<!-- pr-owner session=... -->` comment active within settings key `claim_live_hours`), with
the project's claim hook (`${CLAUDE_PLUGIN_ROOT}/hooks/prompt.py`) or by reading the comments. An orchestrator
starts a sub-session for each such issue in its own epic.

## Keeping it true

- When a dependency becomes clear, write it into the issue (`Needs #n` under Notes) or add a GitHub "blocked by"
  link, and remove its entry from the implied file.
- Before telling the owner that a pull request merged, is queued or is waiting, read its state from GitHub in the
  same turn (`pull_request_read`). Never take it from a sub-session's message or from memory.
- Sessions the orchestrator starts are told in their brief that it orchestrates the epic, and that they report to
  it and don't run this skill.
- `tree.py --self-test` checks the drawing offline.

## Further reading

- `${CLAUDE_PLUGIN_ROOT}/rules/sub-session.md`: the block every sub-session gets in `append_system_prompt`.
- `${CLAUDE_PLUGIN_ROOT}/rules/orchestrator.md`, `handover.md` and `asking-the-owner.md`: the standing rules this
  skill carries out.
