# Merging

A merge can't be taken back, and it publishes everything in the pull request, not only the change it was opened for.

1. **Re-read the conditions before merging.** Before merging, read back through the conversation, the pull request's
   description and its comments for anything said to come first or to be waited for ("merge #A first", "waits on
   #B", "republish after the merge", "needs the owner's OK"). Check each against the host as it is now, not as it was
   when the condition was written.
2. **An instruction to merge doesn't lift a condition.** If a condition isn't met, stop and ask the owner with a
   decision card (`asking-the-owner.md`), even when the owner has just said "merge it": name the condition, say what
   merging now would do, and give the choices. Merge only on the answer.
3. **Look at what the merge will carry.** Check the pull request's commits and files just before merging. If it
   holds commits from another open pull request, or anything else beyond its own change, that is a condition under
   rule 2.
4. **Say the conditions where the merge happens.** A pull request that must wait for something says so at the top of
   its description, not only in a chat reply.
5. **Delegated work follows this too.** Subagents and the desk don't merge; they report what is ready and what it
   waits on. The conductor never merges.
6. **A session merges its own pull request,** without the owner, when settings key `merge` has `auto_merge` true: once
   rules 1 to 3 hold it turns on auto-merge, which merges when the required checks are green, through the merge queue.
   The default branch moving after a push then needs no new merge, only a conflict does. A change to a path covered
   by the code-owners file also waits for the second reviewer's approval when `codeowners_wait` is true, which no
   session holds: say so on the pull request. When `merge` has `no_review` true, no review of any kind is asked for or
   waited on and `codeowners_wait` counts as false: the session merges once the required checks are green. Rules 1 to
   3, 7 and 8 still hold; the real run in rule 7 is a check, not a review.
7. **A change people see is run for real first:** before auto-merge, a fresh agent that didn't write the change runs it
   (using the project's verify skills, where it has them) and records what it saw on the pull request. Not for
   changes nobody sees.
8. **Never skip a check to get green:** no skipped test, no raised baseline, no unexplained exemption.
9. **Never rewrite someone else's branch,** force-push, squash-merge, push an empty commit to kick CI, or close and
   reopen a pull request to restart it.
