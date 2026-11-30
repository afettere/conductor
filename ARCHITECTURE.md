# Conductor: architecture

Conductor is a Claude Code plugin that gives any GitHub project a session system: one **conductor** at the root of
the session tree, a **desk** that does the conductor's upkeep, one **orchestrator** per epic, and **sub-sessions**
that do the work. Nothing in this repository names a project that uses it: everything project-specific comes from the
project's settings file (below). A test holds that, and CI runs it with a secret scan on every push
(`tests/test_no_project_names.py`, `.github/workflows/test.yml`).

## Layout

```
.claude-plugin/plugin.json        the plugin manifest
.claude-plugin/marketplace.json   a one-plugin marketplace so `/plugin install` works
README.md                         what it is, install, first run
config/conductor.schema.json  the settings file's schema
config/conductor.example.json an example settings file
hooks/hooks.json                  hook registration, paths via ${CLAUDE_PLUGIN_ROOT}
hooks/*.py                        the hooks, Python 3 standard library only
hooks/lib/config.py               reads and validates the settings file; one reader
rules/                            the roles and standing rules, one file each
skills/<name>/SKILL.md            the generic skills
commands/conductor-setup.md       the bootstrap command
templates/                        decisions inbox page, decision record, restart prompt
tests/                            python3 -m unittest discover -s tests                (each its own files)
```

## Language and tests

Hooks are **Python 3.11+ standard library only**: a project may have no Node. Every hook has a test file in `tests/` that drives it
the way Claude Code does (JSON on stdin, exit code and stdout/stderr checked), offline: GitHub calls go through one
function that tests replace. Run all of them with `python3 -m unittest discover -s tests`.

## The settings file

A project puts `.claude/conductor.json` in its repository. Hooks read it through `hooks/lib/config.py` only;
skills tell the session to read it. Missing file: hooks say once how to run `/conductor-setup` and otherwise let every
call through. Keys:

| Key | Example | Used by |
| --- | --- | --- |
| `owner_name` | `"Sam"` | cards, the ⏸ NEEDS YOU block |
| `owners` | `[{"name": "Sam", "label": "needs-sam", "page": null}]` | who a card is for; the label marks items waiting on that person; `owner_name` alone is read as one owner |
| `time_zone` | `"America/Denver"` | the clock line every turn; every time written for the owner |
| `repo` | `"example-org/example-repo"` | issue search, claims, pr-owner |
| `coordination_issue` | `1` | who-runs-what comments, restart prompts |
| `inbox_url` | `"https://claude.ai/artifact/…"` | decision cards |
| `decisions_dir` | `"docs/decisions"` | D&lt;issue&gt; records |
| `conductor_session`, `desk_session` | session ids | routing; written by `/conductor-setup` |
| `orchestrator_sessions` | list of session ids | sessions allowed a `⏸ NEEDS YOU` block (stop-check); an orchestrator adds its id when it claims an epic and removes it at close-out |
| `handover` | `{"restart_prompt_at": 0.5, "fresh_session_at": 0.7}` | handover rules |
| `claim_live_hours` | `2` | pr-owner, issue-claim |
| `overnight_pause` | `{"enabled": true}` | the overnight pause: no merges, deploys, spend or check-ins until resumed |
| `merge` | `{"auto_merge": true, "codeowners_wait": true, "no_review": false, "draft_prs": true}` | merge rules |
| `claim_branch_pattern` | `"agent/issue-{n}"` | sub-session rule: branch name for an issue |
| `bash_guards`, `background_timeout_minutes` | `{"github_poll": true, …}`, `60` | `hooks/bash_guards.py` |
| `agent_git_identity` | `{"name": "Claude", "email": "<address>"}` | session_start: git author through `CLAUDE_ENV_FILE` |
| `decision_records` | `{"formatter": "node scripts/fmt.mjs", "inbox_check": null}` | sub-session and desk rules |
| `time_label`, `reply_format` | `"MT"`, `{"check_time_label": true, "check_issue_links": false}` | clock line; `hooks/reply_format.py` |
| `stop_check` | `{"fetch": true, "signature_check": false}` | `hooks/stop_check.py` |
| `ranking` | `{"command": "node scripts/rank.mjs", "file": null}` | the `whats-next` skill |
| `label_vocabulary` | `".claude/labels.json"` | `hooks/label_guard.py` |
| `dedup` | `{"near_duplicates": true, "pr_file_overlap": true, "similarity": 0.6}` | `hooks/dedup_check.py` |
| `disabled_hooks` | `["issue_search_first", "stop_check"]` | hooks switched off because the project runs its own for that job |
| `session_start_lines` | `["Before pushing run: npm test"]` | project lines printed at session start |

## What the plugin does not do

It sends no telemetry and logs no skill or subagent use: no hook writes anything outside the project and GitHub. A
project that wants such logs adds its own hooks.

## Lessons baked in

Each is a rule in `rules/` and, where a check can hold it, a hook or test:

1. Sub-sessions never ask the owner directly; they send the need to their orchestrator (rule; stop-check warns on a
   `⏸ NEEDS YOU` block in a sub-session).
2. The conductor runs no commands; the desk does (rule; a PreToolUse hook refuses Bash in a session whose id is
   `conductor_session`).
3. Never work around a permission refusal: stop and report it (rule).
4. Ratchet checks compare with the merge base, not with `main`'s tip (rule for checks the project writes).
5. Times come from the clock, never estimated: the clock line on every prompt.
