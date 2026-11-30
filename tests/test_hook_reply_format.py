import json, os, unittest
from test_hook_support import HookCase


class ReplyFormat(HookCase):
    def say(self, text, **settings):
        self.settings(repo="o/r", **settings)
        path = os.path.join(self.dir.name, "t.jsonl")
        with open(path, "w") as f:
            f.write(json.dumps({"message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}) + "\n")
        return self.run_hook("reply_format.py", {"hook_event_name": "Stop", "transcript_path": path})

    def test_a_time_without_the_label_is_blocked(self):
        code, _, err = self.say("Merged at 2:44 PM.", time_label="MT")
        self.assertEqual(code, 2)
        self.assertIn("2:44 PM", err)
        self.assertIn("<time> MT", err)

    def test_labelled_times_pass(self):
        for t in ("Merged at 2:44 PM MT.", "At 14:05 MT and 9:00 AM MT", "from 9:00 MT"):
            self.assertEqual(self.say(t, time_label="MT")[0], 0, t)

    def test_times_in_code_links_urls_and_stamps_are_not_read(self):
        text = "Run `date +%H:%M 12:30` then see [at 3:15 PM](http://x/3:15) and https://x/10:20 and 2026-11-30T16:20:00Z\n```\n11:11 PM\n```"
        self.assertEqual(self.say(text, time_label="MT")[0], 0)

    def test_no_label_set_means_no_time_check(self):
        self.assertEqual(self.say("At 2:44 PM")[0], 0)
        self.assertEqual(self.say("At 2:44 PM", time_label="MT", reply_format={"check_time_label": False})[0], 0)

    def test_unlinked_issue_refs_are_blocked_only_when_on(self):
        self.assertEqual(self.say("See #123.")[0], 0)
        code, _, err = self.say("See #123 and #45.", reply_format={"check_issue_links": True})
        self.assertEqual(code, 2)
        self.assertIn("#123", err)
        self.assertIn("https://github.com/o/r/issues/N", err)

    def test_linked_refs_and_lookalikes_pass(self):
        text = "See [#123](https://github.com/o/r/issues/123), o/r#9, `#5`, &#35; and color #fff."
        self.assertEqual(self.say(text, reply_format={"check_issue_links": True})[0], 0)

    def test_never_blocks_twice_and_idles_without_settings_or_text(self):
        self.settings(time_label="MT")
        path = os.path.join(self.dir.name, "t.jsonl")
        open(path, "w").write(json.dumps({"message": {"role": "assistant", "content": [{"type": "text", "text": "at 2:44 PM"}]}}) + "\n")
        self.assertEqual(self.run_hook("reply_format.py", {"stop_hook_active": True, "transcript_path": path})[0], 0)
        os.remove(os.path.join(self.project, ".claude", "conductor.json"))
        self.assertEqual(self.run_hook("reply_format.py", {"transcript_path": path})[0], 0)
        self.settings(time_label="MT")
        self.assertEqual(self.run_hook("reply_format.py", {"transcript_path": "/nonexistent"})[0], 0)

    def test_settings_validation(self):
        self.settings(time_label="Mountain Time", reply_format={"x": True})
        _, out, _ = self.run_hook("session_start.py", {})
        self.assertIn("time_label", out)
        self.assertIn("reply_format", out)


if __name__ == "__main__":
    unittest.main()
