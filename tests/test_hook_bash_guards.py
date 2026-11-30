import json, os, unittest
from test_hook_support import HookCase, denied

ADDR = "agent" + "@" + "host.test"


def bash(cmd, **kw):
    return {"tool_name": "Bash", "tool_input": {"command": cmd, **kw}}


class BashGuards(HookCase):
    def setUp(self):
        super().setUp()
        self.settings(repo="a/b")

    def verdict(self, cmd, **kw):
        code, out, _ = self.run_hook("bash_guards.py", bash(cmd, **kw))
        self.assertEqual(code, 0)
        return out

    def refused(self, cmd):
        return denied(self.verdict(cmd))

    def test_github_poll_loop_without_visible_refusal_is_refused(self):
        self.assertTrue(self.refused("until curl -s https://api.github.com/repos/a/b/actions/runs/1 | grep done; do sleep 5; done"))
        self.assertTrue(self.refused("while true; do curl -s https://api.github.com/x; sleep 9; done"))

    def test_github_poll_with_fail_or_http_code_or_no_wait_passes(self):
        for c in ("until curl -sf https://api.github.com/x; do sleep 5; done",
                  "while true; do curl -s -w '%{http_code}' https://api.github.com/x; sleep 5; done",
                  "curl -s https://api.github.com/x",
                  "echo 'sleep then api.github.com'",
                  "sleep 5; curl https://example.com"):
            self.assertFalse(self.refused(c), c)

    def test_pgrep_full_pattern_that_matches_itself_is_refused(self):
        self.assertTrue(self.refused("pgrep -f 'npm run verify'"))
        self.assertTrue(self.refused("while pkill -f vite; do sleep 1; done"))
        self.assertTrue(self.refused("x=$(pgrep -af 'npm run')"))

    def test_anchored_or_escaped_or_plain_pgrep_passes(self):
        for c in ("pgrep -f '^npm run verify'", "pgrep -f '[n]pm run verify'", "pgrep node", "pgrep -F /tmp/x.pid",
                  "echo \"pgrep -f foo is bad\"", "pgrep -u 0 -f '^sleep'"):
            self.assertFalse(self.refused(c), c)

    def test_secret_file_writes_are_refused(self):
        for c in ("echo X=1 > .env", "echo X=1 >> apps/web/.env.local", "cat k | tee server.pem", "cp a.txt .env",
                  "dd if=/dev/null of=.env", "truncate -s 0 id_rsa", "sed -i 's/a/b/' .env.production", "echo x>.env"):
            self.assertTrue(self.refused(c), c)

    def test_secret_file_reads_templates_and_other_files_pass(self):
        for c in ("cat .env", "cp .env backup.txt", "echo X=1 > .env.example", "echo hi > notes.txt", "grep KEY .env | wc -l",
                  "cp a .env.sample", "echo 'write > .env' | cat"):
            self.assertFalse(self.refused(c), c)

    def test_background_command_with_no_timeout_gets_one(self):
        out = json.loads(self.verdict("npm run verify", run_in_background=True))
        self.assertEqual(out["hookSpecificOutput"]["updatedInput"]["timeout"], 3600000)
        self.assertEqual(out["hookSpecificOutput"]["updatedInput"]["command"], "npm run verify")
        self.settings(repo="a/b", background_timeout_minutes=90)
        out = json.loads(self.verdict("npm run verify", run_in_background=True))
        self.assertEqual(out["hookSpecificOutput"]["updatedInput"]["timeout"], 5400000)

    def test_background_with_a_timeout_or_foreground_is_left_alone(self):
        self.assertEqual(self.verdict("x", run_in_background=True, timeout=1000), "")
        self.assertEqual(self.verdict("x"), "")
        self.assertEqual(self.verdict("x", run_in_background=False), "")

    def test_each_guard_switches_off(self):
        for guard, cmd in (("secret_file_write", "echo X > .env"), ("pgrep_self_match", "pgrep -f foo"),
                           ("github_poll", "while true; do curl https://api.github.com/x; sleep 1; done")):
            self.settings(bash_guards={guard: False})
            self.assertEqual(self.verdict(cmd), "", guard)
        self.settings(bash_guards={"background_timeout": False})
        self.assertEqual(self.verdict("x", run_in_background=True), "")

    def test_idle_without_settings_and_other_tools_and_garbage(self):
        os.remove(os.path.join(self.project, ".claude", "conductor.json"))
        self.assertEqual(self.verdict("echo X > .env"), "")
        self.settings(repo="a/b")
        code, out, _ = self.run_hook("bash_guards.py", {"tool_name": "Edit", "tool_input": {"command": "echo X > .env"}})
        self.assertEqual((code, out), (0, ""))
        self.assertEqual(self.run_raw("bash_guards.py", "not json")[:2], (0, ""))
        self.assertEqual(self.verdict("echo 'unterminated > notes.txt"), "")


class GitIdentity(HookCase):
    def test_identity_is_written_to_the_session_env_file(self):
        self.settings(agent_git_identity={"name": "Agent X", "email": ADDR})
        envfile = os.path.join(self.dir.name, "envfile")
        code, out, _ = self.run_hook("session_start.py", {}, extra_env={"CLAUDE_ENV_FILE": envfile})
        text = open(envfile).read()
        self.assertIn("export GIT_AUTHOR_NAME='Agent X'", text)
        self.assertIn("export GIT_COMMITTER_EMAIL=" + ADDR, text)
        self.assertIn(ADDR, out)

    def test_without_an_env_file_it_says_what_to_do_and_off_does_nothing(self):
        self.settings(agent_git_identity={"name": "A", "email": ADDR})
        _, out, _ = self.run_hook("session_start.py", {})
        self.assertIn("no environment file", out)
        self.settings(agent_git_identity=None)
        _, out, _ = self.run_hook("session_start.py", {})
        self.assertEqual(out, "")

    def test_bad_identity_is_reported(self):
        self.settings(agent_git_identity={"name": "A"})
        _, out, _ = self.run_hook("session_start.py", {})
        self.assertIn("agent_git_identity", out)


if __name__ == "__main__":
    unittest.main()
