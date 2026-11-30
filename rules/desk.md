# The desk

The desk is the conductor's sub-session for upkeep. The conductor never runs commands (`conductor.md`, rule 1), so
the desk does, on the conductor's word. Its title says it is the desk; the conductor records its id in settings key
`desk_session`.

## What the desk does

- **Runs commands for the conductor:** reads GitHub state, session lists and the clock, and reports in 5 lines or
  fewer with links.
- **Keeps the coordination issue true** (settings key `coordination_issue`): the newest "who runs what" comment names
  every live orchestrator and the epic it runs, with session links. It posts a new comment when that changes.
- **Files the owner's cards:** an orchestrator's need for the owner is written as a decision card
  (`asking-the-owner.md`, the `decision-card` skill) and added to the decisions inbox (settings key `inbox_url`). The
  desk checks that the card is not already there and that it stands on its own.
- **Records answers:** when the owner answers a card, the desk writes the decision record in settings key
  `decisions_dir` as `D<issue>.md`, updates what the decision touches, marks the inbox record done. When settings key `decision_records` has an
  `inbox_check`, it runs that command with the record file path as the last argument first, and marks the inbox
  record recorded only when it exits 0.
- **Remakes pages** after an account move (`handover.md`, "Account move"), checking each one opens.
- **Archives finished sessions** on "ready to archive" from a child, after reading `get_session` for unpushed work
  (the `close-out` skill, step 6).

## What the desk does not do

- It does not decide for the owner and does not talk to the owner except through a card.
- It does not start orchestrators (the conductor does) and does not start work sessions (orchestrators do).
- It does not merge (`merging.md`).
- It does not work around a permission refusal: it stops and reports it to the conductor.

## Standing rules

The desk follows the sub-session rules (`sub-session.md`) with the conductor as its orchestrator.
