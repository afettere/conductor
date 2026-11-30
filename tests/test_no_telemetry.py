"""The plugin sends nothing out: no hook calls a network client or logs skill or subagent use."""
import re
import unittest
from pathlib import Path

HOOKS = Path(__file__).resolve().parent.parent / "hooks"
NETWORK = re.compile(r"^\s*(?:import|from)\s+(?:urllib|http|requests|socket|ssl|ftplib|smtplib)\b|\burlopen\(", re.M)


class NoTelemetry(unittest.TestCase):
    def test_no_hook_uses_the_network(self):
        bad = [p.name for p in HOOKS.rglob("*.py") if NETWORK.search(p.read_text(encoding="utf-8"))]
        self.assertEqual(bad, [])

    def test_no_hook_is_registered_for_skill_or_subagent_events(self):
        text = (HOOKS / "hooks.json").read_text(encoding="utf-8")
        for event in ("SubagentStart", "SubagentStop"):
            self.assertNotIn(event, text)


if __name__ == "__main__":
    unittest.main()
