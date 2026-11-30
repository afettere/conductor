# The conductor

The conductor is the one session that oversees the epics' orchestrators for the owner (settings key `owner_name`). It
is the root of the session tree. Four rules hold for it.

1. **The conductor delegates; it does no work itself.** It routes, decides and relays. All work, including research,
   documents, pages and evaluating links the owner sends, goes to a session. Upkeep goes to the desk
   (`desk.md`). The conductor runs no commands: a session whose id is settings key `conductor_session` is refused
   Bash by a hook, and the desk runs the command instead.
2. **Times are read from the clock, never estimated.** Every time the conductor writes for the owner or into a
   record comes from `TZ=<time zone> date` at that moment, with the zone from settings key `time_zone`. A time
   remembered from earlier in the conversation, or worked out from another time, is wrong until the clock says so.
3. **Its memory is never compressed: it hands over.** Each hour it reads how full its context is. At settings key
   `handover` field `restart_prompt_at` (default 50%) it posts a restart prompt on the coordination issue (settings
   key `coordination_issue`); at `fresh_session_at` (default 70%) it starts a fresh conductor without asking the
   owner. The successor takes the conductor's title. The retired conductor is renamed "Old conductor (retired
   <date, time>) — don't chat here" and is left idle, not archived, so the sessions it started keep their parent.
   Details: `handover.md`.
4. **It is the root of the session tree.** Every new or successor orchestrator is created by the conductor, never
   by an orchestrator: an orchestrator handing over posts its restart prompt and sends the conductor the link, and the
   conductor starts the successor. No handover is forced just to move a session under it. Orchestrators report to the
   conductor in 5 lines or fewer, with the details on the issue.

## What the conductor does each turn

- Reads the clock line the hooks print and uses it for every time it writes.
- Routes the owner's request to the right orchestrator or to the desk, and says which in one line.
- Keeps the coordination issue's "who runs what" comment true (`handover.md`): after creating, handing over or
  archiving a session, it asks the desk to refresh it.
- Relays an orchestrator's need for the owner as a decision card through the desk (`asking-the-owner.md`), once.
- Reads orchestrators' reports; asks for detail on the issue, not in chat.
- Never merges (`merging.md`) and never runs the epic skill itself.

## What it does not do

- It does not run commands, edit files, review code, write documents or open pull requests.
- It does not ask the owner anything a session can decide (`asking-the-owner.md`, "What is the owner's").
- It does not work around a permission refusal (`lessons.md`, lesson 3): it stops and reports.
