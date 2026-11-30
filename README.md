# Conductor

A Claude Code plugin that runs a GitHub project through a tree of long-lived Claude sessions: one **conductor** at
the root, a **desk** that does its upkeep, an **orchestrator** for each epic, and **sub-sessions** that do the work.
The owner sees only cards in one decisions inbox.

## Why it exists

One person can run a large project through many Claude sessions at once. Two things then run out.

- **Context.** A session that works for hours fills its memory. When it is compressed, the session forgets what it
  promised. Conductor makes each session hand over to a fresh one before that happens.
- **The owner's attention.** Twenty sessions that each ask questions in their own chat bury the owner. Conductor sends
  every question up the tree to one inbox. A session decides for itself everything that can be undone later.

Everything else follows from those two limits.

## The roles

```
                 owner
                   │  answers cards in the decisions inbox
                   ▼
              conductor ──────────── desk
          (routes, decides,     (runs the commands: records,
           runs no commands)     the inbox, check-ins, upkeep)
         ┌─────────┼─────────┐
         ▼         ▼         ▼
   orchestrator  orchestrator  orchestrator     one per epic
     ┌──┴──┐       │
     ▼     ▼       ▼
    sub   sub     sub                          one issue or pull request each
```

- **Conductor.** The one session that oversees everything for the owner. It routes work, decides, and relays. It does
  no work itself and runs no commands. It is the root of the session tree: it starts every orchestrator and every
  successor. Rules: `rules/conductor.md`.
- **Desk.** The conductor's hands. It writes decision records, keeps the inbox, runs the scheduled check-ins and does
  any command the conductor needs. Rules: `rules/desk.md`.
- **Orchestrator.** One for each epic, the title starting with `(orch) `. It draws the epic's tree of issues, starts
  sub-sessions for ready work, reviews and merges what they deliver, and reports to the conductor in 5 lines or fewer.
  The details go on the epic issue. Rules: `rules/orchestrator.md`.
- **Sub-session.** Does one piece of work: one issue, one pull request. It never asks the owner anything. It sends
  what it needs to its orchestrator, and closes out when its work has merged. Rules: `rules/sub-session.md`.

## How the owner is asked

- **Decision cards.** A question for the owner is a card in the decisions inbox, a web page made by `/conductor-setup`.
  A card stands on its own. It gives 3 to 5 real options, the recommended one first, each with its advantages and
  disadvantages. Every number on it says whether it was measured, inferred or guessed. The `decision-card` skill holds
  the recipe.
- **Only the owner's decisions.** Money, security, accounts, other people's things, anything that can't be undone, and
  anything that changes an earlier decision of the owner's. A session makes every other choice itself, records it as
  provisional, and carries on.
- **The ⏸ NEEDS YOU block.** A session that waits on the owner puts `⏸ NEEDS YOU` in its title. Its last message ends
  with one block: what is needed, where to answer, what it blocks, and since when. A request is shown once; an
  unchanged request is not repeated.
- **Decision records.** Each answer is written to `<decisions_dir>/D<issue>.md`, named after the issue it belongs to,
  with the owner's own words and the time. Superseded text is struck through, never deleted.
- **Steps only the owner can do** come as exact instructions: each command block starts with `cd` to the folder it
  runs in, and each click path names every screen. The session does everything a tool can do itself.

Rules: `rules/asking-the-owner.md`.

## Handovers

- **At 50% context**, a session posts a restart prompt on its epic issue (the conductor posts its own on the
  coordination issue). The prompt holds everything a fresh session needs to carry on. Template:
  `templates/restart-prompt.md`.
- **At 70% context**, the session asks the conductor to start its successor from that prompt and then stops. The
  conductor hands itself over the same way, without asking the owner.
- **The who-runs-what log.** The coordination issue holds a comment for each change: which session runs which epic,
  and who took over from whom. An epic issue's newest `<!-- epic-orchestrator session=… -->` comment names its
  orchestrator.

The thresholds are settings (`handover`). Rules: `rules/handover.md`.

## Install

```
/plugin marketplace add afettere/conductor
/plugin install conductor@conductor
```

Then, in the session that will be the conductor, run:

```
/conductor-setup
```

It asks for the settings and writes `.claude/conductor.json`. Then it files the coordination issue, publishes the
decisions inbox, creates the decisions folder, the conductor's hourly check-in and the desk session. Run it again any
time: it finds what exists and makes only what is missing.

### The settings file, `.claude/conductor.json`

Everything about your project lives here. The plugin itself names no project. The schema is
`config/conductor.schema.json` and an example is `config/conductor.example.json`.

