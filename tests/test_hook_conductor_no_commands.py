import unittest
from test_hook_support import HookCase, A, B, denied

BASH = {"tool_name": "Bash", "tool_input": {"command": "ls"}}


class ConductorNoCommands(HookCase):
    def test_conductor_is_refused_bash(self):
        self.settings(conductor_session="session_" + A)
        code, out, _ = self.run_hook("conductor_no_commands.py", BASH, session="cse_" + A)
        self.assertEqual(code, 0)
        self.assertTrue(denied(out))
        self.assertIn("desk", out)

    def test_other_sessions_run_freely(self):
        self.settings(conductor_session="session_" + A)
        self.assertEqual(self.run_hook("conductor_no_commands.py", BASH, session="cse_" + B), (0, "", ""))

    def test_session_id_may_come_from_the_event(self):
        self.settings(conductor_session=A)
        _, out, _ = self.run_hook("conductor_no_commands.py", {**BASH, "session_id": "session_" + A})
        self.assertTrue(denied(out))

    def test_other_tools_and_unset_conductor_pass(self):
        self.settings(conductor_session="session_" + A)
        self.assertEqual(self.run_hook("conductor_no_commands.py", {"tool_name": "Read", "tool_input": {}}, session=A)[1], "")
        self.settings()
        self.assertEqual(self.run_hook("conductor_no_commands.py", BASH, session=A)[1], "")

    def test_no_settings_file_passes(self):
        self.assertEqual(self.run_hook("conductor_no_commands.py", BASH, session=A), (0, "", ""))


if __name__ == "__main__":
    unittest.main()
