import json, os, sys, unittest
from test_hook_support import HookCase, HOOKS

sys.path.insert(0, HOOKS)
from lib import config  # noqa: E402


class Config(HookCase):
    def load(self):
        return config.load({}, {"CLAUDE_PROJECT_DIR": self.project})

    def test_missing_file_gives_defaults_and_found_false(self):
        c = self.load()
        self.assertFalse(c["found"])
        self.assertEqual(c["claim_live_hours"], 2)

    def test_valid_values_override_and_nested_defaults_merge(self):
        self.settings(time_zone="America/Denver", repo="a/b", handover={"restart_prompt_at": 0.4}, claim_live_hours=3)
        c = self.load()
        self.assertEqual((c["time_zone"], c["repo"], c["claim_live_hours"]), ("America/Denver", "a/b", 3))
        self.assertEqual(c["handover"], {"restart_prompt_at": 0.4, "fresh_session_at": 0.7})
        self.assertEqual(c["problems"], [])

    def test_bad_values_and_unknown_keys_are_reported_and_defaulted(self):
        self.settings(repo="not a repo", claim_live_hours=-1, colour="red", session_start_lines="x")
        c = self.load()
        self.assertEqual((c["repo"], c["claim_live_hours"], c["session_start_lines"]), (None, 2, []))
        self.assertEqual(len(c["problems"]), 4)

    def test_unreadable_json_fails_soft(self):
        with open(os.path.join(self.project, ".claude", "conductor.json"), "w") as f:
            f.write("{nope")
        c = self.load()
        self.assertTrue(c["found"] and c["problems"])

    def test_session_ids_compare_across_prefixes(self):
        self.assertEqual(config.norm("session_" + "01Abcdefghijklmnopqrstuv"), config.norm("cse_01Abcdefghijklmnopqrstuv"))

    def test_example_settings_file_loads_clean(self):
        from test_hook_support import KIT
        ex = json.load(open(os.path.join(KIT, "config", "conductor.example.json"), encoding="utf-8"))
        self.settings(**{k: v for k, v in ex.items()})
        self.assertEqual(self.load()["problems"], [])

    def test_schema_lists_every_setting(self):
        from test_hook_support import KIT
        schema = json.load(open(os.path.join(KIT, "config", "conductor.schema.json"), encoding="utf-8"))
        self.assertTrue(set(config.DEFAULTS) <= set(schema["properties"]))


if __name__ == "__main__":
    unittest.main()
