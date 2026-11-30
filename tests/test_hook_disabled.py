"""Settings key `disabled_hooks`: a hook named there lets every call through and says nothing."""
import json, os, subprocess, sys, tempfile, unittest

HOOKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hooks")


def run(hook, settings, event):
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, ".claude"))
        with open(os.path.join(d, ".claude", "conductor.json"), "w") as f:
            json.dump(settings, f)
        env = {**os.environ, "CLAUDE_PROJECT_DIR": d, "CLAUDE_CODE_REMOTE_SESSION_ID": "session_01AAAAAAAAAAAAAAAAAAAAAAAA"}
        return subprocess.run([sys.executable, "-B", os.path.join(HOOKS, hook + ".py")], input=json.dumps(event),
                              capture_output=True, text=True, env=env)


class DisabledHooks(unittest.TestCase):
    BASH = {"tool_name": "Bash", "tool_input": {"command": "ls"}}
    CONDUCTOR = {"conductor_session": "session_01AAAAAAAAAAAAAAAAAAAAAAAA"}

    def test_enabled_hook_still_refuses(self):
        r = run("conductor_no_commands", self.CONDUCTOR, self.BASH)
        self.assertIn('"deny"', r.stdout)

    def test_disabled_hook_lets_the_call_through(self):
        r = run("conductor_no_commands", {**self.CONDUCTOR, "disabled_hooks": ["conductor_no_commands"]}, self.BASH)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_disabling_another_hook_changes_nothing_here(self):
        r = run("conductor_no_commands", {**self.CONDUCTOR, "disabled_hooks": ["stop_check"]}, self.BASH)
        self.assertIn('"deny"', r.stdout)


if __name__ == "__main__":
    unittest.main()
