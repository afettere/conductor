"""The rules files exist, hold their key phrases, and every pointer to a rule or plugin file resolves."""
import re
import unittest

from _kit import KIT, RULES, SKILLS, kit_text_files

RULE_FILES = ["conductor", "desk", "orchestrator", "sub-session", "handover", "asking-the-owner", "merging", "lessons"]

PHRASES = {
    "conductor": ["delegates; it does no work itself", "read from the clock, never estimated",
                  "never compressed", "root of the session tree", "never by an orchestrator"],
    "asking-the-owner": ["⏸ NEEDS YOU", "(orch) ⏸ NEEDS YOU · ", "What:", "Where:", "Blocks:", "Since:",
                         "Shown once", "D<issue>", "overnight_pause"],
    "handover": ["restart_prompt_at", "fresh_session_at", "who runs what", "restart prompt"],
    "merging": ["Re-read the conditions", "doesn't lift a condition", "what the merge will carry", "auto_merge"],
    "lessons": ["permission refusal", "merge base", "clock"],
    "desk": ["inbox_check"],
    "sub-session": ["decision_records", "Never ask the owner anything", "Never work around a permission refusal", "pr-owner session=",
                    "close-out"],
}


class RuleTests(unittest.TestCase):
    def test_rule_files_exist(self):
        for name in RULE_FILES:
            self.assertTrue((RULES / f"{name}.md").is_file(), name)

    def test_key_phrases(self):
        for name, phrases in PHRASES.items():
            text = " ".join((RULES / f"{name}.md").read_text(encoding="utf-8").split())
            for ph in phrases:
                with self.subTest(f"{name}: {ph}"):
                    self.assertIn(ph, text)

    def test_sub_session_block_is_between_rules(self):
        text = (RULES / "sub-session.md").read_text(encoding="utf-8")
        parts = text.split("\n---\n")
        self.assertEqual(len(parts), 3, "the standing-rules block must sit between two --- lines")
        self.assertIn("Standing rules for #<epic> sub-sessions", parts[1])

    def test_plugin_root_pointers_resolve(self):
        bad = []
        for p in kit_text_files(RULES, SKILLS):
            if p.suffix not in {".md", ".py", ".json"}:
                continue
            for ref in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", p.read_text(encoding="utf-8")):
                ref = ref.rstrip(".,;:)")
                # folders owned by other sub-issues (hooks, templates, commands) may not exist yet on this branch
                if ref.split("/")[0] not in {"rules", "skills"}:
                    continue
                if ref.endswith("/"):
                    ok = (KIT / ref).is_dir()
                else:
                    ok = (KIT / ref).exists()
                if not ok:
                    bad.append(f"{p.relative_to(KIT)}: ${{CLAUDE_PLUGIN_ROOT}}/{ref}")
        self.assertEqual(bad, [])

    def test_rule_pointers_between_rules_resolve(self):
        bad = []
        for p in RULES.glob("*.md"):
            for ref in re.findall(r"`([a-z-]+)\.md`", p.read_text(encoding="utf-8")):
                if not (RULES / f"{ref}.md").is_file():
                    bad.append(f"{p.name}: `{ref}.md`")
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