| Key | What it is |
| --- | --- |
| `owner_name` | How cards and the ⏸ NEEDS YOU block name the owner. With `owners` set it is built from the names ("Sam and Lee"), unless you set it. |
| `owners` | The people who answer cards: a list of `{name, label, page}`. `label` is the GitHub label that marks an item as waiting on that person. `page` is the link to their decisions page. A project with one owner can set only `owner_name`; it is read as a one-item list. |
| `time_zone` | The owner's IANA time zone, for example `America/Denver`. Every time written for the owner uses it. |
| `repo` | The GitHub repository, `owner/name`. |
| `coordination_issue` | The issue number of the who-runs-what log. Written by `/conductor-setup`. |
| `inbox_url` | The link to the decisions inbox page. Written by `/conductor-setup`. |
| `decisions_dir` | Where decision records go. Default `docs/decisions`. |
| `conductor_session` | The conductor's session id. Written by `/conductor-setup`. |
| `desk_session` | The desk's session id. Written by `/conductor-setup`. |
| `orchestrator_sessions` | The orchestrators' session ids. Each adds its own when it claims an epic and removes it at close-out. |
| `handover` | `restart_prompt_at` (default `0.5`) and `fresh_session_at` (default `0.7`), as fractions of the context. |
| `claim_live_hours` | How long, in hours, a claim on an issue or pull request counts as live without activity. Default `2`. |
| `overnight_pause` | `enabled`: whether a pause stops everything (merges, deploys, spending, check-ins) until it is resumed. |
| `merge` | `auto_merge`: a session turns on auto-merge for its own pull request. `codeowners_wait`: a change to a path in `CODEOWNERS` waits for its code owner. `draft_prs` (default true): false makes sessions open pull requests ready, never draft. `no_review`: no review of any kind; a session merges its own pull request when the required checks are green (turns `codeowners_wait` off). |
| `claim_branch_pattern` | The branch name a session uses for an issue, with `{n}` for the number, for example `agent/issue-{n}`. For projects whose own tooling reads claims from branch names. Default: any name. |
| `bash_guards` | `github_poll`, `pgrep_self_match`, `background_timeout`, `secret_file_write`: each true (default) or false. `background_timeout_minutes` (default 60) is the timeout given to a background command that names none. |
| `agent_git_identity` | `{name, email}`: sessions commit as this author through the session environment file, set at session start. Default null: git is left alone. |
| `decision_records` | `formatter`: a command that writes the comment for a decision a session made itself (`--decision`, `--reason`, `--undo`, optional `--area`; prints the body). `inbox_check`: a command the desk runs on a decision record file before marking its inbox record recorded. Both default to none. |
| `time_label` | A label written after every time, for example `MT`. The clock line shows it instead of the zone's own abbreviation (`MST`, `MDT`). Default none. |
| `reply_format` | `check_time_label` (default true; needs `time_label`): the `reply_format` hook blocks a final message with a time that lacks the label. `check_issue_links` (default false): it blocks a `#N` that is not a link. |
| `stop_check` | `fetch` (default true): fetch origin before judging what is unpushed. `signature_check` (default false): tell once per commit about pushed commits with no signature where signing is set up. |
| `ranking` | `command` or `file`: where `whats-next` reads the project's own ranking, one line per issue, best first, as `#<number> <reason>`. Default none: it orders by label priority, then the coordination issue, then oldest first. |
| `label_vocabulary` | The path of a JSON file `{"labels": [...], "patterns": [...]}`. The `label_guard` hook refuses a label that is neither listed nor matched by a pattern, because GitHub creates any label it is handed. Default none: no check. |
| `dedup` | `near_duplicates` (default true): an issue whose title resembles an open issue is refused once, with the list. `pr_file_overlap` (default true): a pull request that changes files an open pull request changes is refused once, naming them. `similarity` (default 0.6): the share of words two titles must share. The same call repeated goes through. |
| `session_start_lines` | Lines printed to every session at start, for example the commands to run before pushing. |
| `disabled_hooks` | Hooks to switch off, by name (see below). |

## The hooks

All hooks are Python 3.11 or newer, standard library only. They fail open: when a hook can't read its input or
reach GitHub, it lets the call through. With no settings file they stay idle and say once how to run
`/conductor-setup`.

