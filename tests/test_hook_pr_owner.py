import sys, unittest
from datetime import datetime, timedelta, timezone
from test_hook_support import HookCase, HOOKS, A, B

sys.path.insert(0, HOOKS)
import pr_owner  # noqa: E402


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


NOW = datetime.now(timezone.utc)


class Holder(unittest.TestCase):
    """The pure logic, on fixed examples (from the original self-test)."""

    def setUp(self):
        pr_owner.configure({"repo": "o/r", "claim_live_hours": 2})
        self.t = lambda h, m=0: f"2026-11-28T{h:02d}:{m:02d}:00Z"
        self.commits = [{"message": f"Start\n\nClaude-Session: https://claude.ai/code/session_{A}", "date": self.t(10)}]
        self.now = pr_owner.when(self.t(11))

    def test_opener_holds_by_first_commit(self):
        h = pr_owner.holder([], self.commits, self.now)
        self.assertEqual((h["session"], h["live"], h["minutes_idle"]), (A, True, 60))

    def test_newest_claim_beats_the_opener_and_prefixes_are_one_id(self):
        claim = [{"body": f"<!-- pr-owner session=session_{B} -->", "created_at": self.t(10, 30)}]
        self.assertEqual(pr_owner.holder(claim, self.commits, self.now)["session"], B)
        back = claim + [{"body": f"<!-- pr-owner session=cse_{A} -->", "created_at": self.t(10, 45)}]
        self.assertEqual(pr_owner.holder(back, self.commits, self.now)["session"], A)

    def test_refusal_names_the_holder_and_the_holder_itself_passes(self):
        h = pr_owner.holder([], self.commits, self.now)
        self.assertIn("send it a message instead", pr_owner.refusal(7, h, f"cse_{B}").lower())
        self.assertIsNone(pr_owner.refusal(7, h, f"cse_{A}"))

    def test_not_live_after_the_configured_hours(self):
        late = pr_owner.when(self.t(12, 1))
        self.assertIsNone(pr_owner.refusal(7, pr_owner.holder([], self.commits, late), B))
        pr_owner.configure({"repo": "o/r", "claim_live_hours": 4})
        self.assertTrue(pr_owner.holder([], self.commits, late)["live"])
        self.assertIn("4 hours", pr_owner.refusal(7, pr_owner.holder([], self.commits, late), B))

    def test_a_comment_signed_by_the_holder_keeps_it_live_but_a_bare_id_does_not(self):
        signed = [{"body": f"done, https://claude.ai/code/session_{A}", "created_at": self.t(11, 50)}]
        self.assertTrue(pr_owner.holder(signed, self.commits, pr_owner.when(self.t(13)))["live"])
        old = {"body": f"<!-- pr-owner session={A} -->", "created_at": self.t(6)}
        quoted = [old, {"body": f"it said session_{A}", "created_at": self.t(10, 59)}]
        self.assertFalse(pr_owner.holder(quoted, [], self.now)["live"])

    def test_nobody_holds_a_pull_request_with_no_trailers(self):
        self.assertIsNone(pr_owner.holder([], [], self.now))

    def test_targets_of_tool_calls(self):
        on = lambda b: (lambda d: b)
        bash = lambda c, b="claude/z": pr_owner.target("Bash", {"command": c}, on(b))
        self.assertEqual(bash("git push -u origin claude/x", "main"), ("branch", "claude/x"))
        self.assertEqual(bash("cd g && git push origin HEAD:refs/heads/claude/y"), ("branch", "claude/y"))
        self.assertEqual(bash("git push"), ("branch", "claude/z"))
        for c in ("git -C sub push origin claude/x", "git push -o ci.skip origin claude/x", "(git push origin claude/x)",
                  "echo hi\ngit push origin claude/x"):
            self.assertEqual(bash(c), ("branch", "claude/x"), c)
        for c in ("git status", 'git commit -m "a && git push origin claude/x"', "echo git push origin claude/x",
                  "cat <<EOF\ngit push origin claude/x\nEOF", "git stash push -m wip"):
            self.assertIsNone(bash(c), c)
        self.assertEqual(bash("gh pr merge 7 --auto --squash"), ("pr", 7))
        self.assertEqual(bash("gh api -X DELETE repos/o/r/pulls/12/ccr/auto_merge"), ("pr", 12))
        self.assertEqual(pr_owner.target("mcp__github__enable_pr_auto_merge", {"pullNumber": 9}, on(None)), ("pr", 9))
        self.assertIsNone(pr_owner.target("mcp__github__enable_pr_auto_merge", {"pullNumber": "x"}, on(None)))
        self.assertEqual(pr_owner.target("mcp__github__push_files", {"branch": "w"}, on(None)), ("branch", "w"))
        claim = lambda body, **kw: pr_owner.target("mcp__github__add_issue_comment", {"issue_number": 3, "body": body, **kw}, on(None))
        self.assertEqual(claim(f"<!-- pr-owner session={B} -->"), ("claim", 3))
        self.assertIsNone(claim("plain comment"))
        self.assertIsNone(claim(f"<!-- pr-owner session={B} -->", owner="other", repo="x"))

    def test_prompt_references(self):
        self.assertEqual(pr_owner.REF.findall("Build #399, not PR#5 or a/b#7 or ##8; see #1187."), ["399", "1187"])
        held = lambda n: ({"state": "open", "title": "T"}, [{"body": f"<!-- pr-owner session={A} -->", "created_at": self.t(10)}], [])
        self.assertTrue(pr_owner.prompt_notes("Build #399", B, held, self.now)[1].startswith(f"- issue #399 (T) is held by session_{A}"))
        self.assertEqual(pr_owner.prompt_notes("Build #399", A, held, self.now), [])
        self.assertEqual(pr_owner.prompt_notes("Build #399", B, lambda n: None, self.now), [])
        self.assertEqual(pr_owner.prompt_notes("Build #399", B, lambda n: ({"state": "closed"}, *held(n)[1:]), self.now), [])
        many = "Context: " + " ".join(f"#{i}" for i in range(1, 13)) + ". Now build #399."
        self.assertTrue(pr_owner.prompt_notes(many, B, lambda n: held(n) if n == 399 else None, self.now))


