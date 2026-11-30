# Lessons baked in

Five lessons from running the system for real. Each is a rule here and, where a check can hold it, a hook or a test.

1. **Sub-sessions never ask the owner directly;** they send the need to their orchestrator (`asking-the-owner.md`,
   "Who may ask"). A stop hook warns on a `⏸ NEEDS YOU` block in a sub-session.
2. **The conductor runs no commands;** the desk does (`conductor.md`, rule 1; `desk.md`). A PreToolUse hook refuses
   Bash in the session whose id is settings key `conductor_session`.
3. **Never work around a permission refusal.** A refused tool call is the owner's or the system's answer: don't retry
   it and don't reach the same effect another way; stop and report it to the parent.
4. **Ratchet checks compare with the merge base, not with the default branch's tip.** A check that counts something
   and fails when the count goes up must count at the point the branch left the default branch; comparing with the
   tip blames a branch for what others merged since.
5. **Times come from the clock, never estimated.** Every time written for the owner or into a record is read with
   `TZ=<settings key time_zone> date` at that moment; the clock line the hooks print each turn is the source.
