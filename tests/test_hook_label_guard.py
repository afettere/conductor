import json, os, unittest
from test_hook_support import HookCase, denied


class LabelGuard(HookCase):
    def setUp(self):
        super().setUp()
        with open(os.path.join(self.project, ".claude", "labels.json"), "w") as f:
            json.dump({"labels": ["bug", "needs-owner"], "patterns": ["^area:[a-z-]+$"]}, f)
        self.settings(label_vocabulary=".claude/labels.json")

    def bash(self, cmd):
        return self.run_hook("label_guard.py", {"tool_name": "Bash", "tool_input": {"command": cmd}})

    def test_unknown_labels_are_refused_on_every_write_path(self):
        for cmd in ("gh issue create --title x --label bgu", "gh issue edit 5 --add-label bug,wat", "gh pr create -l nope",
                    "gh pr edit 3 --label=nope", "gh label create fresh --color fff",
                    "gh api repos/o/r/issues -f title=x -f 'labels[]=nope'", "gh api repos/o/r/issues/5 -F labels=bug,nope -X PATCH",
                    "gh api repos/o/r/labels -f name=fresh"):
            code, out, _ = self.bash(cmd)
            self.assertEqual(code, 0)
            self.assertTrue(denied(out), cmd)
            self.assertIn("not in the label vocabulary", out)

    def test_listed_pattern_matched_removed_and_unrelated_pass(self):
        for cmd in ("gh issue create --title x --label bug --label needs-owner", "gh issue edit 5 --add-label area:billing",
                    "gh issue edit 5 --remove-label anything", "gh issue list --label whatever", "ls -l bgu",
                    "gh api repos/o/r/issues -f title=x", "git commit -m 'gh issue create --label x'"):
            self.assertEqual(self.bash(cmd), (0, "", ""), cmd)

    def test_github_tools_labels(self):
        ev = lambda labels: {"tool_name": "mcp__github__issue_write", "tool_input": {"method": "create", "labels": labels}}
        self.assertTrue(denied(self.run_hook("label_guard.py", ev(["bug", "zzz"]))[1]))
        self.assertEqual(self.run_hook("label_guard.py", ev(["bug"])), (0, "", ""))

    def test_idle_without_the_setting_or_with_an_unreadable_file(self):
        self.settings(repo="a/b")
        self.assertEqual(self.bash("gh issue create --label nope"), (0, "", ""))
        self.settings(label_vocabulary="missing.json")
        self.assertEqual(self.bash("gh issue create --label nope"), (0, "", ""))
        _, out, _ = self.run_hook("session_start.py", {})
        self.assertIn("missing.json", out)
        self.assertEqual(self.run_raw("label_guard.py", "junk")[:2], (0, ""))


if __name__ == "__main__":
    unittest.main()
