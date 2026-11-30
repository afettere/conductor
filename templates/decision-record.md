# D<issue><letter?>

<!--
  Conductor template: one decision record, saved as {{decisions_dir}}/D<issue>.md (a second decision from the same
  issue is D<issue>b, then c). Angle-bracket parts are filled in by the session that writes the record; a record is
  written only once the owner has answered. Times are read from the clock in {{time_zone}}, never estimated.
-->

- **Decided:** <date and time, {{time_zone}}> (<issue link>, <where {{owner_name}} answered: inbox record id>)
- **Part of the project:** <area>
- **Where it is written:** <issue>; <every document that now says it>

**D<issue> <the decision in one line.>**

1. **What was decided.** <The answer, in plain words, as {{owner_name}} gave it.>
2. **Why.** <The reason {{owner_name}} gave, or the option's stated advantage.>
3. **What it changes.** <Each document, check or rule that now follows it; name them.>

*Not chosen:* <the other options, one line each.>

Replaces <earlier decision, struck through where it is written, never deleted> / Leaves <earlier decision> as it is.

## Inbox record

The record this decision answers, in the inbox page's collection `questions` (one document per request, id
`q-<issue>-<n>`). Sessions add and read records with ArtifactData; {{owner_name}} answers on the page.

| Field | Meaning |
| --- | --- |
| `kind` | `decide`, `review`, `do` or `answer` |
| `question` | the question, standing on its own; the link to look at first comes first |
| `context` | background, small Markdown (headings, lists, code blocks, links) |
| `options` | 3 to 5 of `{key, label, detail, pros[], cons[], recommended}`; the recommended one first |
| `issue`, `issueTitle`, `area`, `askedBy`, `askedAt`, `urgent`, `priority` | where it came from and how it sorts |
| `status` | `open`, then `answered` (set by the page), then `recorded` (set by the session) |
| `answerChoice`, `answerText`, `answerNote`, `answeredAt` | written by the page when {{owner_name}} answers |
| `recordedAs`, `recordedAt`, `recordedIn` | written by the session once this file exists |
