---
description: Set up the Conductor plugin in this project: settings file, coordination issue, decisions inbox, the conductor's hourly check-in and the desk session. Safe to run again.
argument-hint: "[repo owner/name]"
---

# /conductor-setup

Set up the Conductor plugin in the current repository. **Idempotent**: run it again and it finds what exists and makes only
what is missing. Every step names the check it uses first. Nothing is made before that check says it is absent.
Double-brace placeholders in `${CLAUDE_PLUGIN_ROOT}/templates/` are keys of `.claude/conductor.json`; fill them from it.
Times come from `TZ=<time_zone> date`, never estimated. Never retry or work around a refused permission: stop and report it.

Arguments: $ARGUMENTS (an optional `owner/name`; otherwise read it from `git remote get-url origin`).

## 1. The settings file

- **Check:** does `.claude/conductor.json` exist and parse as JSON?
- **If it exists:** read it; ask only for keys that are missing (compare with `${CLAUDE_PLUGIN_ROOT}/config/conductor.example.json`). Never overwrite a value that is set.
- **If not:** ask for the owners (`owners`: each a name, the label that marks items waiting on them, and their page if they have one; for one owner `owner_name` is enough), `time_zone` (IANA name), `repo`, `decisions_dir` (default `docs/decisions`) and any `session_start_lines`; take the rest from the example file's defaults. Write the file. `coordination_issue`, `inbox_url`, `conductor_session` and `desk_session` start as null/placeholder and are filled by steps 2 to 5.

## 2. The coordination issue

- **Check:** `coordination_issue` is a number and the GitHub MCP tool `issue_read` finds it open (`gh issue view <n> --repo <repo>` only where `gh` is allowed beyond search). If it is null, search open and closed issues for the title "Coordination: who runs what" first.
- **Make (only if none found):** file it from `templates/coordination-issue.md` with the placeholders filled. Record its number as `coordination_issue`.

## 3. The decisions inbox page

- **Check:** `inbox_url` is a real artifact link (not `REPLACE_ME`) and the Artifact tool `read` of it succeeds.
- **Make (only if absent):** fill `templates/decisions-inbox.html` ({{owner_name}}, {{time_zone}}, {{repo}}), save it in the scratchpad, publish it with the Artifact tool with capabilities `db` and `user` (load the artifact-capabilities skill first), pin it for the owner, and record the URL as `inbox_url`. Never publish before step 1 is done.

## 4. The decisions folder

- **Check:** `<decisions_dir>/` exists.
- **Make:** create it with a short README saying records are `D<issue>.md` written from `${CLAUDE_PLUGIN_ROOT}/templates/decision-record.md`.

## 5. The conductor's hourly check-in and the desk session

- **Check (conductor check-in):** list scheduled tasks; one named "Conductor hourly check-in" bound to `conductor_session` means it exists. **Make:** create it at hourly cadence, prompt: read context fullness, the inbox and the coordination issue; hand over at the `handover` thresholds.
- **Check (desk):** `desk_session` is set and `get_session` on it succeeds and is not archived. **Make:** create a session named "Conductor's desk" as a child of the conductor, with the brief "do the conductor's upkeep: hourly checks, the inbox, the roster on the coordination issue". Record its id as `desk_session`.
- **Conductor id:** if `conductor_session` is null, it is this session's id (`get_session` with no id); record it.

## 6. Report

Print one table: each step, "found" or "made", and the value recorded. Commit only `.claude/conductor.json` and `<decisions_dir>/README.md`; do not push without being asked.
