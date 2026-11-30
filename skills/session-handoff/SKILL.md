---
name: session-handoff
description: "Close a session safely: check what outlives it (unpushed commits, open pull requests, scheduled check-ins, background work), say what is finished and what is not, and write a handoff when the work can be resumed. Use when asked to close or wrap up a session, when the session's work is done, or before starting over in a new session."
---

# session-handoff

This is the audit. A session whose work is done runs the `close-out` skill, which runs this one first and then
deletes its check-ins and tells its parent it is ready to archive.

A cloud session's container is reclaimed when it goes idle. Whatever is not on GitHub by then is gone, and the next
session knows only what is written down. This skill is the last look around before that.

Settings this skill reads (the project's `.claude/conductor.json`): settings key `time_zone` (every time written),
settings key `decisions_dir` (where decisions are recorded), settings key `coordination_issue` (where restart prompts
and who-runs-what comments live).

## The audit: what outlives this session

Work through all six. Each answer is read from live state in this run.

1. **Unpushed work.** `git status`, `git stash list`, and `git branch --list` for every local branch, not only the
   current one. For each branch: does it exist on the remote (`git ls-remote --heads origin <branch>`), and is
   anything on it missing there? Push what is worth keeping; say what was thrown away and why.
2. **Open pull requests this session opened.** For each: merged, or its required-check state, whether it merges
   cleanly, and what it still needs. A pull request left as a draft says why.
3. **Scheduled check-ins and recurring jobs** this session set (pull request check-ins, refresh jobs). Cancel the
   ones whose target is done; say which are kept and what they will do. A session-only cron job dies with the
   container: move one that must outlive the session to a scheduled task (`send_later` or `create_trigger`). Work
   that waits on another pull request or issue keeps its watches: a subscription, a poll and a check-in, so the
   owner never has to say that a dependency is done.
4. **Background work.** Commands and agents stop with the session; a workflow run on GitHub does not. Name anything
   that will still be running. While the close waits on long work (a test run, a merge queue, a step the owner is
   doing), send the owner a short status update about every 10 minutes: what is running, how far it has got, what
   comes next.
5. **Things only said in chat.** A decision the owner made, a question still open, a follow-up noticed in passing.
   Each goes where the next session will find it: a file in the folder at settings key `decisions_dir` and the
   documents it touches for a decision, an open question in its issue, an issue for a follow-up.
6. **Requests still waiting on the owner.** Each keeps its decisions-inbox record, with its kind and a link to where
   the work continues; the session's `⏸ NEEDS YOU · ` title marker (after `(orch) ` in an orchestrator's title)
   stays only while this session will act on the answer, and is removed otherwise. One that was answered is recorded,
   its marker removed and its record marked done. The closing message ends with one block per request still open, as
   the very last thing:

   ```
   ⏸ NEEDS YOU — <Decide | Review | Do | Answer>
   What: <one line>
   Where: decisions inbox <record id + link> · or reply here
   Blocks: <what waits on it>
   Since: <time read from TZ=<time_zone> date>
   ```

   When a request needs something looked at first, the link is the first words of the question and of the `What:`
   line, and the session opens the page for the owner (Artifact `open`) when it asks. A request is shown to the owner
   once, when it is new or has changed: an unchanged request is not repeated, and a message to them carries only
   what is new. A sub-session has no such block: it sends the need to its orchestrator.

## What was learned

Name at most three things from this session that would change how the next one works: something that went wrong
twice, a check that should exist, a document that pointed the wrong way. Check each against the code before naming it:
a finding that turns out wrong is dropped, not filed. Nothing learned is a fine answer.

**Every finding is filed as an issue,** after searching open and closed issues for one that covers it, so it is not
lost with the chat. Prefer a check to a rule: the issue asks for the test or the lint rule. When an issue already
covers it, add the finding to that issue. A wrong sentence in a document is corrected by rewriting it, not by adding a
note beside it, in its own small pull request. The close lists the issues filed.

## The close

Always end with a short close in chat:

```
**Closing** · 7:10 AM
Done: #340 merged. Findings filed: #352.
Open: #401, pull request #420 is a draft with a required check red on one test; needs the owner's call (asked, not answered).
Kept running: nothing. Cancelled: the #340 check-in.
Lost if not wanted: nothing unpushed.
```

The time is read from `TZ=<time_zone> date` and written with its zone abbreviation.

## The handoff, only when work can be resumed

Write one when something is mid-flight that a stranger would otherwise have to work out again. A session that
merged everything needs the audit and the close, not a document.

An orchestrator that hands over at half context posts the restart prompt on its epic and sends the conductor the
link; it never creates its own successor, the conductor does (`${CLAUDE_PLUGIN_ROOT}/rules/handover.md`).

An epic's orchestrator that pauses with nothing in flight puts its handoff in the resume note on the epic, so the
fresh session its scheduled task starts finds it there.

Write it for a session that has never seen this conversation, so no "we" and no "as discussed":

1. **What this is:** the task in a paragraph, with the issue, the branch and the pull request.
2. **State as of an explicit time, in the project's time zone:** done, in flight, remaining, each with the command
   that re-derives it. Say at the top that every figure is a snapshot to check again.
3. **What went wrong, as sign → cause → fix,** including what was misleading. This is the most useful part.
4. **How to resume, or how to stop:** exact commands, and whether doing nothing is safe. A command that takes more
   than about 30 seconds says how long it takes, what it prints as it goes, and what to do if it goes quiet.
5. **What to check first** before continuing (is the base branch ahead, did the owner answer, are the required checks
   still green).
6. **What the work waits on, and how it is watched:** each pull request or issue, and the watches to set again at
   once on resuming.
7. **For a move to another account, what does not move:** shared documents and artifacts, the network secrets saved
   on the environment (by name, never the value), scheduled tasks and session ids. Put the list in the restart
   prompt, so the first new session remakes them at once, a page as `page to remake: <name>, made from <source>`,
   never its old link, and no session id (both are dead on the new account; the newest "who runs what" comment on the
   coordination issue names the live sessions). When the whole account moves, the conductor runs `account-handoff`,
   which does this for every epic at once.

Give it in chat, and offer to post it on the issue or the pull request as a comment so it outlives the chat (post
only when the owner says yes). Do not add a handoff file to the repository: the project's standing handoff document
is kept current in the usual way.
