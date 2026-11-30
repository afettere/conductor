"""Every skill's frontmatter parses, names its directory, and the skills the plugin promises exist."""
import unittest

from _kit import SKILLS, parse_frontmatter

REQUIRED = [
    "decision-card", "epic-tree", "close-out", "session-handoff", "account-handoff", "needs-owner", "whats-next",
    "session-status", "principles", "show-me-your-work", "interrogate", "blast-radius",
    "principle-attack-the-premise", "principle-boundary-discipline", "principle-build-the-lever",
    "principle-encode-lessons-in-structure", "principle-exhaust-the-design-space", "principle-experience-first",
    "principle-explain-the-number", "principle-fix-root-causes", "principle-foundational-thinking",
    "principle-guard-the-context-window", "principle-laziness-protocol", "principle-make-operations-idempotent",
    "principle-migrate-callers-then-delete-legacy-apis", "principle-minimize-reader-load",
    "principle-model-the-domain", "principle-never-block-on-the-human", "principle-outcome-oriented-execution",
    "principle-prove-it-works", "principle-redesign-from-first-principles",
    "principle-separate-before-serializing-shared-state", "principle-sequence-verifiable-units",
    "principle-subtract-before-you-add", "principle-test-behavior-not-implementation",
    "principle-type-system-discipline",
]


class FrontmatterTests(unittest.TestCase):
    def test_parser_rejects_bad_frontmatter(self):
        for text in ["no frontmatter", "---\nname: x\n", "---\nname: x\ndescription: a: b\n---\n", "---\nname x\n---\n"]:
            with self.subTest(text):
                self.assertIsNotNone(parse_frontmatter(text)[1])
        meta, err = parse_frontmatter('---\nname: x\ndescription: "a: b"\n---\nbody')
        self.assertIsNone(err)
        self.assertEqual(meta, {"name": "x", "description": "a: b"})

    def test_required_skills_exist(self):
        missing = [n for n in REQUIRED if not (SKILLS / n / "SKILL.md").is_file()]
        self.assertEqual(missing, [], f"skills missing: {missing}")

    def test_every_skill_parses_and_names_its_directory(self):
        files = sorted(SKILLS.glob("*/SKILL.md"))
        self.assertTrue(files)
        for f in files:
            with self.subTest(f.parent.name):
                meta, err = parse_frontmatter(f.read_text(encoding="utf-8"))
                self.assertIsNone(err, err)
                self.assertEqual(meta.get("name"), f.parent.name)
                self.assertGreater(len(meta.get("description", "")), 20, "description too short")
                self.assertNotIn("\n", meta["description"])

    def test_no_skill_folder_without_skill_md(self):
        for d in sorted(p for p in SKILLS.iterdir() if p.is_dir()):
            with self.subTest(d.name):
                self.assertTrue((d / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
