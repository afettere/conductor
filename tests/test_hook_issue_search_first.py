import json, os, unittest
from test_hook_support import HookCase, denied

FILE = {"name": "mcp__github__issue_write", "input": {"method": "create", "title": "Night permit"}}
SEARCH = {"name": "Bash", "input": {"command": "gh api -X GET search/issues -f q='repo:o/r night permit'"}}
GH_FILE = {"name": "Bash", "input": {"command": 'gh issue create --title "Night permit" --body-file /tmp/body.md'}}


def use(c, id=None):
    x = {"type": "tool_use", "name": c["name"], "input": c["input"]}
    if id:
        x["id"] = id
    return json.dumps({"type": "assistant", "message": {"content": [x]}})


def result(id, text, error=False):
    x = {"type": "tool_result", "tool_use_id": id, "content": [{"type": "text", "text": text}]}
    if error:
        x["is_error"] = True
    return json.dumps({"type": "user", "message": {"content": [x]}})


class IssueSearchFirst(HookCase):
    def ask(self, call, lines, use_id=None, transcript=True):
        path = os.path.join(self.dir.name, "t.jsonl")
        with open(path, "w") as f:
            f.write("\n".join(lines))
        event = {"tool_name": call["name"], "tool_input": call["input"], "transcript_path": path if transcript else "/nonexistent"}
        if use_id:
            event["tool_use_id"] = use_id
        code, out, _ = self.run_hook("issue_search_first.py", event)
        self.assertEqual(code, 0)
        return out

    def test_filing_with_no_search_is_refused_with_the_repo_in_the_hint(self):
        self.settings(repo="o/r")
        out = self.ask(FILE, [])
        self.assertTrue(denied(out))
        self.assertIn("repo:o/r", out)

    def test_a_second_issue_needs_its_own_search(self):
        self.assertTrue(denied(self.ask(FILE, [use(SEARCH, "s"), use(FILE, "f"), result("f", '{"number": 640}')])))
        self.assertEqual(self.ask(FILE, [use(SEARCH, "s"), use(FILE, "f"), result("f", '{"number": 640}'), use(SEARCH, "s2")]), "")

    def test_filing_after_a_search_runs_and_other_calls_are_left_alone(self):
        self.assertEqual(self.ask(FILE, [use(SEARCH)]), "")
        self.assertEqual(self.ask({"name": "Bash", "input": {"command": "ls"}}, []), "")

    def test_the_pending_call_in_the_transcript_is_dropped_by_id(self):
        self.assertEqual(self.ask(FILE, [use(SEARCH, "s"), use(FILE, "now")], use_id="now"), "")
        self.assertTrue(denied(self.ask(FILE, [use(SEARCH, "s"), use(FILE, "before"), use(FILE, "now")], use_id="now")))

    def test_a_refused_filing_filed_nothing(self):
        self.assertEqual(self.ask(FILE, [use(SEARCH, "s1"), use(FILE, "f1"), result("f1", "refused", True)]), "")

    def test_a_shell_filing_counts_only_when_its_output_shows_the_issue(self):
        url = "https://github.com/o/r/issues/640"
        self.assertTrue(denied(self.ask(FILE, [use(SEARCH, "s"), use(GH_FILE, "f"), result("f", url)])))
        self.assertEqual(self.ask(FILE, [use(SEARCH, "s"), use(GH_FILE, "f"), result("f", "no such file")]), "")

    def test_a_result_that_cannot_be_matched_still_counts_as_filed(self):
        self.assertTrue(denied(self.ask(FILE, [use(SEARCH, "s"), use(FILE, "f"), result("other", "ok", True)])))
        self.assertTrue(denied(self.ask(FILE, [use(SEARCH), use(FILE)])))

    def test_unreadable_transcript_says_so_and_lets_the_call_run(self):
        out = self.ask(FILE, [], transcript=False)
        self.assertFalse(denied(out))
        self.assertIn("skipped", json.loads(out)["systemMessage"])

    def test_other_ways_to_file_and_to_search(self):
        for c in ({"name": "mcp__github__create_issue", "input": {}},
                  {"name": "Bash", "input": {"command": "gh api repos/o/r/issues -f title='x'"}},
                  GH_FILE):
            self.assertTrue(denied(self.ask(c, [])), c)
        self.assertEqual(self.ask({"name": "Bash", "input": {"command": "gh api repos/o/r/issues/12"}}, []), "")
        for s in ({"name": "mcp__github__list_issues", "input": {}}, {"name": "Bash", "input": {"command": "gh issue list"}}):
            self.assertEqual(self.ask(FILE, [use(s)]), "")
        self.assertEqual(self.ask({"name": "mcp__github__issue_write", "input": {"method": "update"}}, []), "")

    def test_transcript_lines_that_are_not_json_are_skipped(self):
        self.assertEqual(self.ask(FILE, [use(SEARCH), "not json"]), "")


if __name__ == "__main__":
    unittest.main()
