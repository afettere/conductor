---
name: decision-card
description: "Write a decision card for the owner and record their answer: 3 to 5 real options, the recommended one first, advantages and disadvantages with every number labelled, a card that stands on its own, added to the decisions inbox and recorded in the decisions folder once answered. Use whenever work needs any input from the owner (a decision, feedback, an answer), or a card's answer has come back."
---

# decision-card

How to ask the owner for anything, give them links to review, and record what they answer. The numbers of the rules are
kept, so "card rule 4" means the same everywhere. The full standing text of the asking rules is
`${CLAUDE_PLUGIN_ROOT}/rules/asking-the-owner.md`.

Settings this skill reads (the project's `.claude/conductor.json`): settings key `inbox_url` (the decisions inbox
page), settings key `decisions_dir` (where answered decisions are recorded), settings key `owner_name` (who is asked),
settings key `time_zone` (every time written for the owner).

## Asking the owner: decision cards

Whenever work needs any input from the owner (feedback, a decision, an answer), ask with a decision card, marked as
rule 9 says. Never leave a question buried in a report. A card is a record in the owner's **decisions inbox**, the page
at settings key `inbox_url`: check first that it isn't there, then add it (the record shape is in
`${CLAUDE_PLUGIN_ROOT}/templates/`); read answers there. The rules below apply to every record. An urgent one also
gets a push notification, and a card at the keyboard, pointing to the page.

1. **Use a card for every decision that is the owner's.** A choice a later pull request can undo is the session's:
   decide it, record it as provisional, carry on. Otherwise one card per decision, with options even for a yes or no.
   Money, security, accounts, other people's things, anything a merge can't undo and any earlier owner decision it
   changes are the owner's.
2. **Give 3 to 5 options,** each a real, viable choice; no straw men. The card shows at most 4 plus its own "Other";
   put a fifth in the question text or split the card.
3. **Recommend what fits the project and earlier decisions.** Put first, marked "(Recommended)", the option that
   follows the project's goals, the decisions already made and what the real world would do; say why in a few words.
   The other options fit those decisions too. An option that breaks an earlier decision names it and says so plainly.
4. **Give advantages and disadvantages for each option**, in its description: what it gets the user or the project,
   what it costs (work, risk), and what it rules out. **Label every number** on a card: *measured* (with the command),
   *inferred* (with the file) or *guess*.
4b. **The owner answers on the record itself.** Every Decide and Answer record carries real options in its `options`
   field: for a single question, its answers; for several sub-questions, "take all the recommended answers" first and
   then one option per change, with the page's own "Other" for anything else. The first link in the question is where
   they answer (the inbox itself, or a checklist page with answer fields), never background reading; background goes
   after it, marked as such.
5. **Make each card stand on its own.** The owner may see only the card. Name the feature, the issue or PR, and
   the current situation in the question itself, in plain words.
6. **Record the answer.** A decision made on a card is an owner decision: record it as its own file in the folder at
   settings key `decisions_dir`, named `D<issue>.md` after the issue it was made on (never a running number), in the
   documents it touches, and in the issue or PR it came from; mark its inbox record recorded. Mark superseded text,
   never delete it.
7. **Delegated work follows this too.** Subagents and sub-sessions don't ask the owner; they list the decisions they
   need for their orchestrator's cards.
8. **Run it yourself first: automate before asking.** **Proceed on just doing things:** start the next step at once.
   **Never sit waiting: a blocker is your next job.** Fix a red check, a conflict or a pull request yours waits on at
   once, even if the cause isn't yours; only the owner's decisions wait, with other work meanwhile. A step only the
   owner can do comes as full, step-by-step instructions; every set of commands starts with `cd` to its folder. Steps
   that wait on a merge or a deploy go to them only once it has happened; never ahead as commands to paste.
   A step a command can do is a checked-in, idempotent script run by one command, not a click path; a click path
   stays only with `no API: <why>` (`rules/asking-the-owner.md`, "Owner steps are scripts, not clicks").
   **Show long work moving:** steps say how long they take and what prints; while waiting, update the owner every 10
   minutes.
9. **Mark every request where the owner will see it:** a `⏸ NEEDS YOU · ` session title while waiting (an
   orchestrator's title starts with `(orch) `, the marker after it: `(orch) ⏸ NEEDS YOU · <name>`), one
   `⏸ NEEDS YOU — <Decide | Review | Do | Answer>` block (What, Where, Blocks, Since) as the last thing in the turn's
   last message, and a decisions-inbox record. A link to look at first is the first words of the question and of
   `What:`, and the page is opened for them. A request is shown to the owner once, when it is new or has changed: an
   unchanged request is not repeated, and a message to them carries only what is new. Sub-sessions send the need to
   their orchestrator instead.

## Links for the owner to review

Whatever you give the owner to read or review must open in one click where they can comment on or edit it. Never give
a bare file path.

1. **A document is a page the owner can comment on or edit** (a shared document or artifact), never Markdown on a
   code host's file view. The Markdown in the repository stays the source; fold their edits back into it.
2. **A document that changed, or is already merged:** bring its page up to date, or make one, and say what changed.
3. **Code:** that file in the pull request's Files changed view, with the pull request link.
4. **Images and screenshots:** send them as files so they show inline, not as paths.
5. **Times:** in the time zone of settings key `time_zone`, read from `TZ=<zone> date` at that moment, never
   estimated and never UTC.
6. **A review, test or checklist is an interactive checklist page** (a checkbox, pass / fail / blocked and a notes box
   per item), never a static list.

Check a review link before sending it: it must open what was pushed.

## Steps

1. Read the inbox and check the question is not already there.
2. Write the record: the question standing on its own (rule 5), 3 to 5 options with the recommended one first
   (rules 2 and 3), each with advantages and disadvantages and every number labelled (rule 4).
3. Check it before adding it:
   - A card whose wording says the choice can be undone ("for now", "provisional", "as built", "can be changed",
     "confirm these") and names nothing that is the owner's is the session's choice (rule 1): decide it provisionally
     and don't send the card. If it really is the owner's, say why in the record's `ownerBecause` field.
   - A Do or Review card that only carries out a decision the owner already made is your own work: do it and cite the
     decision.
   - No secret on a visible command line, no "PASTE-TOKEN-HERE" placeholder and no request for a secret in a chat:
     use a hidden prompt (`read -rsp 'Paste the token (it will not show): ' T; echo; …"$T"…; unset T`).
   - Every command for the owner starts with `cd` to its folder, and none opens a text editor (`nano`, `vi`, …):
     write a secret with the hidden prompt above and a setting with `printf 'NAME=%s\n' "$V" >> the-file`.
   - Steps for the owner go only once they are safe to run now, never ahead of a pull request that hasn't landed.

   Then add it; if it is urgent, also send a push notification pointing to the page.
4. When the answer comes back, record it (rule 6): the decision file in the folder at settings key `decisions_dir`,
   the documents it touches, the issue or pull request, and the inbox record marked recorded.
