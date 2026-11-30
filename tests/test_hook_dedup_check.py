import os, subprocess, unittest
from test_hook_support import HookCase, denied

ISSUES = [{"number": 7, "title": "Night parking permit fails on renewal"},
          {"number": 8, "title": "Unrelated export problem"},
          {"number": 9, "title": "Night parking permit renewal", "pull_request": {}}]


class DedupCheck(HookCase):
    def setUp(self):
        super().setUp()
        self.settings(repo="o/r")
        self.gh_fixture("repos/o/r/issues?state=open", ISSUES)

    def file(self, title, extra=None):
        ev = {"tool_name": "mcp__github__issue_write", "tool_input": {"method": "create", "title": title}}
        return self.run_hook("dedup_check.py", ev, extra_env=extra)

    def test_a_resembling_open_issue_is_listed_once_then_the_repeat_goes_through(self):
        code, out, _ = self.file("Night parking permit renewal fails")
        self.assertEqual(code, 0)
        self.assertTrue(denied(out))
        self.assertIn("#7 Night parking permit fails on renewal", out)
        self.assertNotIn("#9", out)  # a pull request is not an issue
        self.assertEqual(self.file("Night parking permit renewal fails"), (0, "", ""))

    def test_an_unrelated_title_and_the_shell_path(self):
        self.assertEqual(self.file("Totally different thing here"), (0, "", ""))
        ev = {"tool_name": "Bash", "tool_input": {"command": 'gh issue create --title "Night parking permit renewal fails" --body x'}}
        self.assertTrue(denied(self.run_hook("dedup_check.py", ev)[1]))
        ev = {"tool_name": "Bash", "tool_input": {"command": "gh api repos/o/r/issues -f title='Night parking permit renewal broken'"}}
        self.assertTrue(denied(self.run_hook("dedup_check.py", ev)[1]))

    def test_threshold_and_switches(self):
        title = "Night parking permit export crash"  # 3 of its 5 words are shared: 0.6
        self.settings(repo="o/r", dedup={"similarity": 0.7})
        self.assertEqual(self.file(title), (0, "", ""))
        self.settings(repo="o/r")
        self.assertTrue(denied(self.file(title)[1]))
        self.settings(repo="o/r", dedup={"near_duplicates": False})
        self.assertEqual(self.file("Night parking permit fails on renewal"), (0, "", ""))

    def test_no_repo_no_gh_data_or_garbage_lets_the_call_through(self):
        self.settings(label_vocabulary=None)
        self.assertEqual(self.file("Night parking permit fails on renewal"), (0, "", ""))
        self.settings(repo="o/r")
        os.remove(os.path.join(self.fixtures, "repos_o_r_issues_state_open.json"))
        self.assertEqual(self.file("Night parking permit fails on renewal"), (0, "", ""))
        self.assertEqual(self.run_raw("dedup_check.py", "junk")[:2], (0, ""))

    # --- pull requests that touch the same files ---
    def git(self, *a):
        subprocess.run(["git", "-C", self.project, *a], check=True, capture_output=True,
                       env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@x", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@x"})

    def branch_with(self, *files):
        self.git("init", "-q", "-b", "main")
        with open(os.path.join(self.project, ".git", "info", "exclude"), "a") as f:
            f.write(".claude/\n")
        self.git("-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", "base")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("checkout", "-q", "-b", "mine")
        for name in files:
            with open(os.path.join(self.project, name), "w") as fh:
                fh.write(name)
            self.git("add", name)
        self.git("-c", "commit.gpgsign=false", "commit", "-q", "-m", "work")

    def open_pr(self):
        return {"tool_name": "Bash", "tool_input": {"command": "gh pr create --title x --body y"}}

    def test_a_pull_request_touching_the_same_files_is_listed_once(self):
        self.branch_with("a.txt", "b.txt")
        self.gh_fixture("repos/o/r/pulls?state=open", [{"number": 3, "title": "Other", "head": {"ref": "theirs"}},
                                                         {"number": 4, "title": "Mine already", "head": {"ref": "mine"}}])
        self.gh_fixture("repos/o/r/pulls/3/files", [{"filename": "a.txt"}, {"filename": "z.txt"}])
        self.gh_fixture("repos/o/r/pulls/4/files", [{"filename": "b.txt"}])
        code, out, _ = self.run_hook("dedup_check.py", self.open_pr())
        self.assertTrue(denied(out))
        self.assertIn("#3 Other: a.txt", out)
        self.assertNotIn("#4", out)
        self.assertEqual(self.run_hook("dedup_check.py", self.open_pr()), (0, "", ""))

    def test_no_overlap_or_switch_off_passes(self):
        self.branch_with("a.txt")
        self.gh_fixture("repos/o/r/pulls?state=open", [{"number": 3, "title": "Other", "head": {"ref": "theirs"}}])
        self.gh_fixture("repos/o/r/pulls/3/files", [{"filename": "z.txt"}])
        self.assertEqual(self.run_hook("dedup_check.py", self.open_pr()), (0, "", ""))
        self.gh_fixture("repos/o/r/pulls/3/files", [{"filename": "a.txt"}])
        self.settings(repo="o/r", dedup={"pr_file_overlap": False})
        self.assertEqual(self.run_hook("dedup_check.py", self.open_pr()), (0, "", ""))

    def test_settings_validation(self):
        for bad in ({"similarity": 0}, {"similarity": 2}, {"near_duplicates": "yes"}, {"x": 1}):
            self.settings(dedup=bad)
            _, out, _ = self.run_hook("session_start.py", {})
            self.assertIn("dedup", out, bad)


if __name__ == "__main__":
    unittest.main()
