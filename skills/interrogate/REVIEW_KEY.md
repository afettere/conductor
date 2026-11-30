# The review key for other vendors' models: a design sketch

**State: a sketch, not built.** Until a review key exists, `interrogate` uses Claude models only. Nothing here is a
secret: a key's value never appears in the repository, a pull request, a log or a chat.

## What it is for

A review panel can mix Claude models with other vendors' models reached through a model-routing service (one key,
many vendors). That needs a key of its own for reviews, with a spending cap, kept apart from every other key the
project uses.

## The design

1. **Where the key lives:** a CI secret in an environment of its own (for example `review`) that only one workflow
   names, restricted to runs from the default branch, so no branch's copy of the workflow can read it. It is never set
   in a session's environment, a deployed service or a `.env` file.
2. **Its spending cap:** a key created for reviews only, with a monthly credit limit the owner sets. The service
   refuses calls past it, so it is the hard ceiling on cost.
3. **What uses it:** one workflow, started only by hand or by a session (`workflow_dispatch`, never by a push, a
   comment or `pull_request_target`), with a pull request number as its input. It:
   - checks out the default branch's own script only, never the pull request's code;
   - fetches the pull request's diff as text through the GitHub API;
   - sends the diff, the intent and the `interrogate` brief to each configured model, asking the service to route only
     to providers that keep no copy and don't train on the data;
   - filters the diff before it leaves GitHub: refuses a diff a secret scanner flags, drops environment files and
     anything that can hold personal data, and stops if what is left is over a size cap, so one run can't send the
     whole repository;
   - caps each run (at most three models, a token limit each) and logs the tokens and cost of each;
   - uploads each model's answer as a run artifact and posts nothing; its token is read-only;
   - pins every action it uses to a full commit hash.

   **The answers are untrusted input.** They are only ever artifacts: never pasted into a shell, a workflow expression
   or a pull request's text unescaped.
4. **How the skill uses it:** `interrogate` starts the workflow, downloads the answers, and treats each other-vendor
   finding like a Claude reviewer's: as a claim to prove. The session runs each finding's command itself, and only
   findings a run proves are kept. The other vendors' models never run code and never see a secret.
5. **With no key:** the workflow's first step sees the secret is empty, writes "no review key: Claude models only" and
   stops green. The skill then runs its panel on Claude models only and says so in the report. A missing key never
   blocks a pull request.

## What a security review should look at

- The diff leaves GitHub: the service and the model's vendor see it.
- Prompt injection: the diff may hold text written to steer the model. The answers are claims, proven or dropped by a
  run in the session.
- Who can start it: anyone with write access can dispatch it; the monthly limit and the per-run caps bound the cost of
  misuse.

---

Part of the `interrogate` skill, adapted from pstack by Lauren Tan (poteto), MIT licence: see
[the notice](../PSTACK_NOTICE.md).
