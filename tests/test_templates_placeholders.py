"""Every {{placeholder}} in templates/ and commands/ is a key of the settings file; the files exist and parse."""
import json
import re
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
EXAMPLE = json.loads((KIT / "config" / "conductor.example.json").read_text())
PLACEHOLDER = re.compile(r"\{\{([^{}]*)\}\}")
FILES = sorted(list((KIT / "templates").iterdir()) + list((KIT / "commands").glob("*.md")))


def keys(d, prefix=""):
    out = set()
    for k, v in d.items():
        out.add(prefix + k)
        if isinstance(v, dict):
            out |= keys(v, prefix + k + ".")
    return out


KEYS = keys(EXAMPLE)


class TemplatePlaceholders(unittest.TestCase):
    def test_expected_templates_exist(self):
        names = {p.name for p in (KIT / "templates").iterdir()}
        self.assertTrue({"decisions-inbox.html", "decision-record.md", "restart-prompt.md",
                         "coordination-issue.md"} <= names)

    def test_every_placeholder_is_a_settings_key(self):
        for f in FILES:
            for m in PLACEHOLDER.findall(f.read_text()):
                self.assertIn(m, KEYS, f"{f.name}: {{{{{m}}}}} is not a settings key")

    def test_no_unbalanced_braces_in_placeholders(self):
        for f in FILES:
            text = f.read_text()
            self.assertEqual(text.count("{{"), len(PLACEHOLDER.findall(text)), f.name)

    def test_manifests_parse_and_agree(self):
        plugin = json.loads((KIT / ".claude-plugin" / "plugin.json").read_text())
        market = json.loads((KIT / ".claude-plugin" / "marketplace.json").read_text())
        self.assertEqual(plugin["name"], market["plugins"][0]["name"])
        self.assertIn("owner", market)

    def test_command_has_frontmatter_and_names_checks(self):
        text = (KIT / "commands" / "conductor-setup.md").read_text()
        self.assertTrue(text.startswith("---\ndescription:"))
        self.assertGreaterEqual(text.count("**Check"), 5)


if __name__ == "__main__":
    unittest.main()