| Hook | When | What it does |
| --- | --- | --- |
| `session_start` | session start | Prints `session_start_lines` and any problem in the settings file. Sets the git author when `agent_git_identity` is set. |
| `prompt` | every prompt | Prints the time from the clock in `time_zone`. If the prompt names `#n` and another live session holds it, says which. |
| `issue_search_first` | before filing an issue | Refuses to file a new issue until the session has searched the existing ones. |
| `pr_closing_words` | before writing a pull request | Refuses text like "does not close #12", which GitHub reads as closing #12. |
| `pr_owner` | before a push, an auto-merge change or a claim | Refuses to touch a pull request or issue that another live session holds. |
| `conductor_no_commands` | before a shell command | Refuses shell commands in the conductor's session. |
| `bash_guards` | before a shell command | Four guards, each switched in `bash_guards`: a loop that waits on api.github.com with no visible refusal; `pgrep -f` patterns that match the running shell; a background command with no timeout (given `background_timeout_minutes`, default 60); a write to `.env`, `*.pem`, `*.key`, `id_rsa` or `id_ed25519` (templates stay writable). |
| `reply_format` | end of a turn | Blocks once when the last message has a time without `time_label`, or (if on) a `#N` that is not a link. |
| `label_guard` | before a shell command or an issue write | With `label_vocabulary` set, refuses a label that is not in the vocabulary file. |
| `dedup_check` | before filing an issue or opening a pull request | Shows open issues that look the same, and open pull requests that change the same files, once. |
| `stop_check` | end of a turn | Blocks ending a turn with unpushed work. Warns when a session that may not ask the owner writes a ⏸ NEEDS YOU block. |

The three GitHub hooks (`issue_search_first`, `pr_closing_words`, `pr_owner`) match both the GitHub MCP tool names and the shell, and read a `gh api` call the way they read the tool call, because a session may have only `gh api`.

To turn one off, put its name in `disabled_hooks`, for example `["issue_search_first", "stop_check"]`. Do this when
your project already runs its own hook for the same job.

## Which text a repository's own text gate sees

A project may run its own check on prose (a style or reading-level gate over the repository's files). The plugin
splits its text like this, so you know what such a gate reaches:

- **Outside your repository, never checked by it:** the plugin's own files (`rules/`, `skills/`, `commands/`,
  `templates/`, hook messages). They live in the plugin, not in your checkout.
- **Inside your repository, written by sessions, so checked by it:** decision records in `decisions_dir`, and any
  file a session commits (docs, `CLAUDE.md` changes). Sessions follow the project's `CLAUDE.md` for these, so put the
  text rules there.
- **On GitHub, not in files:** issue, pull request and comment text, including the `pr-owner` claims and decision
  comments (`decision_records`). A gate that reads only files never sees them; one that reads pull request
  descriptions does. The `decision_records.formatter` command is where a project fixes the wording of those
  comments.
- **In the decisions inbox page (a hosted page):** cards. Not in the repository.

The plugin never copies its own rule or skill text into your repository. If your gate must hold what a session says,
add the rule to `CLAUDE.md`, where it applies to everything a session writes.

## The rules it enforces, and why

Each comes from a real mistake. Each is a rule in `rules/` and, where a check can hold it, a hook or a test.

- **The conductor runs no commands.** A conductor that does work stops watching the whole tree. The desk runs
  commands for it.
- **Sub-sessions never ask the owner.** Questions go up the tree, so the owner has one inbox and not twenty chats.
- **Never work around a refused permission.** A refusal is a decision by a person or a policy. The session stops and
  reports it, and the owner decides.
- **Times come from the clock.** Sessions guess times badly. The clock line on every prompt gives the real time.
- **Ratchet checks compare with the merge base.** A check that counts something (warnings, files, size) and allows no
  increase must compare with where the branch left the default branch, not with the default branch's current tip.
  Otherwise another pull request's change shows up as yours.
- **Merges check their conditions first.** Before a merge, the session reads back for anything said to come first,
  checks each against GitHub as it is now, and looks at everything the merge will carry. Rules: `rules/merging.md`.
- **Nothing project-specific in the plugin.** Every project fact lives in the settings file. A test holds this
  (see Contributing).

## Limitations and costs

- **Sessions are expensive.** A conductor, a desk and an orchestrator run all day before any work is done, and each
  sub-session is a full session. Expect a cost many times that of one person in one chat.
- **It is not for small projects.** For a handful of issues, one session is faster and cheaper. Conductor pays off when
  several epics run at once for days.
- **It needs GitHub and cloud sessions** that can start other sessions and send messages between them.
- **It doesn't make sessions careful.** It catches some mistakes with hooks and asks for the rest in rules. Review what
  merges.

## Contributing

- **Run the tests:** `python3 -m unittest discover -s tests`. Each hook is tested the way Claude Code runs it: JSON
  on stdin, with the exit code and output checked. Nothing in the tests touches the network.
- **Check the plugin:** `claude plugin validate .`.
- **Keep it generic and private.** `tests/test_no_project_names.py` fails on email addresses, real session, task,
  environment and page ids, decision ids, hosting names, and a list of private names. That list is kept as SHA-256
  hashes, so the file names nobody. The file says how to add a name. CI runs these tests and a gitleaks secret scan of
  the whole history on every push and pull request (`.github/workflows/test.yml`).
- **Write for a newcomer:** plain English, short sentences, one idea per sentence.

## Licence

MIT, copyright The Conductor contributors: see `LICENSE`. Some skills are adapted from pstack by Lauren Tan, under
pstack's own MIT licence: see `skills/PSTACK_NOTICE.md`.
