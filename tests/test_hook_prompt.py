import json, unittest
from test_hook_support import HookCase, A, B



class Prompt(HookCase):
    def test_clock_line_in_the_configured_zone(self):
        self.settings(time_zone="America/Denver")
        code, out, _ = self.run_hook("prompt.py", {"prompt": "hi"}, extra_env={"KIT_NOW_EPOCH": "1796000000"})
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "Now: Sun 29 Nov 2026, 5:53 PM MST (America/Denver)")

    def test_time_label_replaces_the_zone_abbreviation(self):
        self.settings(time_zone="America/Denver", time_label="MT")
        _, out, _ = self.run_hook("prompt.py", {"prompt": "hi"}, extra_env={"KIT_NOW_EPOCH": "1796000000"})
        self.assertEqual(out.strip(), "Now: Sun 29 Nov 2026, 5:53 PM MT (America/Denver)")

    def test_unknown_zone_falls_back_to_utc(self):
        self.settings(time_zone="Not/AZone")
        _, out, _ = self.run_hook("prompt.py", {"prompt": "hi"}, extra_env={"KIT_NOW_EPOCH": "1796000000"})
        self.assertIn("(UTC)", out)

    def test_no_settings_file_still_prints_a_clock_and_never_blocks(self):
        code, out, _ = self.run_hook("prompt.py", {"prompt": "hi"})
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("Now: "))

    def test_a_held_issue_named_in_the_prompt_adds_a_note(self):
        self.settings(repo="o/r", time_zone="UTC")
        from datetime import datetime, timezone
        recent = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.gh_fixture("repos/o/r/issues/5", {"state": "open", "title": "Build it"})
        self.gh_fixture("repos/o/r/issues/5/comments", [{"body": f"<!-- pr-owner session=session_{A} -->", "created_at": recent}])
        _, out, _ = self.run_hook("prompt.py", {"prompt": "please build #5"}, session="cse_" + B)
        self.assertIn(f"issue #5 (Build it) is held by session_{A}", out)
        _, own, _ = self.run_hook("prompt.py", {"prompt": "please build #5"}, session="cse_" + A)
        self.assertNotIn("held by", own)

    def test_garbage_on_stdin_still_exits_zero(self):
        code, _, _ = self.run_raw("prompt.py", "not json")
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
