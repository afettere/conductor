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

    def test_one_owner_name_reads_as_a_one_item_owners_list(self):
        self.settings(owner_name="Sam")
        c = self.load()
        self.assertEqual(c["owners"], [{"name": "Sam", "label": None, "page": None}])
        self.assertEqual(c["owner_name"], "Sam")

    def test_owners_list_builds_owner_name(self):
        self.settings(owners=[{"name": "Ann", "label": "needs-ann"}, {"name": "Bo", "page": "https://x/y"}])
        c = self.load()
        self.assertEqual(c["problems"], [])
        self.assertEqual(c["owners"][0], {"name": "Ann", "label": "needs-ann", "page": None})
        self.assertEqual(c["owners"][1]["page"], "https://x/y")
        self.assertEqual(c["owner_name"], "Ann and Bo")
        self.settings(owners=[{"name": n} for n in ("A", "B", "C")])
        self.assertEqual(self.load()["owner_name"], "A, B and C")

    def test_explicit_owner_name_wins_over_the_built_one(self):
        self.settings(owner_name="the team", owners=[{"name": "Ann"}, {"name": "Bo"}])
        self.assertEqual(self.load()["owner_name"], "the team")

    def test_bad_owners_are_reported_and_fall_back_to_owner_name(self):
        for bad in ([{"label": "x"}], [{"name": "A"}, {"name": "A"}], [{"name": "A", "color": "red"}], "Ann", [{"name": "A", "label": 3}]):
            self.settings(owner_name="Sam", owners=bad)
            c = self.load()
            self.assertEqual(len(c["problems"]), 1, bad)
            self.assertEqual(c["owners"], [{"name": "Sam", "label": None, "page": None}])

    def test_no_review_turns_codeowners_wait_off(self):
        self.settings(merge={"no_review": True})
        self.assertEqual(self.load()["merge"], {"auto_merge": True, "codeowners_wait": False, "no_review": True, "draft_prs": True})
        self.settings(merge={"codeowners_wait": False})
        self.assertFalse(self.load()["merge"]["no_review"])

    def test_draft_prs_defaults_true_and_can_be_off(self):
        self.assertTrue(self.load()["merge"]["draft_prs"])
        self.settings(merge={"draft_prs": False})
        c = self.load()
        self.assertEqual((c["merge"]["draft_prs"], c["problems"]), (False, []))

    def test_decision_records_commands(self):
        self.settings(decision_records={"formatter": "node f.mjs"})
        c = self.load()
        self.assertEqual((c["decision_records"], c["problems"]), ({"formatter": "node f.mjs", "inbox_check": None}, []))
        for bad in ({"formatter": ""}, {"formatter": 3}, {"other": "x"}, "x"):
            self.settings(decision_records=bad)
            c = self.load()
            self.assertEqual((c["decision_records"], len(c["problems"])), ({"formatter": None, "inbox_check": None}, 1), bad)

    def test_ranking_command_or_file(self):
        self.settings(ranking={"file": "docs/rank.txt"})
        c = self.load()
        self.assertEqual((c["ranking"], c["problems"]), ({"command": None, "file": "docs/rank.txt"}, []))
        for bad in ({"command": ""}, {"cmd": "x"}, "x", {"file": 1}):
            self.settings(ranking=bad)
            c = self.load()
            self.assertEqual((c["ranking"], len(c["problems"])), ({"command": None, "file": None}, 1), bad)

    def test_claim_branch_pattern_needs_one_n(self):
        self.settings(claim_branch_pattern="agent/issue-{n}")
        c = self.load()
        self.assertEqual((c["claim_branch_pattern"], c["problems"]), ("agent/issue-{n}", []))
        for bad in ("agent/issue", "a-{n}-{n}", 5):
            self.settings(claim_branch_pattern=bad)
            c = self.load()
            self.assertEqual((c["claim_branch_pattern"], len(c["problems"])), (None, 1), bad)

    def test_schema_lists_every_setting(self):
        from test_hook_support import KIT
        schema = json.load(open(os.path.join(KIT, "config", "conductor.schema.json"), encoding="utf-8"))
        self.assertTrue(set(config.DEFAULTS) <= set(schema["properties"]))


if __name__ == "__main__":
    unittest.main()
