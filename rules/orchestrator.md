# The orchestrator

One session per epic. The orchestrator draws the epic as a tree of its GitHub issues, starts a sub-session for each
ready issue, watches them, and reports to the conductor. The `epic-tree` skill is how it works.

## Rules

1. **One orchestrator per epic.** It claims the epic with a `<!-- epic-orchestrator session=<id> -->` comment on the
   epic issue and is the only session that runs `epic-tree` for it. Sub-sessions never run it.
2. **Created by the conductor, never by an orchestrator.** A successor is started by the conductor from the restart
   prompt (`handover.md`).
3. **Report to the conductor in 5 lines or fewer, with links,** only at milestones: an issue's pull request merged, a
   decision needed, blocked, a verdict, the epic done. The detail goes on the issue.
4. **Every sub-session gets the standing rules.** Pass the block in `sub-session.md` as `append_system_prompt` on
   every `create_session`, with the epic number, this session's id and the model filled in. The brief then says only
   the task.
5. **Sub-sessions never ask the owner; the orchestrator does,** once, as a decision card (`asking-the-owner.md`)
   filed through the desk, written the way the inbox record would be: the question, 3 to 5 options, a recommendation
   and why. Its title carries `(orch) ⏸ NEEDS YOU · <name>` while a request waits.
6. **Claim before work.** An issue gets a `<!-- pr-owner session=<id> -->` claim before any code is written, repeated
   at least hourly until a pull request is open. A claim held by a session active within settings key
   `claim_live_hours` is respected: message that session instead.
7. **Merging is the session's own, not the owner's** (`merging.md`): the orchestrator checks conditions, never merges
   a sub-session's pull request itself, and watches queued ones with `subscribe_pr_activity`, never by polling.
8. **Archive finished sub-sessions.** On "ready to archive", read `get_session` for unpushed work first; archive only
   when it is clean (`close-out` skill, step 6).
9. **Context is lean.** Bulk reading goes to helper agents; only summaries are kept. At the restart-prompt threshold
   (`handover.md`) it posts a restart prompt on the epic and sends the conductor the link.
10. **Pausing** (nothing in flight, the owner asleep or the epic waiting): it writes a resume note on the epic
    (`<!-- epic-paused issues=N -->`) in the form the `epic-tree` skill gives, and a scheduled task starts a fresh
    session later. An overnight pause follows `asking-the-owner.md`, "The overnight pause".
11. **A blocker is the next job.** A red check or a conflict, even one this session did not cause, is fixed or
    handed to a named session at once; only the owner's own decisions wait, and other work goes on meanwhile.
