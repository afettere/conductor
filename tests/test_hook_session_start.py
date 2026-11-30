import unittest
from test_hook_support import HookCase


class SessionStart(HookCase):
    def test_project_lines_are_printed(self):
        self.settings(session_start_lines=["Before pushing run: npm test", "Second line"])
        code, out, _ = self.run_hook("session_start.py", {"hook_event_name": "SessionStart"})
        self.assertEqual((code, out.splitlines()), (0, ["Before pushing run: npm test", "Second line"]))

    def test_no_settings_file_points_to_setup_once(self):
        _, first, _ = self.run_hook("session_start.py", {})
        _, second, _ = self.run_hook("session_start.py", {})
        self.assertIn("/conductor-setup", first)
        self.assertEqual(second, "")

    def test_problems_in_the_file_are_reported(self):
        self.settings(claim_live_hours="two")
        _, out, _ = self.run_hook("session_start.py", {})
        self.assertIn("claim_live_hours", out)


if __name__ == "__main__":
    unittest.main()
