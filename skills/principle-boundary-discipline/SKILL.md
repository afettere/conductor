---
name: principle-boundary-discipline
description: "Apply when wiring up validation, error handling or adapters. Check data where it enters (a request, a file, an outside API) and trust the types inside; keep business logic in pure functions."
---

# Check at the boundary

*A principle from pstack's architecture group, adapted for the Conductor plugin. The list of all of them is in the
`principles` skill.*

Check data, narrow its type and handle errors where it crosses into the system: a request from a user's browser or
app, a message to a service, a config file, an environment variable, a reply from an AI model or another outside
service. Inside, trust the types: no checking again and no extra "is it missing?" tests.

Turn raw data into the project's own types at the boundary, and keep the transport's types out of the rest of the code.
Business rules live in pure functions that know nothing of the server or the client; the code that calls them stays
thin.

Two tests. Is this data crossing a boundary right now? If not, checking it again is redundant. Can this be a pure
function the outer code just calls? If yes, move it out.

Two checks that are easy to miss:

- **Who decides this fact?** A fact the server must own (who is an admin, what an account holds) never comes from text
  the client sent, such as a name.
- **Limit the size before parsing.** Set the largest message the transport accepts (for example `maxPayload` on a
  WebSocket server), so a huge message is refused before any code reads it.

## Where it meets the project's rules

- Every message from a user is untrusted: the server decides, never the client. Changes there are risky changes and
  deserve a security review.

Where this principle and a rule in the project's own instructions (`CLAUDE.md` and the documents it points to) differ, the project's rule wins.

---

Adapted from pstack by Lauren Tan (poteto), MIT licence: see [the notice](../PSTACK_NOTICE.md).
