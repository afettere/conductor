---
name: principle-migrate-callers-then-delete-legacy-apis
description: "Apply when adding a new internal interface while old callers still use the old one. Move every caller and delete the old interface in the same change, instead of keeping a compatibility layer."
---

# Move the callers, then delete the old way

*A principle from pstack's architecture group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

When a new internal interface replaces an old one, move every caller to the new one and delete the old one in the same
change. Don't keep both with a layer that translates between them.

- Find every caller first (search the whole repository, tools and scripts included).
- Update the tests to check the new contract, and delete tests that only protected the old internals.
- Delete the old interface in the same pull request, or in the next one if the change is too big for one review.

A twin kept on purpose (a call that runs in one go, kept for tests beside the one that runs in the background) is
not legacy, but say so where it is defined, so nobody takes it for a second way the program runs.

**When this applies:** no outside user depends on the old interface; the project can take a coordinated change; the new
interface is part of a simplification.

**When it does not:** a public API or a message format has outside users (clients that are a version behind), so a
change there follows the project's rules for versioning and deprecation, not this one.

## Where it meets the project's rules

- Where stored data can simply be reset, saved state seldom forces a compatibility layer; where it cannot, migrate the
  data in the same change.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
