---
name: principle-type-system-discipline
description: "Apply when designing types, reviewing a function's signature or writing typed code. Make impossible states impossible to write, give look-alike values their own types, parse outside data at the boundary, handle every kind."
---

# Let the types hold the rules

*A principle from pstack's architecture group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

Make the compiler reject impossible states, values mixed up with each other, and kinds nobody handled.

- **Give look-alike values their own types.** If two arguments are both numbers or both strings but mean different
  things (a user's id and an account's id, minutes and seconds), give each its own type and check it once
  where it is made.
- **Outside data has no type until it is parsed.** JSON, messages over the network, command-line arguments, config,
  environment variables and database rows go through a parse function at the boundary that returns the typed model.
- **Handle every kind.** A `switch` over a union ends in a check that fails to compile when a new kind is added.
- **Take types from the schema that owns the shape,** instead of writing a second copy by hand.

In a binary message format:

- Give each struct's encoded bytes their own type, so the bytes of one struct can't be put into another's list.
- Read a true/false byte as exactly 0 or 1, and refuse anything else.
- Keep the handshake (the hello and the refusal an older program must still be able to read) fixed outside any
  fingerprint of the rest, with a test that fails if it changes.

## Where it meets the project's rules

- A strictness ratchet (files under strict type checking can only grow) is this principle held by a check; moving a
  file into strict mode is applying it.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
