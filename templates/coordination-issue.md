<!--
  Conductor template: the body of the coordination issue /conductor-setup files in {{repo}}. The issue number
  becomes {{coordination_issue}} in .claude/conductor.json. Title: "Coordination: who runs what".
-->
This issue is the project's coordination board for its Claude Code sessions. {{owner_name}} reads it; sessions write to it.

## How the sessions fit together

- **The conductor** is the one session at the root of the tree. It routes, decides and relays; it runs no commands and does no work itself.
- **The desk** is a sub-session of the conductor. It does the conductor's upkeep: the hourly checks, the inbox, the roster below.
- **Orchestrators**, one per epic, plan the epic and start its sub-sessions. They report to the conductor in 5 lines or fewer, with details on the epic's issue.
- **Sub-sessions** do the work, one pull request each. They never ask {{owner_name}} directly: they send the need to their orchestrator.

## Where {{owner_name}} answers

The decisions inbox: {{inbox_url}}. Decisions are recorded as `{{decisions_dir}}/D<issue>.md`.

## Roster

Each session that starts or hands over adds a comment here: `<!-- session-roster role=<conductor|desk|orchestrator> session=<id> -->`, its epic and a one-line summary. The newest comment per role is the live one.

## Restart prompt

The conductor posts its restart prompt as a comment here at {{handover.restart_prompt_at}} of its context and starts a fresh conductor at {{handover.fresh_session_at}}. The prompt comes from the plugin's `templates/restart-prompt.md`.
