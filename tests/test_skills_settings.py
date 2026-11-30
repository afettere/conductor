"""A skill or rule that reads a setting names the key, and only real keys."""
import re
import unittest

from _kit import KIT, RULES, SKILLS, kit_text_files, known_keys

KEY_REF = re.compile(r"settings?\s+key[s]?\s+`([A-Za-z_]+)`")
MENTIONS_SETTINGS = re.compile(r"conductor\.json|\bsettings\s+(?:file|key)\b", re.I)


def md_files():
    return [p for p in kit_text_files(RULES, SKILLS) if p.suffix == ".md"]


class SettingsKeyTests(unittest.TestCase):
    def test_named_keys_exist(self):
        keys = known_keys()
        bad = []
        for p in md_files():
            for ref in KEY_REF.findall(p.read_text(encoding="utf-8")):
                if ref not in keys:
                    bad.append(f"{p.relative_to(KIT)}: unknown settings key `{ref}`")
        self.assertEqual(bad, [], "keys not in config/conductor.example.json (add them there, or fix the name):\n" + "\n".join(bad))

    def test_a_file_that_mentions_settings_names_a_key(self):
        bad = []
        for p in md_files():
            text = p.read_text(encoding="utf-8")
            if MENTIONS_SETTINGS.search(text) and not KEY_REF.search(text):
                bad.append(str(p.relative_to(KIT)))
        self.assertEqual(bad, [], "mention the settings file but name no key as: settings key `name`")

    def test_every_key_used_by_the_roles_is_in_the_example(self):
        # the keys the rules rely on must exist, so a rename in the example breaks here
        used = set()
        for p in RULES.glob("*.md"):
            used |= set(KEY_REF.findall(p.read_text(encoding="utf-8")))
        self.assertTrue({"owner_name", "time_zone", "coordination_issue", "handover", "inbox_url"} <= used)


if __name__ == "__main__":
    unittest.main()
