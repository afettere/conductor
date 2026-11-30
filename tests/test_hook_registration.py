import json, os, re, unittest
from test_hook_support import HOOKS


class Registration(unittest.TestCase):
    def test_every_registered_command_points_at_an_existing_hook_via_the_plugin_root(self):
        with open(os.path.join(HOOKS, "hooks.json"), encoding="utf-8") as f:
            hooks = json.load(f)["hooks"]
        seen = set()
        for groups in hooks.values():
            for g in groups:
                for h in g["hooks"]:
                    m = re.search(r'"\$\{CLAUDE_PLUGIN_ROOT\}/hooks/(\w+\.py)"', h["command"])
                    self.assertTrue(m, h["command"])
                    self.assertTrue(os.path.exists(os.path.join(HOOKS, m.group(1))), m.group(1))
                    seen.add(m.group(1))
        self.assertEqual(seen, {"session_start.py", "prompt.py", "issue_search_first.py", "pr_closing_words.py",
                                "pr_owner.py", "conductor_no_commands.py", "bash_guards.py", "reply_format.py", "label_guard.py", "dedup_check.py", "stop_check.py"})

    def test_a_matcher_that_names_github_tools_also_matches_the_shell(self):
        """The GitHub MCP tools may be absent; the same calls arrive as `gh api` through Bash (settings the hooks read)."""
        with open(os.path.join(HOOKS, "hooks.json"), encoding="utf-8") as f:
            hooks = json.load(f)["hooks"]
        for group in hooks.get("PreToolUse", []):
            names = group["matcher"].split("|")
            if any(n.startswith("mcp__github__") for n in names):
                self.assertIn("Bash", names, group["matcher"])


if __name__ == "__main__":
    unittest.main()
