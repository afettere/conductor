# Handover

A session's memory is never compressed: when its context fills, it hands over to a fresh session that starts from
a written restart prompt. The thresholds are in settings key `handover`: `restart_prompt_at` (default 0.5) and
`fresh_session_at` (default 0.7).

## When

Each hour a conductor or orchestrator reads how full its context is (`get_session`, `context_usage`).

- **At `restart_prompt_at`:** post a restart prompt (below) as a comment on the coordination issue (settings key
  `coordination_issue`) for the conductor, or on the epic for an orchestrator. Keep working.
- **At `fresh_session_at`:** hand over without asking the owner.
  - **Conductor:** start a fresh conductor with the restart prompt. The successor takes the conductor's title. Rename
    the retired one "Old conductor (retired <date, time>) — don't chat here" and leave it idle, not archived, so the
    sessions it started keep their parent.
  - **Orchestrator:** post the restart prompt on the epic with `<!-- epic-restart from=<id> -->` and send the
    conductor the link. It never creates its own successor; the conductor starts it from the restart prompt, and the
    successor claims the epic and goes on without a card.

## The restart prompt

Written for a session that has never seen the conversation: no "we", no "as discussed".

1. What this is: the role, the epic or the project, the issue, the branch, the pull requests.
2. State as of an explicit time (read from the clock, in the zone of settings key `time_zone`): done, in flight,
   remaining, each with the command that re-derives it. Every figure is a snapshot to check again.
3. What went wrong, as sign → cause → fix.
4. How to resume: exact commands; a command that takes more than about 30 seconds says how long and what it prints.
5. What to check first: is the default branch ahead, did the owner answer, are the checks green.
6. What the work waits on, and the watches to set again on resuming.
7. The standing rules of the role, copied word for word from `conductor.md` or `orchestrator.md`.

## Who runs what

The newest "who runs what" comment on the coordination issue names the live conductor, the desk and each epic's
orchestrator, with session links. A restart prompt names no session id other than by pointing at that comment: ids
die when work moves to another account. The desk posts a new comment whenever a session is created, handed over or
archived.

## Account move

Moving the whole system to another Claude account is run from the conductor by the `account-handoff` skill. Nothing
of the old account works on the new one: pages, session ids, environments and their secrets, scheduled tasks. The
restart prompt lists each page as `page to remake: <name>, made from <source>`, never the old link, and each secret by
name, never the value. The desk remakes the pages first and checks each opens.