class PrOwnerHook(HookCase):
    """The hook as Claude Code runs it, with a fake `gh` serving a pull request held by session A."""

    def setUp(self):
        super().setUp()
        self.settings(repo="o/r")
        self.gh_fixture("repos/o/r/pulls?state=open&head=o:claude/x", [{"number": 7}])
        self.gh_fixture("repos/o/r/issues/7", {"state": "open", "title": "T", "pull_request": {}})
        self.gh_fixture("repos/o/r/issues/7/comments", [{"body": f"<!-- pr-owner session=session_{A} -->", "created_at": iso(NOW - timedelta(minutes=20))}])
        self.gh_fixture("repos/o/r/pulls/7/commits", [])
        self.push = {"tool_name": "Bash", "tool_input": {"command": "git push origin claude/x"}}

    def test_another_session_pushing_to_a_held_branch_is_refused(self):
        code, _, err = self.run_hook("pr_owner.py", self.push, session="cse_" + B)
        self.assertEqual(code, 2)
        self.assertIn(f"session_{A}", err)
        self.assertIn("send_message", err)

    def test_the_holder_itself_may_push(self):
        self.assertEqual(self.run_hook("pr_owner.py", self.push, session="cse_" + A), (0, "", ""))

    def test_auto_merge_changes_and_claims_are_held_too(self):
        enable = {"tool_name": "mcp__github__enable_pr_auto_merge", "tool_input": {"pullNumber": 7}}
        self.assertEqual(self.run_hook("pr_owner.py", enable, session=B)[0], 2)
        claim = {"tool_name": "mcp__github__add_issue_comment",
                 "tool_input": {"issue_number": 7, "body": f"<!-- pr-owner session={B} -->"}}
        self.assertEqual(self.run_hook("pr_owner.py", claim, session=B)[0], 2)

    def test_an_idle_holder_lets_another_session_in_and_the_setting_changes_that(self):
        self.gh_fixture("repos/o/r/issues/7/comments", [{"body": f"<!-- pr-owner session=session_{A} -->", "created_at": iso(NOW - timedelta(hours=3))}])
        self.assertEqual(self.run_hook("pr_owner.py", self.push, session=B)[0], 0)
        self.settings(repo="o/r", claim_live_hours=6)
        self.assertEqual(self.run_hook("pr_owner.py", self.push, session=B)[0], 2)

    def test_fails_open_without_a_session_id_repo_github_or_a_matching_call(self):
        self.assertEqual(self.run_hook("pr_owner.py", self.push), (0, "", ""))
        self.assertEqual(self.run_hook("pr_owner.py", {"tool_name": "Bash", "tool_input": {"command": "ls"}}, session=B), (0, "", ""))
        self.assertEqual(self.run_hook("pr_owner.py", {"tool_name": "Bash", "tool_input": {"command": "git push origin claude/other"}}, session=B), (0, "", ""))
        self.settings()  # no repo
        self.assertEqual(self.run_hook("pr_owner.py", self.push, session=B), (0, "", ""))
        self.assertEqual(self.run_raw("pr_owner.py", "garbage"), (0, "", ""))


if __name__ == "__main__":
    unittest.main()
