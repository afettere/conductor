# Asking the owner

Whenever work needs input only the owner (settings key `owner_name`) can give, ask with a **decision card**, never
buried in a report. With several owners (settings key `owners`), a card is for one named owner and carries that owner's label. The `decision-card` skill holds the full recipe; this file holds the standing rules.

## What is the owner's

Money, security, accounts, other people's things, a deletion or wipe that can't be undone, something a merge can't
undo, and an earlier decision of the owner's that the choice would change. Everything else is the session's: decide,
record it on the issue as provisional, and carry on. A choice a later pull request can undo is never a card.

## The card

A record in the decisions inbox (settings key `inbox_url`): the question stands on its own (the feature, the issue or
pull request and the situation in plain words), with 3 to 5 real options, the recommended one first and marked
"(Recommended)", each with advantages and disadvantages, and every number labelled measured, inferred or guess. Every
card carries its options, so the owner answers on the record itself; a link to read first goes before everything
else in the question.

## Marking a request where the owner will see it

- A session title of `⏸ NEEDS YOU · <name>` while waiting; an orchestrator's title starts with `(orch) ` and the
  marker follows it: `(orch) ⏸ NEEDS YOU · <name>`.
- One block as the last thing in the turn's last message:

  ```
  ⏸ NEEDS YOU — <Decide | Review | Do | Answer>
  What: <one line>
  Where: decisions inbox <record id + link> · or reply here
  Blocks: <what waits on it>
  Since: <time read from the clock>
  ```

- A record in the decisions inbox.
- **Shown once:** a request is shown to the owner when it is new or has changed. An unchanged request is not repeated,
  and a message to the owner carries only what is new.

## Who may ask

- **Only the conductor and orchestrators ask.** A sub-session never asks the owner and never writes the block or the
  title marker; it sends the need to its orchestrator, written as an inbox record would be. The orchestrator files it
  through the desk. A stop hook warns on a `⏸ NEEDS YOU` block in a sub-session.
- **Subagents** (helpers inside a session) list the decisions they need for the session's cards.

## Recording the answer

An answer is an owner decision. Record it as its own file in settings key `decisions_dir`, named by the issue it was
made on (`D<issue>.md`; a second decision on the same issue is `D<issue>b`), in every document it affects, and on the
issue or pull request it came from; mark the inbox record done. Mark superseded text rather than deleting it.

## Steps for the owner

A step only the owner can do comes as full step-by-step instructions, each set of commands starting with `cd` to its
folder, no secret on a visible command line (a hidden prompt: `read -rsp 'Paste the token (it will not show): ' T`),
no command that opens a text editor. Steps go to the owner only once they are safe to run now, never ahead of a pull
request that hasn't landed. Long work shows it is moving: steps say how long they take and what prints; while
waiting, update the owner about every 10 minutes.

**Owner steps are scripts, not clicks.** A step a command can do is a script checked into the project (for
example under `tools/owner/`) and reviewed like any other code. The script is idempotent: a second run changes
nothing and says so. It reads a secret only at a hidden prompt, never echoes or logs it, and never takes it as an
argument. The card gives the one command that runs it and links the script's file in its pull request. A click path
through a web page stays only where no API or command line can do the step, and the card says why
(`no API: <why>`). Before a step tells the owner to create or set something, check its live state with the
service's API or command line, and drop or reword the step if it already exists. Never ask the owner to copy or
reuse a stored secret's value: services don't show a saved secret again, so the script makes a new one at a hidden
prompt.

## What the owner reads

Whatever the owner reads or reviews opens in one click where they can comment on it: a document, a page or a file in
the pull request's diff view, never a bare path or raw Markdown on a code host. Images are sent as files. Times are
in the zone of settings key `time_zone`, read from the clock.

## The overnight pause

When settings key `overnight_pause` has `enabled` true, the conductor and orchestrators stop starting new work and
stop asking the owner while the owner is asleep: requests already shown stay where they are, nothing new is shown,
and the work that needs no decision goes on. The pause ends when the owner next speaks to the conductor.
