---
name: close-out
description: "Run once a session's work is done so nothing of it stays open: session-handoff, no owned pull request left, own check-ins deleted, notes up to date, a final 'ready to archive' to the parent, who archives it. Use when all work has merged or been handed on, or when the orchestrator says your work is done."
---

# close-out

Finished sessions left open clutter the owner's sidebar. Every session ends the same way, so none is left holding a
pull request, a check-in that will fire again, or a note nobody wrote down. `session-handoff` is the audit; this skill
is the audit plus the steps that leave the session closed. Run the steps in order. Each answer is read from live state
in this run, not remembered.

## The steps

1. **Run `session-handoff`** (`${CLAUDE_PLUGIN_ROOT}/skills/session-handoff/SKILL.md`) and fix what it finds.
2. **Nothing owned is left open.** `git status` is clean and every branch is on the remote. Each pull request this
   session opened has merged or been closed, or is handed to a named session: say which pull request and the
   receiving session's id, and that session must have said yes. If a pull request is still open and nobody takes it,
   stop here: the session stays open, and says which pull request is the reason. Then call
   `unsubscribe_pr_activity` for every pull request this session watches.
   An orchestrator also removes its own id from `orchestrator_sessions` in `.claude/conductor.json`.
3. **Delete own check-ins and wake tasks.** `list_triggers` (every page), `delete_trigger` for each one that fires
   into this session or that this session created; stop any `watch_url`. A check-in that must go on is handed to the
   parent by name (the parent re-creates it) and then deleted here. No check-in of a closed session fires again.
4. **Notes are up to date.** Where the next session will look: the issue's comment for each issue worked on (what
   is done, what is left, provisional choices), a decision record in the folder at settings key `decisions_dir` for
   each owner's decision, the decisions-inbox record for anything still waiting on the owner (an orchestrator files
   it through the desk), and for an orchestrator its restart prompt on the epic. Nothing goes to user memory unless
   the owner asked.
5. **Send one final message to the parent** (an orchestrator's parent is the conductor), `send_message`, at most
   five lines, with links, ending with the words `ready to archive`:

   ```
   #<issue> done: <pull request link> merged. Handoff clean: nothing unpushed, no open pull request,
   check-ins deleted, notes on the issue. <one line of anything the parent must act on>.
   ready to archive
   ```

   If step 2 stopped the close, send no such message; report what blocks it, as a milestone.
6. **The parent archives the child.** On "ready to archive" the parent reads `get_session` for the child first.
   When `unpushed_work` is true it does not archive: it asks the child what the work is (push it, delete it, or say
   it is scratch) and archives after the answer. When `unpushed_work` is false and the child is not working it calls
   `archive_session`. A session doesn't archive itself: the permission classifier may refuse a self-archive
   (provisional; try it only where the parent is gone, and say so). After step 5, stop; start nothing new.

## Who runs it

- **Sub-sessions:** run it when the work is done. Their standing rules
  (`${CLAUDE_PLUGIN_ROOT}/rules/sub-session.md`) end with it.
- **Orchestrators:** the epic-tree skill archives finished sub-sessions and again before a handover ("restarting at
  half context"); when an orchestrator itself ends, with the epic done, it runs this skill and its parent, the
  conductor, archives it. An orchestrator that only pauses runs the pause step of the epic-tree skill instead; one
  that hands over at half context posts its restart prompt and sends the conductor the link, and never creates its
  own successor (`${CLAUDE_PLUGIN_ROOT}/rules/handover.md`).
