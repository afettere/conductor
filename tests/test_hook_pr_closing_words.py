import unittest
from test_hook_support import HookCase, denied


def write(body, title="x"):
    return {"tool_name": "mcp__github__create_pull_request", "tool_input": {"title": title, "body": body}}


class ClosingWords(HookCase):
    def refused(self, body):
        code, out, _ = self.run_hook("pr_closing_words.py", write(body))
        self.assertEqual(code, 0)
        return denied(out), out

    def test_the_sentence_that_closed_an_issue_by_mistake(self):
        no, out = self.refused("> **Part 1 of #404**. It does not close #404: part 2 waits on the next release.")
        self.assertTrue(no)
        self.assertIn('GitHub reads \\"close #404\\" as closing #404', out)
        self.assertIn("leaves #404 open", out)

    def test_other_negated_closing_words(self):
        for text in ("This won't fix #12.", "Never resolves owner/repo#9", "It no longer closes: #3", "Without this it closed #5"):
            self.assertTrue(self.refused(text)[0], text)

    def test_plain_closing_words_and_other_sentences_pass(self):
        for text in ("Closes #447. The components.", "This is not the last step.\nFixes #12",
                     "Part of #404; leaves #404 open. Not closing anything.", "Part of #400. This doesn't close the issue.",
                     "## What changed\n\nAdds the bridge.\n\nCloses #399\n"):
            self.assertFalse(self.refused(text)[0], text)

    def test_code_and_quotes_are_refused_but_the_plain_line_passes(self):
        self.assertTrue(self.refused("The old wording was `fixes #12`, which we dropped.")[0])
        self.assertTrue(self.refused("The reviewer wrote:\n\n> this fixes #12\n\nand it was right.")[0])
        self.assertTrue(self.refused("```\ncloses #4\n```\nCloses #5")[0])
        self.assertFalse(self.refused("```\nplain code\n```\nCloses #5")[0])

    def test_close_of_and_fixed_price_name_no_issue(self):
        self.assertFalse(self.refused("the close of #4; a fixed price of 5")[0])

    def test_title_is_read_too_and_edits_and_shell_commands(self):
        _, out, _ = self.run_hook("pr_closing_words.py", write("fine", title="does not close #7"))
        self.assertTrue(denied(out))
        _, out, _ = self.run_hook("pr_closing_words.py", {"tool_name": "mcp__github__update_pull_request", "tool_input": {"body": "never fixes #1"}})
        self.assertTrue(denied(out))
        cmd = "gh pr " + "create --body 'does not close #9'"
        _, out, _ = self.run_hook("pr_closing_words.py", {"tool_name": "Bash", "tool_input": {"command": cmd}})
        self.assertTrue(denied(out))

    def test_gh_api_writes_of_a_pull_request_are_read_too(self):
        bad = "never fixes #4"
        for cmd in (f"gh api repos/o/r/pulls -f title=x -f body='{bad}' -f head=h -f base=main",
                    f"gh api -X PATCH repos/o/r/pulls/12 -f body='{bad}'",
                    f"gh api repos/o/r/pulls/12 --method PATCH -F body=@- <<< '{bad}'"):
            _, out, _ = self.run_hook("pr_closing_words.py", {"tool_name": "Bash", "tool_input": {"command": cmd}})
            self.assertTrue(denied(out), cmd)
        for cmd in ("gh api repos/o/r/pulls/12/comments -f body='never fixes #4'", "gh api repos/o/r/pulls/12",
                    "gh api repos/o/r/pulls -f title=x -f body='Closes #4' -f head=h -f base=main",
                    "gh api -X GET repos/o/r/pulls"):
            self.assertEqual(self.run_hook("pr_closing_words.py", {"tool_name": "Bash", "tool_input": {"command": cmd}}), (0, "", ""), cmd)

    def test_calls_that_write_no_pull_request_are_left_alone(self):
        for ev in ({"tool_name": "Bash", "tool_input": {"command": "ls"}},
                   {"tool_name": "mcp__github__issue_write", "tool_input": {"body": "does not close #1"}},
                   {"tool_name": "mcp__github__update_pull_request", "tool_input": {"draft": False}}):
            self.assertEqual(self.run_hook("pr_closing_words.py", ev), (0, "", ""))

    def test_unreadable_input_holds_nothing(self):
        self.assertEqual(self.run_raw("pr_closing_words.py", "garbage"), (0, "", ""))


if __name__ == "__main__":
    unittest.main()
